"""Controlled, mobile-first presentation components for Opora."""
from __future__ import annotations
import base64, html, math, mimetypes, re
from functools import lru_cache
from pathlib import Path
import streamlit as st
from icons import icon

ASSET_ROOT=Path(__file__).resolve().parent/'assets'/'images'
ALLOWED_IMAGE_SUFFIXES={'.jpg','.jpeg','.png','.webp'}
NAV_ITEMS=(("Главная","home","home"),("Прогресс","progress","chart"),("Помощь","support","heart"),("Забота","care","leaf"),("Я","about","user"))
MAIN_ROUTES=frozenset(x[1] for x in NAV_ITEMS)

def display_text(value,empty=''):
    if value is None:return str(empty)
    try:
        if not isinstance(value,(str,bytes)) and math.isnan(value):return str(empty)
    except (TypeError,ValueError):pass
    value=str(value)
    return str(empty) if value.strip().lower() in {'nan','<na>','nat','null'} else value

def _safe(v,empty=''):return html.escape(display_text(v,empty),quote=True)

def _route(route,allowed):
    return route if route in allowed else 'home'

def _navigate(route):
    """Update the router during the widget's existing rerun cycle."""
    route=_route(route,VISIBLE_ROUTES)
    st.session_state.page=route
    st.query_params['page']=route

def bottom_nav(active,*,render=True):
    active=_route(active,MAIN_ROUTES); links=[]
    for label,route,name in NAV_ITEMS:
        current=' aria-current="page"' if route==active else ''
        links.append(f'<span class="opora-tab{(" is-active" if route==active else "")}"{current}>{icon(name,size=19)}<span>{_safe(label)}</span></span>')
    markup='<nav class="opora-bottom-nav" aria-label="Основная навигация">'+''.join(links)+'</nav>'
    if render:
        with st.container(key='opora_bottom_nav'):
            cols=st.columns(5,gap=None)
            for col,(label,route,_) in zip(cols,NAV_ITEMS):
                col.button(label,key=f'opora_tab_{route}',on_click=_navigate,args=(route,),
                           type='primary' if route==active else 'tertiary',use_container_width=True)
    return markup

def nav_row(title,subtitle,route,*,icon_name='chevron-right',tone='neutral',allowed_routes=None,render=True):
    allowed=allowed_routes or VISIBLE_ROUTES
    route=_route(route,allowed)
    markup=(f'<span class="opora-nav-row opora-nav-row--{tone}">'
      f'<span class="opora-nav-row__well">{icon(icon_name,size=19)}</span><span class="opora-nav-row__copy"><b>{_safe(title)}</b>'
      f'<small>{_safe(subtitle)}</small></span><span class="opora-nav-row__chev">{icon("chevron-right",size=18)}</span></span>')
    if render:
        st.button(f'**{display_text(title)}**\n\n{display_text(subtitle)}',key=f'nav_{route}_{re.sub(r"[^a-zA-Z0-9]+","_",display_text(title))}',
                  on_click=_navigate,args=(route,),use_container_width=True)
    return markup

def screen_header(title,subtitle='',*,back_route=None,back_label='Назад',render=True):
    back=(f'<span class="opora-back">{icon("chevron-left",size=17)}{_safe(back_label)}</span>' if back_route else '')
    markup=f'<header class="opora-screen-header">{back}<h1>{_safe(title)}</h1>'+ (f'<p>{_safe(subtitle)}</p>' if subtitle else '')+'</header>'
    if render:
        if back_route:
            st.button(f'‹ {display_text(back_label,"Назад")}',key=f'back_{_route(back_route,VISIBLE_ROUTES)}_{re.sub(r"[^a-zA-Z0-9]+","_",display_text(title))}',
                      on_click=_navigate,args=(_route(back_route,VISIBLE_ROUTES),),type='tertiary')
        st.markdown(f'<header class="opora-screen-header"><h1>{_safe(title)}</h1>'+ (f'<p>{_safe(subtitle)}</p>' if subtitle else '')+'</header>',unsafe_allow_html=True)
    return markup

