"""Controlled, mobile-first presentation components for Opora."""
from __future__ import annotations
import base64, hashlib, html, math, mimetypes, re
from pathlib import Path
import streamlit as st
from icons import icon

ASSET_ROOT=Path(__file__).resolve().parent/'assets'/'images'
ALLOWED_IMAGE_SUFFIXES={'.jpg','.jpeg','.png','.webp'}
NAV_ITEMS=(("Главная","home",":material/home:"),("Прогресс","progress",":material/monitoring:"),("Помощь","support",":material/favorite:"),("Забота","care",":material/spa:"),("Я","about",":material/person:"))
MAIN_ROUTES=frozenset(x[1] for x in NAV_ITEMS)
MATERIAL_ICONS={
    'person':':material/person:','user':':material/person:',
    'heart':':material/favorite:','favorite':':material/favorite:',
    'phone':':material/call:','sos':':material/health_and_safety:',
    'shield':':material/health_and_safety:','chart':':material/monitoring:',
    'calendar':':material/calendar_month:','sparkles':':material/auto_awesome:',
    'nutrition':':material/restaurant:','utensils':':material/restaurant:',
    'map':':material/location_on:','map-pin':':material/location_on:',
    'bell':':material/notifications:','settings':':material/settings:',
    'sleep':':material/bedtime:','moon':':material/bedtime:',
    'check':':material/check_circle:','plus':':material/add:',
    'bolt':':material/insights:','download':':material/apps:',
    'trophy':':material/emoji_events:','apps':':material/apps:',
    'science':':material/science:','hospital':':material/local_hospital:',
    'group':':material/group:','restaurant':':material/restaurant:',
    'checklist':':material/checklist:','insights':':material/insights:',
    'chevron-right':':material/chevron_right:',
}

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
    """Use the existing session-state router for every in-app navigation action."""
    st.session_state.page=_route(route,VISIBLE_ROUTES)

def bottom_nav(active,*,render=True):
    active=_route(active,MAIN_ROUTES)
    if not render:return tuple(label for label,_,_ in NAV_ITEMS)
    with st.bottom:
        with st.container(key="bottom_nav"):
            columns=st.columns(5,gap=None,vertical_alignment="center",wrap=False)
            for column,(label,route,_material_icon) in zip(columns,NAV_ITEMS):
                with column:
                    st.button(label,key=f"bottom_nav_{route}",type="primary" if route==active else "tertiary",
                              on_click=_navigate,args=(route,),width="stretch")

def nav_row(title,subtitle,route,*,icon_name='chevron-right',tone='neutral',allowed_routes=None,render=True):
    allowed=allowed_routes or VISIBLE_ROUTES
    route=_route(route,allowed)
    if not render:return (display_text(title),display_text(subtitle),route)
    title_text=display_text(title)
    title_id=hashlib.sha1(title_text.encode('utf-8')).hexdigest()[:8]
    safe_key=f'{route}_{title_id}'
    label=title_text+(f'\n{display_text(subtitle)}' if subtitle else '')
    st.button(label,key=f"navrow_{safe_key}",width="stretch",
              icon=MATERIAL_ICONS.get(icon_name,':material/chevron_right:'),
              on_click=_navigate,args=(route,))

def screen_header(title,subtitle='',*,back_route=None,back_label='Назад',render=True):
    markup=f'<header class="opora-screen-header"><h1>{_safe(title)}</h1>'+ (f'<p>{_safe(subtitle)}</p>' if subtitle else '')+'</header>'
    if render:
        if back_route:st.button(f"‹ {display_text(back_label,'Назад')}",key=f"back_{back_route}_{display_text(title)}",on_click=_navigate,args=(back_route,))
        st.markdown(markup,unsafe_allow_html=True)
    return markup

