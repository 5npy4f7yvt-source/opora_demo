"""Reusable, mobile-first presentation foundation for the Opora interface."""

from __future__ import annotations

import base64
import html
import math
import mimetypes
import re
from pathlib import Path
from typing import Literal

import streamlit as st


ASSET_ROOT = Path(__file__).resolve().parent / "assets" / "images"
ALLOWED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}

# This contract belongs to STEP 1. Do not reorder or restyle it as generic buttons.
NAV_ITEMS = (
    ("Главная", "home", ":material/home:"),
    ("Прогресс", "progress", ":material/monitoring:"),
    ("Помощь", "support", ":material/favorite:"),
    ("Забота", "care", ":material/spa:"),
    ("Я", "about", ":material/person:"),
)

Surface = Literal["standard", "soft", "accent", "info", "alert", "warning", "success"]


def display_text(value, empty="") -> str:
    """Return safe presentation text without leaking missing Python/data values."""
    if value is None:
        return str(empty)
    try:
        if not isinstance(value, (str, bytes)) and bool(math.isnan(value)):
            return str(empty)
    except (TypeError, ValueError):
        pass
    text = str(value)
    return str(empty) if text.strip().lower() in {"nan", "<na>", "nat", "null"} else text


def _safe(value, empty="") -> str:
    return html.escape(display_text(value, empty), quote=True)


def inject_design_system() -> None:
    """Install the global token layer while preserving the STEP 1 navigation contract."""
    st.markdown(DESIGN_SYSTEM_CSS, unsafe_allow_html=True)