def section_header(title,subtitle='',action='',*,action_route=None,render=True):
    trail=f'<span>{_safe(action)}</span>' if action and not action_route else ''
    markup=f'<div class="opora-section-header"><div><h2>{_safe(title)}</h2>'+ (f'<p>{_safe(subtitle)}</p>' if subtitle else '')+f'</div>{trail}</div>'
    if render:
        st.markdown(markup,unsafe_allow_html=True)
        if action and action_route:
            st.button(display_text(action),key=f'section_{_route(action_route,VISIBLE_ROUTES)}_{re.sub(r"[^a-zA-Z0-9]+","_",display_text(title))}',
                      on_click=_navigate,args=(_route(action_route,VISIBLE_ROUTES),),type='tertiary')
    return markup

def chip(label,variant='neutral',*,render=True):
    markup=f'<span class="opora-chip opora-chip--{_safe(variant)}">{_safe(label)}</span>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def card(title,body='',value=None,kicker=None,hero=False,badge=None,*,surface='standard',render=True):
    bits=[f'<div class="opora-card opora-card--{_safe(surface)}'+(' opora-card--hero' if hero else '')+'">']
    if kicker:bits.append(f'<small>{_safe(kicker)}</small>')
    if badge:bits.append(chip(badge,'demo',render=False))
    if value is not None:bits.append(f'<strong class="opora-value">{_safe(value,"—")}</strong>')
    if title:bits.append(f'<b class="opora-title">{_safe(title)}</b>')
    if body:bits.append(f'<p>{_safe(body)}</p>')
    bits.append('</div>'); markup=''.join(bits)
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def info_card(title,body='',*,surface='soft',icon_name=None,render=True):
    lead=icon(icon_name,size=20) if icon_name else ''
    markup=f'<div class="opora-card opora-card--{surface} opora-info">{lead}<div><b>{_safe(title)}</b><p>{_safe(body)}</p></div></div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def metric_card(label,value,icon=None,*,surface='standard',render=True):
    aliases={'mood':'smile','favorite':'heart','bedtime':'moon'}; name=aliases.get(icon,icon)
    glyph=globals()['icon'](name,size=18) if name in __import__('icons').ICON_NAMES else ''
    missing=not display_text(value) or display_text(value) in {'—','Не отмечено','Не отмечен'}
    markup=f'<div class="opora-card opora-card--{surface} opora-metric"><span>{_safe(label)}</span>{glyph}<strong class="{("is-empty" if missing else "")}">{_safe(value,"Не отмечено")}</strong></div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def metric_grid(*metrics,render=True):
    markup='<div class="opora-metric-grid">'+''.join(metrics)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def empty_state(title='Пока ничего нет',body='Добавь первую запись',*,render=True):return card(title or 'Пока ничего нет',body or 'Добавь первую запись',surface='soft',render=render)
def action_row(title,body,key,*,kind='secondary',disabled=False,icon=None):
    """Compatibility helper reserved for state-mutating legacy actions."""
    return st.button(display_text(title),key=key,type=kind,disabled=disabled,use_container_width=True)
def back_button(label='Назад',*,key='back',icon=''):return st.button(display_text(label,'Назад'),key=key)

@lru_cache(maxsize=32)
def image_data_uri(path):
    if not path:return None
    p=Path(path); p=p if p.is_absolute() else ASSET_ROOT/p
    try:r=p.resolve(strict=True);r.relative_to(ASSET_ROOT.resolve())
    except (OSError,ValueError,RuntimeError):return None
    if not r.is_file() or r.suffix.lower() not in ALLOWED_IMAGE_SUFFIXES:return None
    mime=mimetypes.types_map.get(r.suffix.lower())
    if mime not in {'image/jpeg','image/png','image/webp'}:return None
    return f'data:{mime};base64,'+base64.b64encode(r.read_bytes()).decode()

def hero_image(title,body='',image=None,*,position='center',kicker='',value=None,render=True):
    uri=image_data_uri(image); style=f"background-image:linear-gradient(90deg,rgba(25,38,32,.65),rgba(25,38,32,.05)),url('{uri}')" if uri else ''
    markup=f'<div class="opora-hero {("" if uri else "opora-hero--fallback")}" style="{style}">'+(f'<small>{_safe(kicker)}</small>' if kicker else '')+(f'<strong>{_safe(value)}</strong>' if value is not None else '')+f'<b>{_safe(title)}</b><p>{_safe(body)}</p></div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def format_home_metric(value,*,sleep=False):
    v=display_text(value)
    try:n=float(v)
    except (TypeError,ValueError):return 'Не отмечен' if sleep else 'Не отмечено'
    return f'{n:g} ч' if sleep else f'{n:g}/10'
