import math
import pytest
from icons import ICON_NAMES, icon
from ui_components import (MAIN_ROUTES, NAV_ITEMS, VISIBLE_ROUTES, bottom_nav, card,
    DESIGN_SYSTEM_CSS, display_text, empty_state, hero_image, image_data_uri, metric_card, nav_row,
    resolve_route, screen_header)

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

def test_five_tab_navigation_presentation_contract():
    markup=bottom_nav('home',render=False)
    assert markup.count('class="opora-tab')==5
    assert '<nav ' in markup and 'aria-current="page"' in markup
    for label,route,_ in NAV_ITEMS:
        assert label in markup
    assert 'href=' not in markup and 'material' not in markup.lower()

def test_svg_registry_output():
    required={'home','chart','heart','leaf','user','chevron-right','chevron-left','calendar','moon','smile','bolt','shield','phone','map-pin','utensils','bell','settings','download','upload','message','sparkles','check','plus'}
    assert required <= ICON_NAMES
    svg=icon('home',label='<Дом>')
    assert 'viewBox="0 0 24 24"' in svg and 'stroke-width="1.8"' in svg
    assert '&lt;Дом&gt;' in svg
    with pytest.raises(ValueError): icon('missing')

def test_navigation_and_headers_escape_html():
    row=nav_row('<Title>','"body"','care',render=False)
    assert '&lt;Title&gt;' in row and '&quot;body&quot;' in row
    assert row.startswith('<span ') and 'href=' not in row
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

def test_single_scroll_owner_and_bottom_clearance_contract():
    main_rule=DESIGN_SYSTEM_CSS.split('[data-testid="stMain"]',1)[1].split('}',1)[0]
    assert 'overflow-y:auto' in main_rule
    assert 'overflow-x:hidden' in main_rule
    assert '-webkit-overflow-scrolling:touch' in main_rule
    assert 'overflow:visible' not in DESIGN_SYSTEM_CSS
    assert 'calc(78px + var(--safe))' in DESIGN_SYSTEM_CSS