DESIGN_SYSTEM_CSS = """<style>
:root {
  --opora-bg:#F6F5F1; --opora-surface:#FFFFFF; --opora-surface-soft:#F1F3EF;
  --opora-text:#202522; --opora-text-secondary:#737B76; --opora-text-tertiary:#979D99;
  --opora-accent:#326B58; --opora-accent-hover:#295B4B; --opora-accent-soft:#E7F0EB;
  --opora-border:#E6E3DC; --opora-danger:#C95E55; --opora-danger-soft:#F8E9E7;
  --opora-info:#527C8C; --opora-info-soft:#E8F0F3; --opora-warning:#A97942;
  --opora-warning-soft:#F5EDDF; --opora-success:#3E765F; --opora-success-soft:#E7F0EB;
  --opora-space-1:4px; --opora-space-2:8px; --opora-space-3:12px; --opora-space-4:16px;
  --opora-space-5:20px; --opora-space-6:24px; --opora-space-7:32px; --opora-space-8:40px;
  --opora-radius-sm:11px; --opora-radius-control:13px; --opora-radius-button:15px;
  --opora-radius-card:20px; --opora-radius-hero:24px; --opora-radius-shell:30px;
  --opora-shadow-card:0 6px 20px rgba(25,40,33,.05);
  --opora-shadow-shell:0 16px 48px rgba(25,40,33,.09);
  --opora-nav-bg:rgba(255,255,255,.98); --opora-active-soft:var(--opora-accent-soft);
}
*,*::before,*::after{box-sizing:border-box}
html,body,[class*="css"]{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text","Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--opora-text)}
html,body,.stApp,[data-testid="stAppViewContainer"]{background:#E9E7E2!important;overflow-x:hidden}
/* Streamlit 1.62 renders main as stMain; the former >.main child no longer exists. */
[data-testid="stMain"]{width:410px;max-width:calc(100vw - 32px);min-height:100dvh;margin:0 auto;background:var(--opora-bg);border-radius:var(--opora-radius-shell);box-shadow:var(--opora-shadow-shell);overflow:hidden}
[data-testid="stMainBlockContainer"]{width:100%!important;max-width:none!important;min-height:100dvh;padding:24px 16px calc(82px + env(safe-area-inset-bottom,0px))!important}
[data-testid="stMainBlockContainer"]>div{width:100%!important;max-width:none!important}
[data-testid="stSidebar"],[data-testid="collapsedControl"],[data-testid="stHeader"],[data-testid="stToolbar"],#MainMenu,footer,[data-testid="stDecoration"]{display:none!important}
h1{font-size:clamp(28px,8vw,32px)!important;line-height:1.12!important;font-weight:700!important;letter-spacing:-.035em!important;margin:0 0 4px!important}
h2{font-size:21px!important;line-height:1.22!important;font-weight:680!important;letter-spacing:-.02em!important;margin:28px 0 8px!important}
h3{font-size:17px!important;line-height:1.3!important;font-weight:650!important;letter-spacing:-.012em!important}
p,label,.stCaption{line-height:1.48}.stCaption{color:var(--opora-text-secondary)!important;font-size:13px!important}
.opora-card{background:var(--opora-surface);border:1px solid var(--opora-border);border-radius:var(--opora-radius-card);padding:16px 17px;margin:10px 0;color:var(--opora-text);box-shadow:var(--opora-shadow-card);overflow:hidden}
.opora-card--soft{background:var(--opora-surface-soft);box-shadow:none}.opora-card--accent,.opora-card--success{background:var(--opora-accent-soft);box-shadow:none}.opora-card--info{background:var(--opora-info-soft);box-shadow:none}.opora-card--alert{background:var(--opora-danger-soft);box-shadow:none}.opora-card--warning{background:var(--opora-warning-soft);box-shadow:none}
.opora-card--hero{min-height:180px;padding:20px;border-radius:var(--opora-radius-hero);background:linear-gradient(135deg,#bad4c7 0%,#dce9df 52%,#d7d2bf 100%);display:flex;flex-direction:column;justify-content:flex-end;box-shadow:0 10px 28px rgba(25,40,33,.07)}
.opora-hero-image{position:relative;background-size:cover;background-repeat:no-repeat;isolation:isolate;color:#fff}.opora-hero-image::before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,rgba(25,38,32,.68) 0%,rgba(25,38,32,.4) 48%,rgba(25,38,32,.08) 100%)}.opora-hero-image--fallback{color:var(--opora-text);background:radial-gradient(circle at 86% 18%,rgba(255,255,255,.82) 0 8%,transparent 31%),radial-gradient(circle at 92% 78%,rgba(50,107,88,.14) 0 18%,transparent 19%),linear-gradient(135deg,#b9d5c7 0%,#dce9df 55%,#d7d1bd 100%)}.opora-hero-image--fallback::before{display:block;inset:auto -28px -42px auto;width:132px;height:132px;border:1px solid rgba(50,107,88,.18);border-radius:50%;background:rgba(255,255,255,.16)}
.opora-hero-value{font-size:clamp(54px,16vw,64px);line-height:.86;font-weight:760;letter-spacing:-.06em;margin:0 0 9px}.opora-hero-title{font-size:15px;font-weight:670;line-height:1.25;margin:0 0 12px}.opora-hero-copy{font-size:13px;line-height:1.35;margin:0;max-width:230px;color:inherit;opacity:.84}
.opora-kicker,.opora-metric__label{color:var(--opora-text-secondary);font-size:12px;font-weight:580;line-height:1.3;margin:0 0 5px}.opora-value{font-size:clamp(52px,15vw,64px);line-height:.98;font-weight:760;letter-spacing:-.055em;margin:2px 0 7px}.opora-title{font-size:16px;font-weight:650;line-height:1.3;margin:0 0 4px}.opora-copy{color:var(--opora-text-secondary);font-size:14px;line-height:1.45;margin:0}
.opora-metric-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.opora-metric{min-width:0;min-height:90px;margin:0;padding:13px 14px;display:flex;flex-direction:column;justify-content:space-between}.opora-metric__top{display:flex;align-items:center;justify-content:space-between;gap:8px}.opora-metric__icon{color:var(--opora-accent);font-family:'Material Symbols Rounded';font-size:18px}.opora-metric__value{font-size:24px;font-weight:720;line-height:1.1;overflow-wrap:anywhere}
.opora-home-header{margin:0 0 13px}.opora-home-brand{font-size:22px;font-weight:730;letter-spacing:-.025em;line-height:1.15;margin:0}.opora-home-greeting{font-size:14px;color:var(--opora-text-secondary);margin:3px 0 0}.st-key-home_content .opora-section-header{margin:21px 0 9px}.st-key-home_content .opora-section-header__title{font-size:18px}.opora-reason{padding:16px 17px}.opora-reason .opora-copy{font-size:15px;color:var(--opora-text);font-weight:560}.opora-reminder{display:grid;grid-template-columns:48px minmax(0,1fr);gap:10px;align-items:center;padding:9px 2px;border-bottom:1px solid var(--opora-border)}.opora-reminder:last-child{border-bottom:0}.opora-reminder__time{font-size:13px;font-weight:680;color:var(--opora-accent)}.opora-reminder__title{font-size:14px;font-weight:570;overflow-wrap:anywhere}.st-key-home_actions div.stButton>button{text-align:left;justify-content:flex-start;min-height:64px;padding:11px 14px}.st-key-home_actions [data-testid="stIconMaterial"]{font-size:19px}.st-key-home_sos div.stButton>button{background:var(--opora-danger-soft);border-color:transparent}.st-key-home_person div.stButton>button{background:var(--opora-info-soft);border-color:transparent}.st-key-home_plan div.stButton>button{background:var(--opora-surface-soft);border-color:transparent}
.opora-chip{display:inline-flex;align-items:center;max-width:100%;padding:3px 8px;border-radius:999px;background:var(--opora-surface-soft);color:var(--opora-text-secondary);font-size:11px;font-weight:620;line-height:1.35}.opora-chip--accent,.opora-chip--soon{background:var(--opora-accent-soft);color:var(--opora-accent)}.opora-chip--info{background:var(--opora-info-soft);color:var(--opora-info)}.opora-chip--demo{background:var(--opora-warning-soft);color:var(--opora-warning)}
.opora-section-header{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin:28px 0 10px}.opora-section-header__title{font-size:20px;font-weight:680;line-height:1.25;margin:0}.opora-section-header__subtitle{color:var(--opora-text-secondary);font-size:13px;margin:3px 0 0}.opora-section-header__action{color:var(--opora-accent);font-size:13px;font-weight:620;white-space:nowrap}
.opora-empty{text-align:center;padding:24px 18px}.opora-empty .opora-copy{max-width:290px;margin:4px auto 0}.opora-back-label{display:inline-flex;align-items:center;gap:3px}
div.stButton>button,.stFormSubmitButton>button{min-height:48px;border:1px solid var(--opora-border);border-radius:var(--opora-radius-button);background:var(--opora-surface);color:var(--opora-text);font-weight:620;line-height:1.25;padding:10px 14px;white-space:pre-line;transition:background-color .15s,border-color .15s,transform .08s,box-shadow .15s}
div.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primary"]{background:var(--opora-accent);border-color:var(--opora-accent);color:#fff}
div.stButton>button:hover,.stFormSubmitButton>button:hover{background:var(--opora-accent-soft);border-color:var(--opora-accent);color:var(--opora-accent)}
div.stButton>button[kind="primary"]:hover,.stFormSubmitButton>button[kind="primary"]:hover{background:var(--opora-accent-hover);border-color:var(--opora-accent-hover);color:#fff}
div.stButton>button:active,.stFormSubmitButton>button:active{transform:scale(.985)}
div.stButton>button:focus{box-shadow:none}div.stButton>button:focus-visible,.stFormSubmitButton>button:focus-visible{outline:3px solid rgba(50,107,88,.28);outline-offset:2px}
div.stButton>button:disabled,.stFormSubmitButton>button:disabled{opacity:.5;cursor:not-allowed;transform:none;color:var(--opora-text-secondary)}
[data-testid="stTextInput"],[data-testid="stTextArea"],[data-testid="stSelectbox"],[data-testid="stSlider"],[data-testid="stCheckbox"],[data-testid="stForm"],div.stButton,.stFormSubmitButton{width:100%!important;max-width:none!important}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"] [data-baseweb="select"]>div{width:100%;min-height:44px;background:var(--opora-surface);border-color:var(--opora-border);border-radius:var(--opora-radius-control);color:var(--opora-text)}
[data-testid="stTextInput"] input:focus,[data-testid="stTextArea"] textarea:focus{border-color:var(--opora-accent);box-shadow:0 0 0 3px rgba(50,107,88,.16)}
[data-testid="stCheckbox"],[data-testid="stRadio"] label{min-height:44px}.stTabs [data-baseweb="tab-list"]{gap:4px;background:var(--opora-surface-soft);padding:4px;border-radius:var(--opora-radius-control)}.stTabs [data-baseweb="tab"]{min-height:40px;border-radius:10px}
[data-testid="stMainBlockContainer"]>[data-testid="stVerticalBlock"]{gap:.65rem}[data-testid="stExpander"]{border:1px solid var(--opora-border);border-radius:var(--opora-radius-control);background:var(--opora-surface)}[data-testid="stMetric"]{background:var(--opora-surface);border:1px solid var(--opora-border);border-radius:var(--opora-radius-card);padding:14px}
/* st.bottom owns pinning. CSS only skins its native, non-wrapping row. */
[data-testid="stBottom"]{background:transparent!important}
[data-testid="stBottom"]>div{width:410px!important;max-width:calc(100vw - 32px)!important;margin:0 auto!important;background:var(--opora-nav-bg);border-top:1px solid var(--opora-border);padding:5px 8px max(5px,env(safe-area-inset-bottom,0px));-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
.st-key-bottom_nav{width:100%!important}.st-key-bottom_nav [data-testid="stButton"]{flex:1 1 0!important;min-width:0!important;box-sizing:border-box!important}
.st-key-bottom_nav div.stButton>button{display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:2px!important;width:100%!important;min-width:0!important;min-height:51px!important;border:0!important;border-radius:12px!important;background:transparent!important;padding:3px 1px!important;font-size:11px!important;line-height:1.1!important;font-weight:600!important;text-align:center!important;color:var(--opora-text-secondary)!important;white-space:nowrap!important;box-shadow:none!important;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.st-key-bottom_nav div.stButton>button [data-testid="stIconMaterial"]{font-size:20px!important;width:20px!important;height:20px!important;line-height:20px!important;margin:0!important}.st-key-bottom_nav div.stButton>button[kind="primary"],.st-key-bottom_nav div.stButton>button:hover,.st-key-bottom_nav div.stButton>button:active{color:var(--opora-accent)!important;background:var(--opora-active-soft)!important;border:0!important}.st-key-bottom_nav div.stButton>button:active{transform:scale(.97)}.st-key-bottom_nav div.stButton>button:focus{color:var(--opora-text-secondary)!important}.st-key-bottom_nav div.stButton>button[kind="primary"]:focus,.st-key-bottom_nav div.stButton>button[kind="primary"]:active{color:var(--opora-accent)!important}.st-key-bottom_nav div.stButton>button:focus-visible{outline:2px solid var(--opora-accent)!important;outline-offset:-2px!important;color:var(--opora-accent)!important}
@media(max-width:600px){html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--opora-bg)!important}[data-testid="stMain"]{width:100%;max-width:none;margin:0;border-radius:0;box-shadow:none;overflow:visible}[data-testid="stMainBlockContainer"]{max-width:none!important;padding:18px 16px calc(82px + env(safe-area-inset-bottom,0px))!important}[data-testid="stBottom"]>div{width:100%!important;max-width:none!important}}
@media(max-width:340px){[data-testid="stMainBlockContainer"]{padding-left:13px!important;padding-right:13px!important}.st-key-bottom_nav div.stButton>button{font-size:10px}.opora-value{font-size:52px}.opora-card{padding:14px}.opora-metric__value{font-size:24px}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
</style>"""


