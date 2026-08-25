"""Small, reusable presentation helpers for the Streamlit interface."""

import html
import streamlit as st


def inject_design_system():
    st.markdown("""
    <style>
    :root { --ink:#17352d; --muted:#60736d; --surface:#f7faf8; --line:#dce8e2; --accent:#2f7962; }
    .block-container { max-width: 720px; padding-top: 1.5rem; padding-bottom: 6rem; }
    h1,h2,h3 { color:var(--ink); letter-spacing:-.02em; }
    p, label, .stCaption { line-height:1.55; }
    .opora-card { background:var(--surface); border:1px solid var(--line); border-radius:20px;
      padding:1.15rem 1.25rem; margin:.65rem 0 1rem; color:var(--ink); }
    .opora-card--hero { padding:1.5rem; background:linear-gradient(145deg,#edf7f2,#f9fbfa); }
    .opora-kicker { color:var(--muted); font-size:.92rem; margin:0 0 .35rem; }
    .opora-value { font-size:clamp(2.25rem,9vw,3.6rem); line-height:1.05; font-weight:760; margin:0; }
    .opora-title { font-size:1.08rem; font-weight:700; margin:0 0 .35rem; }
    .opora-copy { color:var(--muted); margin:0; }
    .soon { display:inline-block; background:#e5f0eb; color:#245f4d; padding:.2rem .55rem;
      border-radius:999px; font-weight:700; font-size:.78rem; letter-spacing:.02em; }
    div.stButton > button { min-height:46px; border-radius:14px; font-weight:650; }
    div[role="radiogroup"] { gap:.2rem; }
    div[role="radiogroup"] label { border-radius:12px; padding:.35rem .5rem; }
    @media(max-width:600px){.block-container{padding-left:1rem;padding-right:1rem} h1{font-size:2rem}}
    </style>
    """, unsafe_allow_html=True)


def card(title, body="", value=None, kicker=None, hero=False, badge=None):
    parts = [f'<div class="opora-card{" opora-card--hero" if hero else ""}">']
    if kicker:
        parts.append(f'<p class="opora-kicker">{html.escape(str(kicker))}</p>')
    if badge:
        parts.append(f'<span class="soon">{html.escape(str(badge))}</span>')
    if value is not None:
        parts.append(f'<p class="opora-value">{html.escape(str(value))}</p>')
    parts.append(f'<p class="opora-title">{html.escape(str(title))}</p>')
    if body:
        parts.append(f'<p class="opora-copy">{html.escape(str(body))}</p>')
    parts.append('</div>')
    st.markdown("".join(parts), unsafe_allow_html=True)


def empty_state(title, body):
    card(title, body)