def section_header(title,subtitle='',action='',*,action_route=None,render=True):
    trail=f'<span>{_safe(action)}</span>' if action else ''
    markup=f'<div class="opora-section-header"><div><h2>{_safe(title)}</h2>'+ (f'<p>{_safe(subtitle)}</p>' if subtitle else '')+f'</div>{trail}</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    if render and action and action_route:st.button(display_text(action),key=f"section_{action_route}_{display_text(title)}",on_click=_navigate,args=(action_route,))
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
:root{--bg:#f8f8f6;--surface:#fff;--text:#202321;--muted:#7b817d;--border:#e8e8e4;--accent:#4f806c;--accent-soft:#eaf2ee;--blue:#eaf2f7;--coral:#f9e9e6;--amber:#f7f0e4;--safe:env(safe-area-inset-bottom,0px)}*{box-sizing:border-box}html,body,.stApp,[data-testid="stAppViewContainer"]{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--text);background:#ecece9!important;overflow-x:hidden}[data-testid="stHeader"],#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important}[data-testid="stMain"]{width:418px;max-width:calc(100vw - 32px);min-height:100dvh;margin:auto;background:var(--bg);border-radius:28px;box-shadow:0 14px 38px #27362e12}[data-testid="stMainBlockContainer"]{width:100%!important;max-width:none!important;padding:18px 16px calc(76px + var(--safe))!important}[data-testid="stMainBlockContainer"]>div{width:100%!important;max-width:none!important}.opora-home-header{margin:0 0 16px}.opora-home-header p{margin:0}.opora-home-brand{font-size:20px;font-weight:700;line-height:1.2;letter-spacing:-.02em}.opora-home-greeting{margin-top:3px!important;font-size:12.5px;color:var(--muted);line-height:1.35}.opora-screen-header{margin:0 0 17px}.opora-screen-header h1{font-size:24px;line-height:1.15;font-weight:700;margin:6px 0 4px;letter-spacing:-.025em}.opora-screen-header p,.opora-card p{font-size:13px;line-height:1.42;color:var(--muted);margin:4px 0 0}.opora-section-header{display:flex;align-items:end;justify-content:space-between;gap:8px;margin:22px 0 9px}.opora-section-header h2{font-size:17px;font-weight:700;margin:0}.opora-section-header p{font-size:12px;color:var(--muted);margin:2px 0 0}.opora-section-header>span{font-size:12px;color:var(--accent)}.opora-card{background:var(--surface);border:1px solid var(--border);border-radius:15px;padding:13px 14px;margin:8px 0;box-shadow:none}.opora-card--soft{background:#f2f2ef}.opora-card--accent,.opora-card--success{background:var(--accent-soft)}.opora-card--info{background:var(--blue)}.opora-card--alert{background:var(--coral)}.opora-card--warning{background:var(--amber)}.opora-title{display:block;font-size:14px;font-weight:650}.opora-value{display:block;font-size:50px;line-height:1;margin-bottom:6px;letter-spacing:-.05em}.opora-hero{height:164px;border-radius:19px;padding:16px;margin:8px 0 18px;color:#fff;background-size:cover;background-position:center;display:flex;flex-direction:column;justify-content:flex-end}.opora-hero--fallback{color:var(--text);background:radial-gradient(circle at 84% 20%,#ffffffc7 0 8%,transparent 29%),linear-gradient(135deg,#bed8cc,#e8ece4 61%,#ded4c2)}.opora-hero strong{font-size:52px;line-height:.9;letter-spacing:-.05em}.opora-hero b{font-size:14px;margin-top:7px}.opora-hero p{font-size:12px;margin:5px 0 0;opacity:.78;max-width:270px}.opora-metric-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.opora-metric{height:84px;margin:0;display:grid;grid-template-columns:1fr auto;align-content:space-between}.opora-metric span{font-size:12px;color:var(--muted)}.opora-metric svg{color:var(--accent)}.opora-metric strong{grid-column:1/-1;font-size:21px;line-height:1.1}.opora-metric strong.is-empty{font-size:12.5px;color:var(--muted);font-weight:500}.opora-chip{display:inline-flex;padding:3px 8px;border-radius:99px;background:#eff0ed;font-size:11px;color:var(--muted)}.opora-info{display:flex;gap:10px}.opora-list{padding:4px 13px}.opora-reminder{min-height:47px;display:grid;grid-template-columns:50px 1fr;align-items:center;border-bottom:1px solid var(--border);font-size:13px}.opora-reminder:last-child{border:0}.opora-reminder b{color:var(--accent)}
[data-testid="stButton"] button[kind="primary"]{min-height:47px;border-radius:13px;background:var(--accent);border-color:var(--accent);color:#fff;box-shadow:none}
[class*="st-key-navrow_"] button{position:relative;display:flex!important;align-items:center!important;justify-content:flex-start!important;width:100%;min-height:68px!important;padding:9px 40px 9px 12px!important;background:#fff!important;color:var(--text)!important;border:1px solid var(--border)!important;border-radius:15px!important;box-shadow:none!important;text-align:left!important}[class*="st-key-navrow_"] button>div{display:grid!important;grid-template-columns:32px minmax(0,1fr);column-gap:10px;align-items:center;width:100%;min-width:0}[class*="st-key-navrow_"] button:after{content:"›";position:absolute;right:12px;top:50%;transform:translateY(-50%);font-size:18px;font-weight:400;color:#a5aaa7}[class*="st-key-navrow_"] button [data-testid="stIconMaterial"]{display:grid!important;place-items:center;width:32px!important;height:32px!important;min-width:32px!important;flex-shrink:0;border-radius:9px!important;background:var(--accent-soft)!important;font-size:18px!important;color:var(--accent)!important}[class*="st-key-navrow_"] button [data-testid="stMarkdownContainer"]{width:100%;min-width:0!important;overflow:hidden;text-align:left}[class*="st-key-navrow_"] button p{margin:0!important;min-width:0;overflow:hidden;white-space:pre-line;font-size:12.5px!important;font-weight:500!important;line-height:1.3;color:#4e5551!important;text-align:left!important}
[class*="st-key-back_"]{width:max-content!important}[class*="st-key-back_"] button{width:auto!important;min-height:32px!important;height:32px;padding:0 3px!important;background:transparent!important;border:0!important;box-shadow:none!important;color:var(--accent)!important;font-size:13px!important}
.st-key-bottom_nav{width:418px;max-width:100%;height:62px;margin:0 auto}.st-key-bottom_nav [data-testid="stHorizontalBlock"]{width:100%!important;max-width:100%!important;gap:0!important}.st-key-bottom_nav [data-testid="stColumn"]{min-width:0!important}.st-key-bottom_nav [data-testid="stButton"]{width:100%!important;max-width:100%!important;min-width:0!important}.st-key-bottom_nav button{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:3px;width:100%!important;height:60px!important;min-height:60px!important;padding:4px 0 3px!important;border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;color:#818783!important}.st-key-bottom_nav button:before{content:"";display:block;width:19px;height:19px;flex:0 0 19px;background-color:currentColor;mask-size:contain;mask-position:center;mask-repeat:no-repeat;-webkit-mask-size:contain;-webkit-mask-position:center;-webkit-mask-repeat:no-repeat}.st-key-bottom_nav_home button:before{mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M3 11.5 12 4l9 7.5V21h-6v-6H9v6H3z' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round'/%3E%3C/svg%3E");-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M3 11.5 12 4l9 7.5V21h-6v-6H9v6H3z' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round'/%3E%3C/svg%3E")}.st-key-bottom_nav_progress button:before{mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M4 19V9m6 10V5m6 14v-7m4 7H2' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round'/%3E%3C/svg%3E");-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M4 19V9m6 10V5m6 14v-7m4 7H2' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round'/%3E%3C/svg%3E")}.st-key-bottom_nav_support button:before{mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M20.8 5.8c-2-2-5.1-1.8-6.9.2L12 8.1 10.1 6c-1.8-2-4.9-2.2-6.9-.2-2.1 2.1-1.9 5.5.2 7.5L12 21l8.6-7.7c2.1-2 2.3-5.4.2-7.5z' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round'/%3E%3C/svg%3E");-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M20.8 5.8c-2-2-5.1-1.8-6.9.2L12 8.1 10.1 6c-1.8-2-4.9-2.2-6.9-.2-2.1 2.1-1.9 5.5.2 7.5L12 21l8.6-7.7c2.1-2 2.3-5.4.2-7.5z' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round'/%3E%3C/svg%3E")}.st-key-bottom_nav_care button:before{mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 21c0-8 3-13 8-16 1 8-2 14-8 16Zm0 0C9 14 6 11 3 10c0 6 3 10 9 11Z' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round'/%3E%3C/svg%3E");-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 21c0-8 3-13 8-16 1 8-2 14-8 16Zm0 0C9 14 6 11 3 10c0 6 3 10 9 11Z' fill='none' stroke='%23000' stroke-width='1.9' stroke-linejoin='round'/%3E%3C/svg%3E")}.st-key-bottom_nav_about button:before{mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Ccircle cx='12' cy='8' r='4' fill='none' stroke='%23000' stroke-width='1.9'/%3E%3Cpath d='M4.5 21c.5-4.3 3-6.5 7.5-6.5s7 2.2 7.5 6.5' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round'/%3E%3C/svg%3E");-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Ccircle cx='12' cy='8' r='4' fill='none' stroke='%23000' stroke-width='1.9'/%3E%3Cpath d='M4.5 21c.5-4.3 3-6.5 7.5-6.5s7 2.2 7.5 6.5' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round'/%3E%3C/svg%3E")}.st-key-bottom_nav button [data-testid="stMarkdownContainer"]{display:block!important;width:100%;min-width:0!important;text-align:center}.st-key-bottom_nav button p{margin:0!important;font-size:10px!important;font-weight:520!important;line-height:1!important;text-align:center;white-space:nowrap!important;color:inherit!important}.st-key-bottom_nav button[kind="primary"]{color:var(--accent)!important;background:transparent!important}
div[data-testid="stForm"]{border:1px solid var(--border);border-radius:15px;padding:13px;background:#fff}[data-testid="stWidgetLabel"] p{font-size:13px!important}[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"]>div>div{border-color:var(--border);border-radius:11px;min-height:45px}.stFormSubmitButton>button{min-height:47px;border-radius:12px;font-weight:650;background:var(--accent);border-color:var(--accent)}[data-testid="stBottomBlockContainer"]{padding:0 max(0px,calc((100% - 418px)/2)) var(--safe)!important;background:rgba(248,248,246,.97)!important;border-top:1px solid var(--border)!important;box-shadow:0 -1px 5px #20232108!important;backdrop-filter:blur(12px)}
.stFormSubmitButton>button{height:47px!important;min-height:47px!important;border-radius:13px!important;background:var(--accent)!important;border:1px solid var(--accent)!important;color:#fff!important;box-shadow:none!important}[class*="st-key-danger_"] button{min-height:46px!important;border-radius:13px!important;background:#fffafa!important;border:1px solid #e5bbb4!important;color:#a5564b!important;box-shadow:none!important}
h1{font-size:24px!important}h2{font-size:18px!important}h3{font-size:16px!important}[data-testid="stVerticalBlock"]{gap:.55rem}@media(max-width:600px){html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--bg)!important}[data-testid="stMain"]{width:100%;max-width:none;border-radius:0;box-shadow:none}[data-testid="stMainBlockContainer"]{padding:17px 15px calc(76px + var(--safe))!important}.st-key-bottom_nav{width:100%}}@media(max-width:340px){[data-testid="stMainBlockContainer"]{padding-left:13px!important;padding-right:13px!important}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}</style>'''
