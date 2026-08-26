"""Reusable mobile-first presentation helpers for the Streamlit interface."""

import html
import streamlit as st


# Streamlit 1.62 renders these local Material Symbols without an external icon
# service. Keeping the navigation contract in one data structure also makes it
# straightforward to validate without depending on Streamlit's generated DOM.
NAV_ITEMS = (
    ("Главная", "home", ":material/home:"),
    ("Прогресс", "progress", ":material/monitoring:"),
    ("Помощь", "support", ":material/favorite:"),
    ("Забота", "care", ":material/spa:"),
    ("Я", "about", ":material/person:"),
)


def display_text(value, empty=""):
    """Return user-facing text without ever leaking Python's ``None``."""
    return empty if value is None else str(value)


def inject_design_system():
    st.markdown("""
    <style>
    :root{--app:#F6F5F1;--card:#FFF;--ink:#202522;--muted:#737B76;
      --accent:#326B58;--soft:#E7F0EB;--line:#E6E3DC;--sos:#C95E55;--sossoft:#F8E9E7;
      --opora-accent:var(--accent);--opora-muted:var(--muted);--opora-nav-bg:rgba(255,255,255,.98);
      --opora-border:var(--line);--opora-active-soft:var(--soft)}
    html,body,[class*="css"]{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--ink)}
    html,body,.stApp,[data-testid="stAppViewContainer"]{background:#E9E7E2!important}
    [data-testid="stAppViewContainer"]>.main{width:410px;max-width:420px;min-height:100vh;
      margin:0 auto;background:var(--app);border-radius:30px;box-shadow:0 12px 40px rgba(32,37,34,.09);overflow:hidden}
    .block-container{width:100%!important;max-width:420px!important;min-height:100vh;
      padding:22px 18px calc(85px + env(safe-area-inset-bottom, 0px))!important}
    [data-testid="stSidebar"],[data-testid="collapsedControl"],[data-testid="stHeader"],
    [data-testid="stToolbar"],#MainMenu,footer,[data-testid="stDecoration"]{display:none!important}
    h1{font-size:30px!important;line-height:1.12!important;margin:0 0 4px!important;letter-spacing:-.035em}
    h2,h3{letter-spacing:-.02em;color:var(--ink)}
    h2{font-size:21px!important;margin-top:25px!important} h3{font-size:17px!important}
    p,label,.stCaption{line-height:1.45}.stCaption{color:var(--muted)!important;font-size:13px!important}
    .opora-card{background:var(--card);border:1px solid var(--line);border-radius:20px;
      padding:16px 17px;margin:9px 0;color:var(--ink);box-shadow:0 1px 2px rgba(32,37,34,.025)}
    .opora-card--hero{padding:20px;background:linear-gradient(145deg,#fff,#F0F5F1)}
    .opora-kicker{color:var(--muted);font-size:13px;margin:0 0 3px}.opora-value{font-size:58px;
      line-height:1;font-weight:760;letter-spacing:-.055em;margin:2px 0 5px}.opora-title{font-size:16px;font-weight:700;margin:0 0 3px}
    .opora-copy{color:var(--muted);font-size:14px;margin:0}.soon{display:inline-block;background:var(--soft);
      color:var(--accent);padding:3px 8px;border-radius:999px;font-weight:700;font-size:11px;margin-bottom:5px}
    div.stButton>button,.stFormSubmitButton>button{width:100%;min-height:48px;border-radius:15px;
      font-weight:650;border-color:#DEDCD6;background:#fff;color:var(--ink);white-space:normal;text-align:left;padding:10px 14px}
    div.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primary"]{background:var(--accent);color:#fff;border-color:var(--accent);text-align:center}
    div.stButton>button:hover{border-color:var(--accent);color:var(--accent)}
    div.stButton>button:focus-visible{outline:3px solid rgba(50,107,88,.28);outline-offset:2px}
    .st-key-bottom_nav{position:fixed!important;z-index:9999;bottom:0;left:50%;right:auto;
      transform:translateX(-50%);width:min(420px,100vw);max-width:420px;box-sizing:border-box;
      min-height:calc(62px + env(safe-area-inset-bottom, 0px));background:var(--opora-nav-bg);
      border-top:1px solid var(--opora-border);padding:5px 8px max(5px,env(safe-area-inset-bottom, 0px));
      -webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
    .st-key-bottom_nav [data-testid="stVerticalBlock"]{display:flex!important;flex-direction:row!important;
      flex-wrap:nowrap!important;align-items:stretch!important;justify-content:space-between!important;gap:2px!important}
    .st-key-bottom_nav [data-testid="stButton"]{flex:1 1 20%!important;min-width:0!important;
      max-width:20%!important;box-sizing:border-box!important}
    .st-key-bottom_nav div.stButton>button{display:flex!important;flex-direction:column!important;
      align-items:center!important;justify-content:center!important;gap:2px!important;width:100%!important;
      min-width:0!important;min-height:51px!important;border:0!important;border-radius:12px!important;
      background:transparent!important;padding:3px 1px!important;font-size:11px!important;line-height:1.1!important;
      font-weight:600!important;text-align:center!important;color:var(--opora-muted)!important;
      white-space:nowrap!important;box-shadow:none!important;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
    .st-key-bottom_nav div.stButton>button [data-testid="stIconMaterial"]{font-size:20px!important;
      width:20px!important;height:20px!important;line-height:20px!important;margin:0!important}
    .st-key-bottom_nav div.stButton>button[kind="primary"]{color:var(--opora-accent)!important;
      background:var(--opora-active-soft)!important}
    .st-key-bottom_nav div.stButton>button:hover{color:var(--opora-accent)!important;
      background:var(--opora-active-soft)!important;border:0!important}
    .st-key-bottom_nav div.stButton>button:active{color:var(--opora-accent)!important;
      background:var(--opora-active-soft)!important;transform:scale(.97)}
    .st-key-bottom_nav div.stButton>button:focus{color:var(--opora-muted)!important}
    .st-key-bottom_nav div.stButton>button[kind="primary"]:focus,
    .st-key-bottom_nav div.stButton>button[kind="primary"]:active{color:var(--opora-accent)!important}
    .st-key-bottom_nav div.stButton>button:focus-visible{outline:2px solid var(--opora-accent)!important;
      outline-offset:-2px!important;color:var(--opora-accent)!important}
    [data-testid="stVerticalBlock"]{gap:.55rem} [data-testid="stExpander"]{border-color:var(--line);border-radius:15px;background:#fff}
    [data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:15px;padding:10px}
    @media(max-width:600px){html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--app)!important}
      [data-testid="stAppViewContainer"]>.main{width:100%;max-width:none;margin:0;border-radius:0;box-shadow:none;overflow:visible}
      .block-container{max-width:none!important;padding:18px 16px calc(85px + env(safe-area-inset-bottom, 0px))!important}
      .st-key-bottom_nav{left:0!important;right:0!important;bottom:0!important;width:100%!important;
        max-width:none!important;transform:none!important}}
    @media(max-width:340px){.block-container{padding-left:13px!important;padding-right:13px!important}
      .st-key-bottom_nav div.stButton>button{font-size:10px}.opora-value{font-size:52px}}
    </style>""", unsafe_allow_html=True)


def card(title, body="", value=None, kicker=None, hero=False, badge=None):
    parts = [f'<div class="opora-card{" opora-card--hero" if hero else ""}">']
    if kicker: parts.append(f'<p class="opora-kicker">{html.escape(display_text(kicker))}</p>')
    if badge: parts.append(f'<span class="soon">{html.escape(display_text(badge))}</span>')
    if value is not None: parts.append(f'<p class="opora-value">{html.escape(display_text(value))}</p>')
    if title: parts.append(f'<p class="opora-title">{html.escape(display_text(title))}</p>')
    if body: parts.append(f'<p class="opora-copy">{html.escape(display_text(body))}</p>')
    parts.append('</div>'); st.markdown("".join(parts), unsafe_allow_html=True)


def action_row(title, body, key, *, kind="secondary", disabled=False):
    """One native, accessible button styled as a compact hub row."""
    label = f"{title}  ›" + (f"\n{body}" if body else "")
    return st.button(label, key=key, type=kind, disabled=disabled, use_container_width=True)


def empty_state(title, body="Пока ничего не добавлено"):
    card(title, body)
