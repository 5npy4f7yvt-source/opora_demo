"""Reusable mobile-first presentation helpers for the Streamlit interface."""

import html
import streamlit as st


def display_text(value, empty=""):
    """Return user-facing text without ever leaking Python's ``None``."""
    if value is None or str(value).strip().casefold() in {"none", "null", "nan", "nat"}:
        return empty
    return str(value)


def inject_design_system():
    st.markdown("""
    <style>
    :root{--app:#F6F5F1;--card:#FFF;--ink:#202522;--muted:#737B76;
      --accent:#326B58;--soft:#E7F0EB;--line:#E6E3DC;--sos:#C95E55;--sossoft:#F8E9E7}
    html,body,[class*="css"]{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--ink)}
    html,body,.stApp,[data-testid="stAppViewContainer"]{background:#E9E7E2!important}
    [data-testid="stAppViewContainer"]>.main{width:410px;max-width:420px;min-height:100vh;
      margin:0 auto;background:var(--app);border-radius:30px;box-shadow:0 12px 40px rgba(32,37,34,.09)}
    .block-container{width:100%!important;max-width:420px!important;min-height:100vh;padding:22px 18px 112px!important}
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
    .st-key-bottom_nav{position:fixed!important;z-index:1000;bottom:0;left:50%;right:auto;
      transform:translateX(-50%);width:min(420px,100vw);max-width:420px;min-height:68px;
      box-sizing:border-box;background:rgba(255,255,255,.96);border-top:1px solid var(--line);
      padding:7px 9px 9px;-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
    /* Hub rows keep title, subtitle and chevron as one native tap target. */
    [class*="st-key-row_"] button{position:relative;min-height:76px;padding:12px 42px 12px 15px!important}
    [class*="st-key-row_"] button:after{content:"›";position:absolute;right:16px;top:50%;transform:translateY(-50%);
      color:#8B928E;font-size:25px;font-weight:400}
    [class*="st-key-row_"] button [data-testid="stMarkdownContainer"] p{margin:0;line-height:1.3;font-size:13px;
      font-weight:450;color:var(--muted)}
    [class*="st-key-row_"] button [data-testid="stMarkdownContainer"]{min-width:0;overflow:visible}
    [class*="st-key-row_"] button [data-testid="stMarkdownContainer"] strong{display:block;margin-bottom:4px;
      color:var(--ink);font-size:16px;font-weight:680;white-space:normal;overflow-wrap:anywhere}
    /* Stable five-column tab bar. No button may grow into a vertical pill. */
    .st-key-bottom_nav [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;
      align-items:center!important;justify-content:space-between!important;flex-wrap:nowrap!important;
      gap:4px!important;width:100%!important;min-width:0!important;box-sizing:border-box!important}
    .st-key-bottom_nav [data-testid="column"]{display:block!important;flex:1 1 0!important;width:0!important;
      min-width:0!important;max-width:none!important;box-sizing:border-box!important;padding:0!important}
    .st-key-bottom_nav [data-testid="stButton"]{width:100%!important;min-width:0!important;box-sizing:border-box!important}
    .st-key-bottom_nav div.stButton>button{height:52px!important;min-height:52px!important;max-height:52px!important;
      width:100%!important;min-width:0!important;box-sizing:border-box!important;white-space:nowrap!important;
      border:0;background:transparent;padding:5px 2px!important;font-size:11px;text-align:center;color:var(--muted);
      border-radius:14px!important;line-height:1.15!important;overflow:hidden;box-shadow:none!important}
    .st-key-bottom_nav div.stButton>button [data-testid="stMarkdownContainer"]{width:100%;min-width:0}
    .st-key-bottom_nav div.stButton>button [data-testid="stMarkdownContainer"] p{line-height:1.15;margin:0;white-space:nowrap!important}
    .st-key-bottom_nav div.stButton>button[kind="primary"],
    .st-key-bottom_nav button[data-testid="stBaseButton-primary"]{color:var(--accent)!important;background:var(--soft)!important;box-shadow:none!important}
    .st-key-bottom_nav div.stButton>button:active,.st-key-bottom_nav div.stButton>button:focus{
      color:var(--accent)!important;background:var(--soft)!important}
    [class*="st-key-back_"]{width:max-content!important}
    [class*="st-key-back_"] button{border:0!important;background:transparent!important;color:var(--accent)!important;
      min-height:44px!important;width:auto!important;padding:6px 4px!important;box-shadow:none!important;font-weight:650}
    [data-testid="stTabs"] [data-baseweb="tab-list"]{gap:5px;overflow-x:auto;scrollbar-width:none;padding-bottom:3px}
    [data-testid="stTabs"] [data-baseweb="tab"]{flex:0 0 auto;min-width:max-content;height:43px;padding:0 13px;
      border-radius:12px;background:#fff;border:1px solid var(--line)}
    [data-testid="stCheckbox"]{background:#fff;border:1px solid var(--line);border-radius:13px;padding:9px 11px;margin:2px 0}
    [data-testid="stSlider"]{padding:4px 2px 10px}
    .breathing-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:7px 0 17px}
    .breathing-step{min-width:0;text-align:center;background:var(--soft);border:1px solid #D8E6DE;border-radius:16px;padding:12px 3px}
    .breathing-step strong{display:block;font-size:19px;line-height:1.15;color:var(--accent)}
    .breathing-step span{display:block;margin-top:3px;color:var(--muted);font-size:12px}
    [data-testid="stVerticalBlock"]{gap:.55rem} [data-testid="stExpander"]{border-color:var(--line);border-radius:15px;background:#fff}
    [data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:15px;padding:10px}
    @media(max-width:600px){html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--app)!important;overflow-x:hidden!important}
      [data-testid="stAppViewContainer"]>.main{width:100%;max-width:none;margin:0;border-radius:0;box-shadow:none}
      .block-container{max-width:none!important;padding:18px 16px calc(90px + env(safe-area-inset-bottom))!important}
      .st-key-bottom_nav{position:fixed!important;left:0!important;right:0!important;bottom:0!important;
        transform:none!important;width:100%!important;max-width:none!important;min-height:68px!important;
        padding:7px 9px env(safe-area-inset-bottom)!important}}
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
    label = f"**{display_text(title)}**" + (f"\n\n{display_text(body)}" if body else "")
    return st.button(label, key=f"row_{key}", type=kind, disabled=disabled,
                     use_container_width=True)


def empty_state(title, body="Пока ничего не добавлено"):
    card(title, body)