def reminder_rows(items,*,render=True):
    markup='<div class="opora-card opora-list">'+''.join(f'<div class="opora-reminder"><b>{_safe(t,"—")}</b><span>{_safe(x,"Напоминание")}</span></div>' for t,x in items)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

VISIBLE_ROUTES=frozenset({'home','progress','support','care','about','checkin','statistics','weekly','achievements','patterns','sos','plan','profile','helps','nutrition','human_help','post_use','find_help','help_detail','saved_help','help_guide','medical_help','medical_detail','medical_emergency','settings','reminders','motivation','more','demo_settings','ai'})

def resolve_route(query_value,session_value='home'):
    if isinstance(query_value,(list,tuple)):query_value=query_value[0] if query_value else None
    return query_value if query_value in VISIBLE_ROUTES else (session_value if session_value in VISIBLE_ROUTES else 'home')

def inject_design_system():st.markdown(DESIGN_SYSTEM_CSS,unsafe_allow_html=True)

DESIGN_SYSTEM_CSS='''<style>
:root{--bg:#f7f7f5;--surface:#fff;--text:#202321;--muted:#777d79;--border:#e9e8e4;--accent:#4d806b;--accent-soft:#e9f1ed;--blue:#eaf2f7;--coral:#faeae7;--amber:#f7efe1;--safe:env(safe-area-inset-bottom,0px)}*{box-sizing:border-box}html,body,.stApp,[data-testid="stAppViewContainer"]{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--text);background:#e9e8e4!important;overflow-x:hidden}[data-testid="stHeader"],#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important}[data-testid="stMain"]{width:420px;max-width:calc(100vw - 32px);min-height:100dvh;margin:auto;background:var(--bg);border-radius:28px;box-shadow:0 16px 44px #27362e18;overflow-x:hidden!important;overflow-y:auto!important;-webkit-overflow-scrolling:touch}[data-testid="stMainBlockContainer"]{width:100%!important;max-width:none!important;padding:20px 15px calc(78px + var(--safe))!important}[data-testid="stMainBlockContainer"]>div{width:100%!important;max-width:none!important}.opora-screen-header{margin:0 0 18px}.opora-screen-header h1{font-size:23px;line-height:1.15;margin:7px 0 4px;letter-spacing:-.025em}.opora-screen-header p,.opora-card p{font-size:13px;line-height:1.42;color:var(--muted);margin:4px 0 0}.opora-back{display:inline-flex;align-items:center;gap:2px;color:var(--accent);font-size:13px;text-decoration:none}.opora-section-header{display:flex;align-items:end;justify-content:space-between;gap:8px;margin:21px 0 9px}.opora-section-header h2{font-size:17px;margin:0}.opora-section-header p{font-size:12px;color:var(--muted);margin:2px 0 0}.opora-section-header>a,.opora-section-header>span{font-size:12px;color:var(--accent);text-decoration:none}.opora-card{background:var(--surface);border:1px solid var(--border);border-radius:15px;padding:13px 14px;margin:8px 0;overflow:hidden}.opora-card--soft{background:#f1f2ef}.opora-card--accent,.opora-card--success{background:var(--accent-soft)}.opora-card--info{background:var(--blue)}.opora-card--alert{background:var(--coral)}.opora-card--warning{background:var(--amber)}.opora-title{display:block;font-size:14px}.opora-value{display:block;font-size:46px;line-height:1;margin-bottom:6px;letter-spacing:-.05em}.opora-hero{height:164px;border-radius:18px;padding:17px;margin:8px 0 18px;color:#fff;background-size:cover;background-position:center;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden}.opora-hero--fallback{color:var(--text);background:radial-gradient(circle at 85% 18%,#ffffffb8 0 9%,transparent 30%),linear-gradient(135deg,#bcd7ca,#e5eadf 62%,#d9cfb9)}.opora-hero strong{font-size:50px;line-height:.9;letter-spacing:-.05em}.opora-hero b{font-size:14px;margin-top:7px}.opora-hero p{font-size:12px;margin:5px 0 0;opacity:.8;max-width:255px}.opora-metric-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.opora-metric{height:84px;margin:0;display:grid;grid-template-columns:1fr auto;align-content:space-between}.opora-metric span{font-size:12px;color:var(--muted)}.opora-metric svg{color:var(--accent)}.opora-metric strong{grid-column:1/-1;font-size:21px;line-height:1.1}.opora-metric strong.is-empty{font-size:13px;color:var(--muted);font-weight:550}.opora-nav-row{min-height:64px;width:100%;display:grid;grid-template-columns:38px minmax(0,1fr) 18px;align-items:center;gap:10px;padding:10px 12px;margin:8px 0;background:#fff;border:1px solid var(--border);border-radius:14px;text-decoration:none;color:var(--text)}.opora-nav-row--coral{background:var(--coral)}.opora-nav-row--blue{background:var(--blue)}.opora-nav-row__well{width:36px;height:36px;border-radius:10px;background:var(--accent-soft);color:var(--accent);display:grid;place-items:center}.opora-nav-row__copy{min-width:0}.opora-nav-row__copy b,.opora-nav-row__copy small{display:block;overflow-wrap:anywhere}.opora-nav-row__copy b{font-size:14px}.opora-nav-row__copy small{font-size:11.5px;color:var(--muted);margin-top:2px}.opora-nav-row__chev{color:#a4a7a5}.opora-chip{display:inline-flex;padding:3px 8px;border-radius:99px;background:#eff0ed;font-size:11px;color:var(--muted)}.opora-info{display:flex;gap:10px}.opora-list{padding:4px 13px}.opora-reminder{min-height:47px;display:grid;grid-template-columns:50px 1fr;align-items:center;border-bottom:1px solid var(--border);font-size:13px}.opora-reminder:last-child{border:0}.opora-reminder b{color:var(--accent)}.opora-bottom-nav{position:fixed;z-index:999;bottom:0;left:50%;transform:translateX(-50%);width:420px;height:calc(59px + var(--safe));padding:4px 5px calc(6px + var(--safe));display:grid;grid-template-columns:repeat(5,minmax(0,1fr));background:#fffffff7;border-top:1px solid var(--border);backdrop-filter:blur(12px)}.opora-tab{min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;text-decoration:none;color:#7a7f7c;font-size:10.5px;line-height:1;white-space:nowrap;border-radius:10px}.opora-tab.is-active{color:var(--accent);background:var(--accent-soft)}.opora-tab svg{flex:none}[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-opora_bottom_nav){position:fixed!important;z-index:999;bottom:0;left:50%;transform:translateX(-50%);width:420px;max-width:100vw;background:#fffffff7;border-top:1px solid var(--border);backdrop-filter:blur(12px);padding:4px 5px calc(6px + var(--safe))}.st-key-opora_bottom_nav [data-testid="stHorizontalBlock"]{gap:0}.st-key-opora_bottom_nav button{min-height:49px!important;padding:4px 1px!important;border:0!important;box-shadow:none!important;font-size:10.5px!important}.st-key-opora_bottom_nav button p{font-size:10.5px!important}.stButton:has(button[kind="tertiary"]){width:max-content}.stButton button[kind="tertiary"]{min-height:28px;padding:2px 4px;border:0;box-shadow:none;color:var(--accent);font-size:13px}.stButton button:not([kind="tertiary"]):has(p strong){min-height:64px;text-align:left;justify-content:flex-start;padding:10px 12px;background:#fff;color:var(--text);border:1px solid var(--border);border-radius:14px;text-decoration:none!important}.stButton button:not([kind="tertiary"]):has(p strong) p{font-size:11.5px;line-height:1.35;color:var(--muted);text-decoration:none!important}.stButton button:not([kind="tertiary"]):has(p strong) strong{display:block;font-size:14px;color:var(--text);text-decoration:none!important}div[data-testid="stForm"]{border:1px solid var(--border);border-radius:15px;padding:13px;background:#fff}[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"]>div>div{border-radius:11px;min-height:44px}div.stButton>button,.stFormSubmitButton>button{min-height:46px;border-radius:12px;font-weight:650}h1{font-size:23px!important}h2{font-size:18px!important}h3{font-size:16px!important}[data-testid="stVerticalBlock"]{gap:.6rem}@media(max-width:600px){html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--bg)!important}[data-testid="stMain"]{width:100%;max-width:none;border-radius:0;box-shadow:none}[data-testid="stMainBlockContainer"]{padding:17px 15px calc(78px + var(--safe))!important}.opora-bottom-nav{left:0;right:0;width:100%;transform:none}}@media(max-width:340px){[data-testid="stMainBlockContainer"]{padding-left:13px!important;padding-right:13px!important}.opora-tab{font-size:10px}.opora-nav-row{padding-left:10px;padding-right:10px}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}</style>'''
