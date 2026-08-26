"""Controlled, mobile-first presentation components for Opora."""
from __future__ import annotations
import base64, hashlib, html, math, mimetypes, re
from contextlib import contextmanager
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

def hub_screen(name):
    """Single spacing owner and horizontal rail for a main application hub."""
    return st.container(key=f"hub_screen_{name}",gap="small")

@contextmanager
def hub_section(title,*,key):
    """Render a major hub section and its title in one named container."""
    with st.container(key=f"hub_section_{key}",gap="small"):
        section_header(title)
        yield

def hub_card_group(*,key):
    """Group sibling hub cards on the shared compact card rhythm."""
    return st.container(key=f"hub_card_group_{key}",gap="small")

def hub_action_card(title,subtitle,route,*,icon_name='chevron-right',tone='neutral',key=None,
                    allowed_routes=None,render=True):
    """Shared navigation row with a fixed icon, text, and chevron rail."""
    allowed=allowed_routes or VISIBLE_ROUTES
    route=_route(route,allowed)
    if not render:return (display_text(title),display_text(subtitle),route)
    title_text=display_text(title)
    stable_key=key or f'{route}_{hashlib.sha1(title_text.encode("utf-8")).hexdigest()[:8]}'
    label=title_text+(f'\n{display_text(subtitle)}' if subtitle else '')
    st.button(label,key=f"hub_action_{tone}_{stable_key}",use_container_width=True,
              icon=MATERIAL_ICONS.get(icon_name,':material/chevron_right:'),
              on_click=_navigate,args=(route,))

def bottom_nav(active,*,render=True):
    active=_route(active,MAIN_ROUTES)
    if not render:return tuple(label for label,_,_ in NAV_ITEMS)
    with st.bottom:
        with st.container(key="bottom_nav",horizontal=True,wrap=False,
                          horizontal_alignment="distribute",vertical_alignment="center",gap="xxsmall"):
            for label,route,material_icon in NAV_ITEMS:
                st.button(label,key=f"bottom_nav_{route}",type="primary" if route==active else "tertiary",
                          icon=material_icon,on_click=_navigate,args=(route,))

def nav_row(title,subtitle,route,*,icon_name='chevron-right',tone='neutral',allowed_routes=None,render=True):
    return hub_action_card(title,subtitle,route,icon_name=icon_name,tone=tone,
                           allowed_routes=allowed_routes,render=render)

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

def progress_section_header(title,*,render=True):
    """Render a heading whose geometry is owned by the main Progress screen."""
    markup=(
        '<div class="opora-progress-section-header" role="heading" aria-level="2">'
        f'{_safe(title)}'
        '</div>'
    )
    if render:st.markdown(markup,unsafe_allow_html=True)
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

def metric_grid(*metrics,home=False,render=True):
    markup='<div class="opora-metric-grid'+(' opora-metric-grid--home' if home else '')+'">'+''.join(metrics)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def home_primary_action(label,route,*,render=True):
    """Home-only primary navigation CTA; shared navigation remains untouched."""
    if not render:return (display_text(label),_route(route,VISIBLE_ROUTES))
    st.button(display_text(label),key='home_primary_checkin',type='primary',
              use_container_width=True,on_click=_navigate,args=(_route(route,VISIBLE_ROUTES),))

def home_section_header(title,*,action='',action_route=None,render=True):
    """Compact Home-only section heading, optionally with one tertiary action."""
    markup=f'<div class="opora-home-section-header"><h2>{_safe(title)}</h2>'
    if action and not action_route:markup+=f'<span>{_safe(action)}</span>'
    markup+='</div>'
    if render:
        if action and action_route:
            with st.container(key='home_today_header'):
                left,right=st.columns([4,1],gap='small',vertical_alignment='center',wrap=False)
                with left:st.markdown(markup,unsafe_allow_html=True)
                with right:
                    st.button(display_text(action),key=f'home_section_{action_route}',type='tertiary',
                              on_click=_navigate,args=(_route(action_route,VISIBLE_ROUTES),))
        else:st.markdown(markup,unsafe_allow_html=True)
    return markup

def home_reason_card(reason,*,render=True):
    """Home-only personal motivation card with its own visual hierarchy."""
    markup=(f'<div class="opora-home-reason"><span>Почему сегодня стоит продолжать</span>'
            f'<p>{_safe(reason)}</p></div>')
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def home_support_action(title,subtitle,route,*,icon_name,tone,render=True):
    """Home-only support card with a restrained semantic surface."""
    route=_route(route,VISIBLE_ROUTES)
    if not render:return (display_text(title),display_text(subtitle),route,tone)
    label=display_text(title)+(f'\n{display_text(subtitle)}' if subtitle else '')
    st.button(label,key=f'home_support_{tone}_{route}',use_container_width=True,
              icon=MATERIAL_ICONS.get(icon_name,':material/chevron_right:'),
              on_click=_navigate,args=(route,))