def card(title, body="", value=None, kicker=None, hero=False, badge=None,
         *, surface: Surface = "standard", render=True) -> str:
    """Build (and normally render) a semantic card; return its safe markup."""
    allowed = {"standard", "soft", "accent", "info", "alert", "warning", "success"}
    surface = surface if surface in allowed else "standard"
    classes = ["opora-card", f"opora-card--{surface}"]
    if hero:
        classes.append("opora-card--hero")
    parts = [f'<div class="{" ".join(classes)}">']
    if kicker:
        parts.append(f'<p class="opora-kicker">{_safe(kicker)}</p>')
    if badge:
        parts.append(chip(badge, "soon", render=False))
    if value is not None:
        parts.append(f'<p class="opora-value">{_safe(value)}</p>')
    if title:
        parts.append(f'<p class="opora-title">{_safe(title)}</p>')
    if body:
        parts.append(f'<p class="opora-copy">{_safe(body)}</p>')
    parts.append("</div>")
    markup = "".join(parts)
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def chip(label, variant="neutral", *, render=True) -> str:
    variant = variant if variant in {"neutral", "accent", "info", "soon", "demo"} else "neutral"
    markup = f'<span class="opora-chip opora-chip--{variant}">{_safe(label)}</span>'
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def metric_card(label, value, icon=None, *, surface: Surface = "standard", render=True) -> str:
    icon_markup = f'<span class="opora-metric__icon" aria-hidden="true">{_safe(icon)}</span>' if icon else ""
    markup = (f'<div class="opora-card opora-card--{surface} opora-metric">'
              f'<div class="opora-metric__top"><span class="opora-metric__label">{_safe(label)}</span>{icon_markup}</div>'
              f'<div class="opora-metric__value">{_safe(value, "—")}</div></div>')
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def metric_grid(*metrics: str, render=True) -> str:
    markup = f'<div class="opora-metric-grid">{"".join(metrics)}</div>'
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def section_header(title, subtitle="", action="", *, render=True) -> str:
    sub = f'<p class="opora-section-header__subtitle">{_safe(subtitle)}</p>' if subtitle else ""
    trailing = f'<span class="opora-section-header__action">{_safe(action)}</span>' if action else ""
    markup = (f'<div class="opora-section-header"><div><p class="opora-section-header__title">{_safe(title)}</p>'
              f'{sub}</div>{trailing}</div>')
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def action_row(title, body, key, *, kind="secondary", disabled=False, icon=None):
    """Render one accessible native action, rather than a card plus separate CTA."""
    label = f"{display_text(title)}  ›" + (f"\n{display_text(body)}" if body else "")
    kwargs = {"icon": icon} if icon else {}
    return st.button(label, key=key, type=kind, disabled=disabled,
                     use_container_width=True, **kwargs)


