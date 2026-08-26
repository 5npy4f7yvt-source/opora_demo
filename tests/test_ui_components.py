import math
import ast
import inspect
import pytest
import streamlit as st
from icons import ICON_NAMES, icon
from ui_components import (MAIN_ROUTES, NAV_ITEMS, VISIBLE_ROUTES, bottom_nav, card,
    _navigate, display_text, empty_state, hero_image, image_data_uri, metric_card, nav_row,
    resolve_route, screen_header, DESIGN_SYSTEM_CSS, MATERIAL_ICONS)

def test_missing_values_are_human_friendly():
    assert display_text(None)=='' and display_text(math.nan)==''
    assert 'None' not in card('Title',None,value=math.nan,render=False)
    assert 'Пока ничего нет' in empty_state(None,None,render=False)

def test_route_whitelist_and_query_sync_resolution():
    assert resolve_route('care','home')=='care'
    assert resolve_route('javascript:alert(1)','progress')=='progress'
    assert resolve_route(['support'],'home')=='support'
    assert resolve_route(None,'bad')=='home'
    assert MAIN_ROUTES=={'home','progress','support','care','about'}

def test_five_tab_native_navigation_contract():
    labels=bottom_nav('home',render=False)
    assert labels==tuple(label for label,_,_ in NAV_ITEMS)
    assert len(labels)==5

    assert [item[2] for item in NAV_ITEMS] == [
        ":material/home:", ":material/monitoring:", ":material/favorite:",
        ":material/spa:", ":material/person:",
    ]

def test_navigation_callback_and_bottom_container_regression():
    navigate_calls = [node.func.attr for node in ast.walk(ast.parse(inspect.getsource(_navigate)))
                      if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
    assert "rerun" not in navigate_calls

    source = inspect.getsource(bottom_nav)
    assert "with st.bottom:" in source
    tree = ast.parse(source)
    container = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute) and node.func.attr == "container")
    keywords = {kw.arg: kw.value for kw in container.keywords}
    assert ast.literal_eval(keywords["key"]) == "bottom_nav"
    columns = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                   and isinstance(node.func, ast.Attribute) and node.func.attr == "columns")
    assert ast.literal_eval(columns.args[0]) == 5
    column_keywords = {kw.arg: kw.value for kw in columns.keywords}
    assert ast.literal_eval(column_keywords["gap"]) is None
    assert ast.literal_eval(column_keywords["vertical_alignment"]) == "center"
    assert ast.literal_eval(column_keywords["wrap"]) is False
    button = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute) and node.func.attr == "button")
    button_keywords = {kw.arg: kw.value for kw in button.keywords}
    assert "icon" not in button_keywords
    assert ast.literal_eval(button_keywords["width"]) == "stretch"

    horizontal_rule = DESIGN_SYSTEM_CSS.split(
        '.st-key-bottom_nav [data-testid="stHorizontalBlock"]', 1)[1].split('}', 1)[0]
    assert 'overflow:hidden' not in horizontal_rule.replace(' ', '')
    assert 'width:100%!important' in horizontal_rule
    assert 'max-width:100%!important' in horizontal_rule
    assert 'gap:0!important' in horizontal_rule

    button_rule = DESIGN_SYSTEM_CSS.split('.st-key-bottom_nav button{', 1)[1].split('}', 1)[0]
    assert 'display:flex!important' in button_rule
    assert 'flex-direction:column!important' in button_rule
    assert 'grid-template-rows' not in button_rule
    assert 'display:contents' not in DESIGN_SYSTEM_CSS
    label_rule = DESIGN_SYSTEM_CSS.split(
        '.st-key-bottom_nav button [data-testid="stMarkdownContainer"]', 1)[1].split('}', 1)[0]
    assert 'display:block!important' in label_rule
    for route in ('home', 'progress', 'support', 'care', 'about'):
        selector = f'.st-key-bottom_nav_{route} button:before'
        assert selector in DESIGN_SYSTEM_CSS
        icon_rule = DESIGN_SYSTEM_CSS.split(selector + '{', 1)[1].split('}', 1)[0]
        assert 'mask-image:url("data:image/svg+xml,' in icon_rule


def test_installed_columns_supports_fixed_five_slot_navigation():
    signature = inspect.signature(st.columns)
    assert st.__version__ == "1.62.0"
    assert "wrap" in signature.parameters
    assert signature.parameters["wrap"].default is True


def test_nav_rows_use_stable_outer_flex_and_inner_grid_with_plain_text():
    rule = DESIGN_SYSTEM_CSS.split('[class*="st-key-navrow_"] button{', 1)[1].split('}', 1)[0]
    assert 'display:flex!important' in rule
    assert 'display:grid' not in rule
    inner_rule = DESIGN_SYSTEM_CSS.split(
        '[class*="st-key-navrow_"] button>div{', 1)[1].split('}', 1)[0]
    assert 'display:grid!important' in inner_rule
    assert 'grid-template-columns:32px minmax(0,1fr)' in inner_rule
    icon_rule = DESIGN_SYSTEM_CSS.split(
        '[class*="st-key-navrow_"] button [data-testid="stIconMaterial"]', 1)[1].split('}', 1)[0]
    assert 'width:32px!important' in icon_rule and 'height:32px!important' in icon_rule
    text_rule = DESIGN_SYSTEM_CSS.split(
        '[class*="st-key-navrow_"] button [data-testid="stMarkdownContainer"]', 1)[1].split('}', 1)[0]
    assert 'width:100%' in text_rule and 'min-width:0!important' in text_rule
    assert '::first-line' not in DESIGN_SYSTEM_CSS
    source = inspect.getsource(nav_row)
    assert "**" not in source
    assert "label=title_text+(f'\\n{display_text(subtitle)}' if subtitle else '')" in source

def test_shared_material_icons_are_supported_by_streamlit():
    from streamlit.material_icon_names import ALL_MATERIAL_ICONS

    selected = {value.removeprefix(":material/").removesuffix(":")
                for value in MATERIAL_ICONS.values()}
    assert selected <= ALL_MATERIAL_ICONS


def test_svg_registry_output():
    required={'home','chart','heart','leaf','user','chevron-right','chevron-left','calendar','moon','smile','bolt','shield','phone','map-pin','utensils','bell','settings','download','upload','message','sparkles','check','plus'}
    assert required <= ICON_NAMES
    svg=icon('home',label='<Дом>')
    assert 'viewBox="0 0 24 24"' in svg and 'stroke-width="1.8"' in svg
    assert '&lt;Дом&gt;' in svg
    with pytest.raises(ValueError): icon('missing')

def test_navigation_and_headers_escape_html():
    row=nav_row('<Title>','"body"','care',render=False)
    assert row==('<Title>','"body"','care')
    assert '&lt;Title&gt;' in screen_header('<Title>',render=False)

def test_no_duplicate_visible_routes():
    routes=[x[1] for x in NAV_ITEMS]
    assert len(routes)==len(set(routes))
    assert len(VISIBLE_ROUTES)==len(set(VISIBLE_ROUTES))

def test_assets_and_hero_fallback():
    assert image_data_uri('missing.webp') is None
    assert image_data_uri('../../app.py') is None
    assert 'opora-hero--fallback' in hero_image('Опора',image='missing.webp',render=False)

def test_metric_html_escapes_and_never_raw_none():
    markup=metric_card('<Сон>',None,icon='moon',render=False)
    assert '&lt;Сон&gt;' in markup and 'None' not in markup and '<svg' in markup