def progress_summary(current_days,last_30_days,*,render=True):
    """Format already-computed recovery totals for the Progress header card."""
    current=display_text(current_days); recent=display_text(last_30_days)
    recent_text=f'{recent} из последних 30 дней' if recent else 'Пока мало данных за последние 30 дней'
    if current and str(current) != '0':
        lead=f'<strong>{_safe(current)}</strong><div><b>дня в текущей серии</b><span>{_safe(recent_text)}</span></div>'
    else:
        lead=f'<div class="opora-progress-summary-empty"><b>Пока нет текущей серии</b><span>{_safe(recent_text)}</span></div>'
    markup=f'<div class="opora-progress-summary">{lead}</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_30_day_grid(days,*,render=True):
    """Render explicit recorded/use/missing states; missing is always neutral."""
    allowed={'recorded','interrupted','missing'}
    states=[state if state in allowed else 'missing' for state in list(days)[-30:]]
    states=['missing']*(30-len(states))+states
    cells=''.join(f'<span class="opora-progress-day opora-progress-day--{state}"></span>' for state in states)
    marked=sum(state=='recorded' for state in states)
    interrupted=any(state=='interrupted' for state in states)
    legend='<span><i class="is-recorded"></i>Отмечено</span><span><i class="is-missing"></i>Данных нет</span>'
    if interrupted:legend+='<span><i class="is-interrupted"></i>Перерыв</span>'
    summary=f'{marked} из 30 дней' if marked else 'Пока мало данных'
    markup=(f'<div class="opora-progress-calendar"><b>{summary}</b>'
            f'<div class="opora-progress-days">{cells}</div><div class="opora-progress-legend">{legend}</div></div>')
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_weekly_metrics(metrics,*,render=True):
    """Show only weekly averages backed by check-ins."""
    labels={'mood':'Настроение','stress':'Стресс','craving':'Тяга','sleep':'Сон'}; rows=[]
    for key,label in labels.items():
        value=metrics.get(key)
        missing=value is None or (isinstance(value,float) and math.isnan(value))
        if missing:shown='Нет данных'
        else:
            number=max(0,min(float(value),10)); raw=f'{number:.1f}'.rstrip('0').rstrip('.')
            shown=f'{raw} ч' if key=='sleep' else f'{raw}/10'
        rows.append(f'<div class="opora-progress-metric"><span>{label}</span><b class="{"is-empty" if missing else ""}">{shown}</b></div>')
    body=''.join(rows)
    markup=f'<div class="opora-progress-week">{body}</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_achievements(items,limit=3,*,render=True):
    rows=[]
    for title,body,unlocked in list(items)[:max(0,min(limit,3))]:
        state='unlocked' if unlocked else 'current'
        rows.append(f'<div class="opora-progress-achievement is-{state}"><i>{icon("check" if unlocked else "calendar",size=17)}</i>'
                    f'<div><b>{_safe(title)}</b><span>{_safe(body)}</span></div></div>')
    content=''.join(rows) or '<div class="opora-progress-empty"><b>Пока мало данных</b><span>Значимые этапы появятся здесь.</span></div>'
    markup=f'<div class="opora-progress-achievements">{content}</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_pattern(item,*,render=True):
    if item:
        title=display_text(item.get('text'),'Пока мало данных'); count=item.get('record_count')
        body=f'Основано на записях: {count}' if count is not None else 'Подтверждённое личное наблюдение'
    else:title,body='Пока мало данных','Отмечай состояние несколько дней, чтобы увидеть закономерности.'
    markup=f'<div class="opora-progress-pattern"><small>Наблюдение</small><b>{_safe(title)}</b><span>{_safe(body)}</span></div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_navigation_card(title,subtitle,route,*,key,render=True):
    return hub_action_card(title,subtitle,route,icon_name='insights',key=f'progress_{key}',render=render)

def progress_metric_cards(metrics,*,render=True):
    """Progress-family metric grid that never clips a missing value."""
    cards=[]
    for label,value in metrics:
        shown=display_text(value,'Нет данных')
        empty=shown=='Нет данных'
        cards.append(f'<div class="opora-progress-report-metric"><span>{_safe(label)}</span><b class="{"is-empty" if empty else ""}">{_safe(shown)}</b></div>')
    markup='<div class="opora-progress-report-grid">'+''.join(cards)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_compact_rows(rows,*,render=True):
    markup='<div class="opora-progress-rows">'+''.join(
        f'<div><span>{_safe(label)}</span><b>{_safe(display_text(value,"Нет данных"))}</b></div>' for label,value in rows)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_report_summary(title,body,*,render=True):
    markup=f'<div class="opora-progress-report-summary"><small>Итоги недели</small><b>{_safe(title)}</b><span>{_safe(body)}</span></div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_full_achievements(items,*,render=True):
    rows=[]
    for title,body,done in items:
        rows.append(f'<div class="opora-progress-full-achievement {"is-done" if done else ""}"><i>{icon("check" if done else "calendar",size=17)}</i><div><b>{_safe(title)}</b><span>{_safe(body)}</span><small>{"Достигнуто" if done else "Впереди"}</small></div></div>')
    markup='<div class="opora-progress-full-achievements">'+''.join(rows)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def progress_pattern_item(item,*,confirmed=False,render=True):
    label='Подтверждено' if confirmed else 'Ожидает подтверждения'
    explanation=item.get('evidence',{}).get('explanation','')
    markup=(f'<div class="opora-progress-pattern-item {"is-confirmed" if confirmed else ""}"><small>{label}</small>'
            f'<b>{_safe(item.get("text"))}</b><span>{_safe(explanation)}</span>'
            f'<em>Основано на записях: {_safe(item.get("record_count"))}</em></div>')
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def empty_state(title='Пока ничего нет',body='Добавь первую запись',*,render=True):return card(title or 'Пока ничего нет',body or 'Добавь первую запись',surface='soft',render=render)
def action_row(title,body,key,*,kind='secondary',disabled=False,icon=None):
    """Compatibility helper reserved for state-mutating legacy actions."""
    return st.button(display_text(title),key=key,type=kind,disabled=disabled,use_container_width=True)