def back_button(label="Назад", *, key="back", icon=":material/chevron_left:"):
    """Compact native back control for detail pages; caller owns navigation."""
    return st.button(display_text(label, "Назад"), key=key, icon=icon)


def empty_state(title="Пока ничего нет", body="Здесь появятся данные после нескольких отметок", *, render=True) -> str:
    markup = (f'<div class="opora-card opora-card--soft opora-empty"><p class="opora-title">{_safe(title, "Пока ничего нет")}</p>'
              f'<p class="opora-copy">{_safe(body, "Добавь первую запись")}</p></div>')
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def image_data_uri(path) -> str | None:
    """Return a local image data URI, or ``None`` for absent/unsafe assets."""
    if not path:
        return None
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = ASSET_ROOT / candidate
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(ASSET_ROOT.resolve())
    except (OSError, RuntimeError, ValueError):
        return None
    if not resolved.is_file() or resolved.suffix.lower() not in ALLOWED_IMAGE_SUFFIXES:
        return None
    mime = mimetypes.types_map.get(resolved.suffix.lower())
    if mime not in {"image/jpeg", "image/png", "image/webp"}:
        return None
    try:
        payload = base64.b64encode(resolved.read_bytes()).decode("ascii")
    except OSError:
        return None
    return f"data:{mime};base64,{payload}"


def hero_image(title, body="", image=None, *, position="center", kicker="", value=None, render=True) -> str:
    """Build a responsive image hero with gradient and a graceful local fallback."""
    uri = image_data_uri(image)
    safe_position = position if re.fullmatch(r"(?:left|center|right|top|bottom|\d{1,3}%)(?:\s+(?:left|center|right|top|bottom|\d{1,3}%))?", position or "") else "center"
    fallback = " opora-hero-image--fallback" if not uri else ""
    style = f' style="background-image:url(\'{uri}\');background-position:{safe_position}"' if uri else ""
    kick = f'<p class="opora-kicker">{_safe(kicker)}</p>' if kicker else ""
    number = f'<p class="opora-hero-value">{_safe(value)}</p>' if value is not None else ""
    markup = (f'<div class="opora-card opora-card--hero opora-hero-image{fallback}"{style}>'
              f'{kick}{number}<p class="opora-hero-title">{_safe(title)}</p>'
              f'<p class="opora-hero-copy">{_safe(body)}</p></div>')
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup


def format_home_metric(value, *, sleep=False) -> str:
    """Format a check-in value without exposing technical missing values."""
    cleaned = display_text(value)
    if not cleaned:
        return "Не отмечен" if sleep else "Не отмечено"
    try:
        number = float(cleaned)
    except (TypeError, ValueError):
        return "Не отмечен" if sleep else "Не отмечено"
    if not math.isfinite(number):
        return "Не отмечен" if sleep else "Не отмечено"
    return f"{number:g} / 10"


def reminder_rows(items, *, render=True) -> str:
    """Build compact, safely escaped home reminder rows from time/title pairs."""
    rows = []
    for reminder_time, title in items:
        rows.append('<div class="opora-reminder">'
                    f'<span class="opora-reminder__time">{_safe(reminder_time, "—")}</span>'
                    f'<span class="opora-reminder__title">{_safe(title, "Напоминание")}</span></div>')
    markup = f'<div class="opora-card opora-card--soft">{"".join(rows)}</div>'
    if render:
        st.markdown(markup, unsafe_allow_html=True)
    return markup