def back_button(label='Назад',*,key='back',icon=''):return st.button(display_text(label,'Назад'),key=key)

@st.cache_data(show_spinner=False)
def image_data_uri(path):
    """Return a data URI for an immutable local image without rereading it per rerun."""
    if not path:return None
    p=Path(path); p=p if p.is_absolute() else ASSET_ROOT/p
    try:r=p.resolve(strict=True);r.relative_to(ASSET_ROOT.resolve())
    except (OSError,ValueError,RuntimeError):return None
    if not r.is_file() or r.suffix.lower() not in ALLOWED_IMAGE_SUFFIXES:return None
    mime=mimetypes.types_map.get(r.suffix.lower())
    if mime not in {'image/jpeg','image/png','image/webp'}:return None
    return f'data:{mime};base64,'+base64.b64encode(r.read_bytes()).decode()

def hero_image(title,body='',image=None,*,position='center',kicker='',value=None,home=False,render=True):
    uri=image_data_uri(image)
    overlay=('linear-gradient(90deg,rgba(20,32,27,.70) 0%,rgba(20,32,27,.45) 42%,'
             'rgba(20,32,27,.12) 72%,rgba(20,32,27,.02) 100%)' if home else
             'linear-gradient(90deg,rgba(25,38,32,.65),rgba(25,38,32,.05))')
    style=f"background-image:{overlay},url('{uri}');background-position:{_safe(position)}" if uri else ''
    classes='opora-hero'+(' opora-hero--home' if home else '')+(' opora-hero--fallback' if not uri else '')
    markup=f'<div class="{classes}" style="{style}">'+(f'<small>{_safe(kicker)}</small>' if kicker else '')+(f'<strong>{_safe(value)}</strong>' if value is not None else '')+f'<b>{_safe(title)}</b><p>{_safe(body)}</p></div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

def format_home_metric(value,*,sleep=False):
    v=display_text(value)
    try:n=float(v)
    except (TypeError,ValueError):return 'Не отмечено'
    if not sleep:return f'{n:g}/10'
    hours=int(n); minutes=round((n-hours)*60)
    if minutes == 60:hours,minutes=hours+1,0
    return f'{hours} ч {minutes} мин' if minutes else f'{hours} ч'
def reminder_rows(items,*,home=False,render=True):
    markup='<div class="opora-card opora-list'+(' opora-list--home' if home else '')+'">'+''.join(f'<div class="opora-reminder"><b>{_safe(t,"—")}</b><span>{_safe(x,"Напоминание")}</span></div>' for t,x in items)+'</div>'
    if render:st.markdown(markup,unsafe_allow_html=True)
    return markup

VISIBLE_ROUTES=frozenset({'home','progress','support','care','about','checkin','statistics','weekly','achievements','patterns','sos','plan','profile','helps','nutrition','human_help','post_use','find_help','help_detail','saved_help','help_guide','medical_help','medical_detail','medical_emergency','settings','reminders','motivation','more','demo_settings','ai'})

def resolve_route(query_value,session_value='home'):
    if isinstance(query_value,(list,tuple)):query_value=query_value[0] if query_value else None
    return query_value if query_value in VISIBLE_ROUTES else (session_value if session_value in VISIBLE_ROUTES else 'home')

def inject_design_system():st.markdown(DESIGN_SYSTEM_CSS,unsafe_allow_html=True)

DESIGN_SYSTEM_CSS='''<style>
:root{--bg:#f8f8f6;--surface:#fff;--text:#202321;--muted:#7b817d;--border:#e8e8e4;--accent:#4f806c;--accent-soft:#eaf2ee;--blue:#eaf2f7;--coral:#f9e9e6;--amber:#f7f0e4;--safe:env(safe-area-inset-bottom,0px)}*{box-sizing:border-box}html,body,.stApp,[data-testid="stAppViewContainer"]{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--text);background:#ecece9!important;max-width:100%;overflow-x:clip}[data-testid="stHeader"],#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important}[data-testid="stMain"]{width:418px;max-width:calc(100vw - 32px);min-height:100dvh;margin:auto;background:var(--bg);border-radius:28px;box-shadow:0 14px 38px #27362e12}[data-testid="stMainBlockContainer"]{width:100%!important;max-width:100%!important;min-width:0!important;padding:18px 16px calc(76px + var(--safe))!important}[data-testid="stMainBlockContainer"]>div{width:100%!important;max-width:100%!important;min-width:0!important}.opora-home-header{margin:0 0 16px}.opora-home-header p{margin:0}.opora-home-brand{font-size:20px;font-weight:700;line-height:1.2;letter-spacing:-.02em}.opora-home-greeting{margin-top:3px!important;font-size:12.5px;color:var(--muted);line-height:1.35}.opora-screen-header{margin:0 0 17px}.opora-screen-header h1{font-size:24px;line-height:1.15;font-weight:700;margin:6px 0 4px;letter-spacing:-.025em}.opora-screen-header p,.opora-card p{font-size:13px;line-height:1.42;color:var(--muted);margin:4px 0 0}.opora-section-header{display:flex;align-items:end;justify-content:space-between;gap:8px;margin:22px 0 9px}.opora-section-header h2{font-size:17px;font-weight:700;margin:0}.opora-section-header p{font-size:12px;color:var(--muted);margin:2px 0 0}.opora-section-header>span{font-size:12px;color:var(--accent)}.opora-card{background:var(--surface);border:1px solid var(--border);border-radius:15px;padding:13px 14px;margin:8px 0;box-shadow:none}.opora-card--soft{background:#f2f2ef}.opora-card--accent,.opora-card--success{background:var(--accent-soft)}.opora-card--info{background:var(--blue)}.opora-card--alert{background:var(--coral)}.opora-card--warning{background:var(--amber)}.opora-title{display:block;font-size:14px;font-weight:650}.opora-value{display:block;font-size:50px;line-height:1;margin-bottom:6px;letter-spacing:-.05em}.opora-hero{width:100%;max-width:100%;min-width:0;height:164px;border-radius:19px;padding:16px;margin:8px 0 18px;color:#fff;background-size:cover;background-position:center;display:flex;flex-direction:column;justify-content:flex-end}.opora-hero--home{height:175px;border-radius:20px;overflow:hidden}.opora-hero--fallback{color:var(--text);background:radial-gradient(circle at 84% 20%,#ffffffc7 0 8%,transparent 29%),linear-gradient(135deg,#bed8cc,#e8ece4 61%,#ded4c2)}.opora-hero strong{font-size:52px;line-height:.9;letter-spacing:-.05em}.opora-hero b{font-size:14px;margin-top:7px}.opora-hero p{font-size:12px;margin:5px 0 0;opacity:.78;max-width:270px}.opora-metric-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.opora-metric{min-width:0;height:84px;margin:0;display:grid;grid-template-columns:minmax(0,1fr) auto;align-content:space-between}.opora-metric span{font-size:12px;color:var(--muted)}.opora-metric svg{color:var(--accent)}.opora-metric strong{min-width:0;overflow-wrap:anywhere;grid-column:1/-1;font-size:21px;line-height:1.1}.opora-metric strong.is-empty{font-size:12.5px;color:var(--muted);font-weight:500}.opora-chip{display:inline-flex;padding:3px 8px;border-radius:99px;background:#eff0ed;font-size:11px;color:var(--muted)}.opora-info{display:flex;gap:10px}.opora-list{padding:4px 13px}.opora-reminder{min-height:47px;display:grid;grid-template-columns:50px 1fr;align-items:center;border-bottom:1px solid var(--border);font-size:13px}.opora-reminder:last-child{border:0}.opora-reminder b{color:var(--accent)}
[class*="st-key-home_primary_"]{margin-top:10px}[class*="st-key-home_primary_"] button{font-weight:650!important}
[class*="st-key-home_support_"]{width:100%;max-width:100%;min-width:0}[class*="st-key-home_support_"] button{position:relative;width:100%;max-width:100%;min-width:0;min-height:72px!important;justify-content:flex-start!important;gap:11px!important;padding:11px 42px 11px 13px!important;border:0!important;border-radius:16px!important;color:var(--text)!important;text-align:left!important;box-shadow:none!important}[class*="st-key-home_support_coral_"] button{background:var(--coral)!important}[class*="st-key-home_support_blue_"] button{background:var(--blue)!important}[class*="st-key-home_support_"] button:after{content:"›";position:absolute;right:13px;top:50%;transform:translateY(-50%);font-size:19px;color:#8b918d}[class*="st-key-home_support_"] button [data-testid="stIconMaterial"]{font-size:20px!important;color:var(--accent)!important}[class*="st-key-home_support_"] button [data-testid="stMarkdownContainer"]{min-width:0;max-width:100%}[class*="st-key-home_support_"] button p{min-width:0;max-width:100%;overflow-wrap:anywhere;white-space:pre-line!important;font-size:12px!important;line-height:1.35!important;color:var(--muted)!important;text-align:left!important}[class*="st-key-home_support_"] button p::first-line{font-size:14px!important;font-weight:650!important;color:var(--text)!important}
/* Progress presentation is isolated; shared cards, navigation, and Home remain unchanged. */
.opora-progress-section-header{display:block;width:100%;max-width:100%;min-width:0;margin:0!important;padding:0!important;border:0;min-height:0;font-size:17px;font-weight:700;line-height:1.2;color:#202321;letter-spacing:-.015em}.opora-progress-summary,.opora-progress-calendar,.opora-progress-week,.opora-progress-achievements,.opora-progress-pattern{width:100%;max-width:100%;min-width:0;background:#fff;border:1px solid #e4e8e5;box-shadow:none}.opora-progress-summary{display:flex;align-items:flex-end;gap:14px;margin:0;border-radius:18px;padding:16px}.opora-progress-summary>strong{font-size:46px;font-weight:750;line-height:.95;letter-spacing:-.045em}.opora-progress-summary>div{min-width:0;padding-bottom:2px}.opora-progress-summary b,.opora-progress-summary span{display:block}.opora-progress-summary b{font-size:13px;font-weight:650}.opora-progress-summary span{margin-top:4px;font-size:12px;line-height:1.3;color:var(--muted)}.opora-progress-calendar{border-radius:17px;padding:14px}.opora-progress-calendar>b{display:block;margin-bottom:12px;font-size:14px;font-weight:650}.opora-progress-days{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:6px;width:100%;max-width:294px}.opora-progress-day{display:block;width:100%;aspect-ratio:1;border-radius:7px;background:#ecefeb}.opora-progress-day--recorded{background:#bcd8ca}.opora-progress-day--interrupted{background:#efc5bd}.opora-progress-legend{display:flex;flex-wrap:wrap;gap:7px 13px;margin-top:11px;font-size:10.5px;color:var(--muted)}.opora-progress-legend span{display:inline-flex;align-items:center;gap:5px}.opora-progress-legend i{width:8px;height:8px;border-radius:3px;background:#ecefeb}.opora-progress-legend .is-recorded{background:#bcd8ca}.opora-progress-legend .is-interrupted{background:#efc5bd}.opora-progress-week{border-radius:15px;padding:7px 14px}.opora-progress-metric{padding:9px 0;border-bottom:1px solid #edf0ee}.opora-progress-metric:last-child{border:0}.opora-progress-metric>div{display:flex;justify-content:space-between;gap:10px;margin-bottom:6px;font-size:12.5px}.opora-progress-metric b{font-size:12px}.opora-progress-metric>i{display:block;height:4px;border-radius:99px;background:#edf0ee;overflow:hidden}.opora-progress-metric em{display:block;height:100%;border-radius:inherit;background:#76a08d}.opora-progress-achievements{border-radius:15px;padding:0 13px}.opora-progress-achievement{display:flex;align-items:center;min-height:61px;gap:10px;border-bottom:1px solid #edf0ee}.opora-progress-achievement:last-child{border:0}.opora-progress-achievement>i{display:flex;flex:0 0 32px;width:32px;height:32px;align-items:center;justify-content:center;border-radius:9px;background:#eaf2ee;color:#4f806c}.opora-progress-achievement>div{min-width:0}.opora-progress-achievement b,.opora-progress-achievement span{display:block;overflow-wrap:anywhere}.opora-progress-achievement b{font-size:13.5px;font-weight:650}.opora-progress-achievement span,.opora-progress-pattern span,.opora-progress-empty span{margin-top:2px;font-size:12px;line-height:1.3;color:var(--muted)}.opora-progress-achievement.is-current{opacity:.72}.opora-progress-pattern{border-radius:15px;padding:13px 14px;background:#f2f5f3}.opora-progress-pattern b,.opora-progress-pattern span{display:block;min-width:0;overflow-wrap:anywhere}.opora-progress-pattern b{font-size:13.5px;font-weight:650;line-height:1.35}.opora-progress-empty{padding:12px 0}.opora-progress-empty b,.opora-progress-empty span{display:block}
.opora-progress-summary-empty b,.opora-progress-summary-empty span{display:block}.opora-progress-summary-empty b{font-size:15px;font-weight:650}.opora-progress-summary-empty span{margin-top:5px;font-size:12px;color:#747b77}.opora-progress-metric{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;min-height:46px;padding:0;border-bottom:1px solid #eef0ee}.opora-progress-metric:last-child{border:0}.opora-progress-metric>span{min-width:0;font-size:13px}.opora-progress-metric>b{white-space:nowrap;font-size:13px;font-weight:650}.opora-progress-metric>b.is-empty{font-size:12px;font-weight:450;color:#747b77}.opora-progress-pattern small{display:block;margin-bottom:5px;font-size:11.5px;color:#4f806c}.opora-progress-report-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;width:100%;max-width:100%;min-width:0}.opora-progress-report-metric{display:flex;flex-direction:column;justify-content:space-between;width:100%;max-width:100%;min-width:0;min-height:78px;padding:11px 12px;background:#fff;border:1px solid #e4e8e5;border-radius:12px}.opora-progress-report-metric span{font-size:11.5px;line-height:1.25;color:#747b77}.opora-progress-report-metric b{min-width:0;margin-top:8px;font-size:20px;font-weight:650;line-height:1.15;white-space:normal;overflow-wrap:anywhere}.opora-progress-report-metric b.is-empty{font-size:12px;font-weight:450;color:#747b77}.opora-progress-rows{width:100%;max-width:100%;min-width:0;padding:0 13px;background:#fff;border:1px solid #e4e8e5;border-radius:16px}.opora-progress-rows>div{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;min-height:46px;border-bottom:1px solid #eef0ee}.opora-progress-rows>div:last-child{border:0}.opora-progress-rows span,.opora-progress-rows b{min-width:0;font-size:12.5px}.opora-progress-rows b{font-weight:600;text-align:right;white-space:normal;overflow-wrap:anywhere}.opora-progress-report-summary{width:100%;max-width:100%;min-width:0;padding:14px;background:#eff4f1;border:1px solid #dde8e2;border-radius:16px}.opora-progress-report-summary small,.opora-progress-report-summary b,.opora-progress-report-summary span{display:block}.opora-progress-report-summary small{font-size:11.5px;color:#4f806c}.opora-progress-report-summary b{margin-top:5px;font-size:14px;font-weight:650}.opora-progress-report-summary span{margin-top:4px;font-size:12px;line-height:1.4;color:#747b77}.opora-progress-full-achievements{display:grid;gap:9px;width:100%;max-width:100%;min-width:0}.opora-progress-full-achievement{display:flex;align-items:center;gap:11px;min-height:68px;padding:12px 13px;background:#fff;border:1px solid #e4e8e5;border-radius:16px}.opora-progress-full-achievement>i{display:flex;flex:0 0 32px;width:32px;height:32px;align-items:center;justify-content:center;border-radius:9px;background:#eaf2ee;color:#4f806c}.opora-progress-full-achievement>div{min-width:0}.opora-progress-full-achievement b,.opora-progress-full-achievement span,.opora-progress-full-achievement small{display:block;overflow-wrap:anywhere}.opora-progress-full-achievement b{font-size:14px;font-weight:650}.opora-progress-full-achievement span{margin-top:2px;font-size:12px;color:#747b77}.opora-progress-full-achievement small{margin-top:4px;font-size:11.5px;color:#747b77}.opora-progress-full-achievement.is-done{background:#f7faf8}.opora-progress-pattern-item{width:100%;max-width:100%;min-width:0;margin:0 0 9px;padding:13px 14px;background:#fff;border:1px solid #e4e8e5;border-radius:16px}.opora-progress-pattern-item.is-confirmed{background:#eff4f1;border-color:#dde8e2}.opora-progress-pattern-item small,.opora-progress-pattern-item b,.opora-progress-pattern-item span,.opora-progress-pattern-item em{display:block;min-width:0;overflow-wrap:anywhere}.opora-progress-pattern-item small{font-size:11.5px;color:#4f806c}.opora-progress-pattern-item b{margin-top:5px;font-size:14px;font-weight:650;line-height:1.35}.opora-progress-pattern-item span{margin-top:5px;font-size:12px;line-height:1.4;color:#747b77}.opora-progress-pattern-item em{margin-top:7px;font-size:11.5px;font-style:normal;color:#747b77}[class*="st-key-pattern_actions_"] [data-testid="stHorizontalBlock"]{width:100%;max-width:100%;min-width:0;gap:8px!important}[class*="st-key-pattern_actions_"] [data-testid="stColumn"]{min-width:0!important}[class*="st-key-pattern_actions_"] button{width:100%;min-width:0;min-height:40px;padding:6px!important;border-radius:12px!important;font-size:12.5px!important;white-space:normal!important}
/* Home visual rhythm is deliberately isolated from shared screens and navigation. */
.opora-home-header{margin:0 0 12px}.opora-home-brand{font-size:21px}.opora-home-greeting{font-size:13px}.opora-hero--home{width:100%;max-width:100%;height:180px;padding:17px;border-radius:20px;margin:0 0 22px;background-size:cover;background-position:center}.opora-hero--home strong{font-size:56px;font-weight:750;line-height:.9;color:#fff}.opora-hero--home b{font-size:14px;font-weight:650;margin-top:7px}.opora-hero--home p{font-size:12px;line-height:1.3;margin-top:5px;max-width:245px;color:rgba(255,255,255,.82);opacity:1}.opora-hero--home.opora-hero--fallback{background:radial-gradient(circle at 82% 24%,rgba(255,255,255,.82) 0 9%,transparent 27%),radial-gradient(circle at 72% 78%,rgba(79,128,108,.16) 0 12%,transparent 34%),linear-gradient(135deg,#bdd7ca 0%,#e7ece3 61%,#ddd2bf 100%);box-shadow:inset 0 0 0 1px rgba(58,89,74,.07)}.opora-home-section-header{display:flex;align-items:center;justify-content:space-between;width:100%;max-width:100%;min-width:0;margin:0 0 10px}.opora-home-section-header h2{min-width:0;font-size:17px;font-weight:700;line-height:1.2;letter-spacing:-.015em;margin:0}.opora-home-section-header span{font-size:12px;color:#737b76}.opora-metric-grid--home{width:100%;max-width:100%;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-bottom:14px}.opora-metric-grid--home .opora-metric{min-width:0;height:82px;min-height:82px;margin:0;padding:11px 13px;background:#fff;border:1px solid #e4e8e5;border-radius:15px;box-shadow:0 1px 2px rgba(30,45,37,.02)}.opora-metric-grid--home .opora-metric span{font-size:12px;font-weight:450;color:#727a75}.opora-metric-grid--home .opora-metric svg{width:17px;height:17px;color:#5f8a77}.opora-metric-grid--home .opora-metric strong{font-size:23px;font-weight:700;line-height:1;color:#202321}.opora-metric-grid--home .opora-metric strong.is-empty{font-size:12px;font-weight:450;color:#8a908c}[class*="st-key-home_primary_"]{margin:0!important}[class*="st-key-home_primary_"] button{height:48px!important;min-height:48px!important;border-radius:13px!important;background:#4f806c!important;font-size:14px!important;font-weight:650!important;box-shadow:none!important}.opora-home-reason{width:100%;margin:20px 0 14px;padding:13px 15px;background:#fff;border:1px solid #e4e8e5;border-radius:15px;box-shadow:none}.opora-home-reason span{display:block;font-size:12px;font-weight:450;line-height:1.3;color:#737b76;margin-bottom:6px}.opora-home-reason p{margin:0;font-size:14px;font-weight:600;line-height:1.35;color:#202321}[class*="st-key-home_support_"]{margin:0!important}[class*="st-key-home_support_"] button{height:76px!important;min-height:76px!important;padding:12px 42px 12px 14px!important;border-radius:15px!important;align-items:center!important}[class*="st-key-home_support_coral_"] button{background:#f8e9e6!important;border:1px solid rgba(173,90,79,.14)!important}[class*="st-key-home_support_blue_"]{margin-top:10px!important}[class*="st-key-home_support_blue_"] button{background:#eaf2f7!important;border:1px solid rgba(75,112,132,.13)!important}[class*="st-key-home_support_"] button [data-testid="stIconMaterial"]{font-size:18px!important}[class*="st-key-home_support_"] button p{font-size:12px!important;font-weight:400!important;line-height:1.25!important;color:#747b77!important}[class*="st-key-home_support_"] button p::first-line{font-size:14px!important;font-weight:650!important;color:#202321!important}.st-key-home_today_header{width:100%;max-width:100%;min-width:0;margin:22px 0 10px!important}.st-key-home_today_header [data-testid="stHorizontalBlock"]{width:100%!important;max-width:100%!important;min-width:0!important;align-items:center!important;gap:.5rem!important}.st-key-home_today_header [data-testid="stColumn"]{min-width:0!important}.st-key-home_today_header [data-testid="stColumn"]:last-child{display:flex!important;justify-content:flex-end!important;align-items:center!important}.st-key-home_today_header [data-testid="stButton"]{width:auto!important;margin-left:auto!important}.st-key-home_today_header button{width:auto!important;min-height:28px!important;height:28px!important;padding:0 2px!important;border:0!important;background:transparent!important;color:#5f7f71!important;font-size:12.5px!important;font-weight:500!important;box-shadow:none!important}.st-key-home_today_header .opora-home-section-header{margin:0}.opora-list--home{width:100%;margin:0 0 20px;padding:0 13px;background:#fff;border:1px solid #e4e8e5;border-radius:15px;overflow:hidden;box-shadow:none}.opora-list--home .opora-reminder{min-height:48px;padding:0;grid-template-columns:58px minmax(0,1fr);border-bottom:1px solid #eef0ee}.opora-list--home .opora-reminder b{font-size:12.5px;font-weight:650;color:#4f806c}.opora-list--home .opora-reminder span{min-width:0;font-size:13px;font-weight:500;color:#333936}.opora-list--home .opora-reminder:last-child{border-bottom:0}
[data-testid="stButton"] button[kind="primary"]{min-height:47px;border-radius:13px;background:var(--accent);border-color:var(--accent);color:#fff;box-shadow:none}
[class*="st-key-back_"]{width:max-content!important}[class*="st-key-back_"] button{width:auto!important;min-height:32px!important;height:32px;padding:0 3px!important;background:transparent!important;border:0!important;box-shadow:none!important;color:var(--accent)!important;font-size:13px!important}
.st-key-bottom_nav{width:418px;max-width:100%;height:62px;margin:0 auto}.st-key-bottom_nav [data-testid="stHorizontalBlock"]{width:100%!important;max-width:100%!important;display:flex!important;flex-wrap:nowrap!important;gap:0!important}.st-key-bottom_nav [data-testid="stHorizontalBlock"]>[data-testid="stElementContainer"]{flex:1 1 0!important;width:20%!important;max-width:20%!important;min-width:0!important}.st-key-bottom_nav [data-testid="stButton"]{width:100%!important;max-width:100%!important;min-width:0!important}.st-key-bottom_nav button{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;width:100%!important;height:62px!important;min-height:62px!important;padding:4px 1px 3px!important;gap:2px!important;border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;color:#858b87!important;font-size:10px!important;font-weight:520!important;line-height:1.05!important;white-space:nowrap!important}.st-key-bottom_nav button>div{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:2px!important;min-width:0!important}.st-key-bottom_nav button [data-testid="stMarkdownContainer"]{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;visibility:visible!important;opacity:1!important;height:auto!important;overflow:visible!important;min-width:0!important}.st-key-bottom_nav button p{display:block!important;visibility:visible!important;opacity:1!important;height:auto!important;overflow:visible!important;margin:0!important;font-size:10px!important;font-weight:520!important;line-height:1.05!important;white-space:nowrap!important;color:inherit!important}.st-key-bottom_nav button [data-testid="stIconMaterial"]{display:flex!important;flex:0 0 27px!important;align-items:center!important;justify-content:center!important;width:30px!important;height:27px!important;margin:0!important;border-radius:9px!important;background:transparent!important;font-size:18px!important;color:#7f8682!important}.st-key-bottom_nav button[kind="primary"]{color:var(--accent)!important;background:transparent!important}.st-key-bottom_nav button[kind="primary"] [data-testid="stIconMaterial"]{color:var(--accent)!important;background:var(--accent-soft)!important}
div[data-testid="stForm"]{border:1px solid var(--border);border-radius:15px;padding:13px;background:#fff}[data-testid="stWidgetLabel"] p{font-size:13px!important}[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,[data-testid="stDateInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"]>div>div{border-color:var(--border);border-radius:11px;min-height:45px}.stFormSubmitButton>button{min-height:47px;border-radius:12px;font-weight:650;background:var(--accent);border-color:var(--accent)}[data-testid="stBottomBlockContainer"]{padding:0 max(0px,calc((100% - 418px)/2)) var(--safe)!important;background:rgba(248,248,246,.97)!important;border-top:1px solid var(--border)!important;box-shadow:0 -1px 5px #20232108!important;backdrop-filter:blur(12px)}
.stFormSubmitButton>button{height:47px!important;min-height:47px!important;border-radius:13px!important;background:var(--accent)!important;border:1px solid var(--accent)!important;color:#fff!important;box-shadow:none!important}[class*="st-key-danger_"] button{min-height:46px!important;border-radius:13px!important;background:#fffafa!important;border:1px solid #e5bbb4!important;color:#a5564b!important;box-shadow:none!important}
h1{font-size:24px!important}h2{font-size:18px!important}h3{font-size:16px!important}@media(max-width:600px){html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--bg)!important}[data-testid="stMain"]{width:100%!important;max-width:100%!important;margin-left:0!important;margin-right:0!important;border-radius:0!important;box-shadow:none!important}[data-testid="stMainBlockContainer"]{width:100%!important;max-width:100%!important;min-width:0!important;padding:16px 16px calc(76px + var(--safe)) 16px!important}[data-testid="stMainBlockContainer"]>div{max-width:100%!important;min-width:0!important}.st-key-bottom_nav{width:100%!important;max-width:100%!important;min-width:0!important}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}
/* Shared hub design book: one rail, rhythm, surface, and action geometry. */
:root{--opora-space-xs:4px;--opora-space-sm:8px;--opora-space-md:12px;--opora-space-lg:16px;--opora-space-xl:20px;--opora-space-2xl:24px;--opora-page-inset:16px;--opora-card-radius:16px;--opora-card-border:#E4E8E5;--opora-background:#F8F8F6;--opora-surface:#FFFFFF;--opora-accent:#4F806C}
[class*="st-key-hub_screen_"]{width:100%;max-width:100%;min-width:0}
[data-testid="stMainBlockContainer"]:has([class*="st-key-hub_screen_"]){padding-left:var(--opora-page-inset)!important;padding-right:var(--opora-page-inset)!important}
[class*="st-key-hub_screen_"] .opora-screen-header,[class*="st-key-hub_screen_"] .opora-home-header{margin:0 0 var(--opora-space-md)}
[class*="st-key-hub_screen_"] .opora-section-header{margin:var(--opora-space-xl) 0 var(--opora-space-sm)}
[class*="st-key-hub_section_"]{width:100%;max-width:100%;min-width:0}
[class*="st-key-hub_card_group_"]{display:grid;width:100%;max-width:100%;min-width:0;gap:var(--opora-space-sm)}
[class*="st-key-hub_screen_"] .opora-card{width:100%;max-width:100%;min-width:0;border-color:var(--opora-card-border);border-radius:var(--opora-card-radius);box-shadow:none}
[class*="st-key-hub_action_"]{width:100%!important;max-width:100%!important;min-width:0!important;margin:0!important}
[class*="st-key-hub_action_"] button{position:relative;display:flex!important;width:100%!important;max-width:100%!important;min-width:0!important;min-height:68px!important;align-items:center!important;justify-content:flex-start!important;gap:0!important;padding:12px 42px 12px 14px!important;background:var(--opora-surface)!important;border:1px solid var(--opora-card-border)!important;border-radius:var(--opora-card-radius)!important;color:var(--text)!important;text-align:left!important;box-shadow:none!important}
[class*="st-key-hub_action_"] button > div{display:flex!important;flex-direction:row!important;align-items:center!important;justify-content:flex-start!important;width:100%!important;max-width:100%!important;min-width:0!important;margin:0!important;padding:0!important;gap:0!important}
[class*="st-key-hub_action_"] button:after{content:"›";position:absolute;right:14px;top:50%;width:18px;transform:translateY(-50%);font-size:18px;line-height:1;text-align:center;color:#929994}
[class*="st-key-hub_action_"] button > div > [data-testid="stIconMaterial"],[class*="st-key-hub_action_"] button [data-testid="stIconMaterial"]{display:inline-flex!important;flex:0 0 32px!important;width:32px!important;height:32px!important;margin:0!important;align-items:center!important;justify-content:center!important;border-radius:8px!important;background:var(--accent-soft)!important;font-size:18px!important;color:var(--opora-accent)!important}
[class*="st-key-hub_action_"] button [data-testid="stMarkdownContainer"]{display:block!important;flex:1 1 auto!important;width:auto!important;max-width:100%!important;min-width:0!important;margin:0 0 0 10px!important;padding:0!important;overflow:hidden;text-align:left!important}
[class*="st-key-hub_action_"] button p{min-width:0!important;margin:0!important;overflow-wrap:anywhere;white-space:pre-line!important;font-size:12px!important;font-weight:430!important;line-height:1.3!important;color:var(--muted)!important;text-align:left!important}
[class*="st-key-hub_action_"] button p::first-line{font-size:14px!important;font-weight:650!important;color:var(--text)!important}
[class*="st-key-hub_action_coral_"] button{background:var(--coral)!important}
[class*="st-key-hub_action_blue_"] button{background:var(--blue)!important}
.st-key-hub_screen_home .opora-hero--home{margin:0 0 var(--opora-space-xl)}
.st-key-hub_screen_home .opora-metric-grid--home{margin-bottom:var(--opora-space-md)}
.st-key-hub_screen_home [class*="st-key-home_primary_"]{margin:0 0 var(--opora-space-xl)!important}
.st-key-hub_screen_home .opora-home-reason{margin:0 0 var(--opora-space-md)}
</style>'''
