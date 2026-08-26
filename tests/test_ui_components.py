import math
import ast
from pathlib import Path
import inspect
import pytest
from icons import ICON_NAMES, icon
from ui_components import (MAIN_ROUTES, NAV_ITEMS, VISIBLE_ROUTES, bottom_nav, card,
    _navigate, display_text, empty_state, format_home_metric, hero_image, image_data_uri,
    home_primary_action, home_reason_card, home_section_header, home_support_action,
    hub_action_card, hub_card_group, hub_screen, hub_section,
    metric_card, metric_grid, nav_row,
    progress_30_day_grid, progress_achievements, progress_navigation_card,
    progress_pattern, progress_summary, progress_weekly_metrics,
    progress_metric_cards, progress_compact_rows, progress_full_achievements,
    progress_pattern_item, progress_section_header,
    resolve_route, screen_header, section_header, DESIGN_SYSTEM_CSS, MATERIAL_ICONS)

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
    assert ast.literal_eval(keywords["wrap"]) is False
    button = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute) and node.func.attr == "button")
    assert "icon" in {kw.arg for kw in button.keywords}

    horizontal_rule, child_rules = DESIGN_SYSTEM_CSS.split(
        '.st-key-bottom_nav [data-testid="stHorizontalBlock"]', 1)[1].split('}', 1)
    assert 'overflow:hidden' not in horizontal_rule.replace(' ', '')
    assert 'width:100%!important' in horizontal_rule
    assert 'max-width:100%!important' in horizontal_rule
    assert 'display:flex!important' in horizontal_rule
    assert 'flex-wrap:nowrap!important' in horizontal_rule
    assert 'gap:0!important' in horizontal_rule

    element_rule = child_rules.split(
        '>[data-testid="stElementContainer"]', 1)[1].split('}', 1)[0]
    assert 'flex:1 1 0!important' in element_rule
    assert 'width:20%!important' in element_rule
    assert 'max-width:20%!important' in element_rule
    assert 'min-width:0!important' in element_rule
    assert '.st-key-bottom_nav [data-testid="stColumn"]' not in DESIGN_SYSTEM_CSS

    assert 'flex-direction:column!important' in DESIGN_SYSTEM_CSS
    label_rule = DESIGN_SYSTEM_CSS.split(
        '.st-key-bottom_nav button p', 1)[1].split('}', 1)[0]
    assert 'display:block!important' in label_rule
    assert 'visibility:visible!important' in label_rule
    assert 'opacity:1!important' in label_rule
    assert 'height:auto!important' in label_rule
    assert 'overflow:visible!important' in label_rule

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
    image_data_uri.clear()
    first = image_data_uri('home_progress.webp')
    second = image_data_uri('home_progress.webp')
    assert first == second
    assert image_data_uri._info.func.__name__ == "image_data_uri"
    assert first.startswith('data:image/webp;base64,')
    assert image_data_uri('missing.webp') is None
    assert image_data_uri('../../app.py') is None
    assert 'opora-hero--fallback' in hero_image('Опора',image='missing.webp',render=False)

def test_metric_html_escapes_and_never_raw_none():
    markup=metric_card('<Сон>',None,icon='moon',render=False)
    assert '&lt;Сон&gt;' in markup and 'None' not in markup and '<svg' in markup


def test_home_has_exactly_four_metrics_including_sleep():
    metrics = [metric_card(label, 'Не отмечено', icon_name, render=False) for label, icon_name in
               [('Настроение', 'mood'), ('Стресс', 'bolt'), ('Тяга', 'favorite'), ('Сон', 'bedtime')]]
    markup = metric_grid(*metrics, render=False)
    assert markup.count('opora-metric">') == 4
    assert all(label in markup for label in ('Настроение', 'Стресс', 'Тяга', 'Сон'))
    assert 'None' not in markup and 'NaN' not in markup


def test_home_sleep_format_and_scoped_actions():
    assert format_home_metric(7.5, sleep=True) == '7 ч 30 мин'
    assert format_home_metric(None, sleep=True) == 'Не отмечено'
    assert home_primary_action('Отметить состояние', 'checkin', render=False)[1] == 'checkin'
    sos = home_support_action('Мне сейчас тяжело', 'Быстрые шаги', 'sos',
                              icon_name='shield', tone='coral', render=False)
    assert sos[2:] == ('sos', 'coral')


def test_home_visual_components_remain_scoped():
    metrics = metric_grid(metric_card('Сон', '8 ч', 'bedtime', render=False),
                          home=True, render=False)
    assert 'opora-metric-grid--home' in metrics
    assert 'opora-home-section-header' in home_section_header('Сегодня', render=False)
    reason = home_reason_card('<Моя причина>', render=False)
    assert 'opora-home-reason' in reason and '&lt;Моя причина&gt;' in reason
    home_hero = hero_image('дня в текущей серии', '30 дней', image='home_progress.webp',
                           position='center', value=12, home=True, render=False)
    assert 'background-position:center' in home_hero
    assert 'rgba(20,32,27,.70) 0%' in home_hero
    assert 'rgba(20,32,27,.45) 42%' in home_hero
    assert 'rgba(20,32,27,.12) 72%' in home_hero
    assert 'rgba(20,32,27,.02) 100%' in home_hero


def test_mobile_canvas_horizontal_containment_regression():
    mobile = DESIGN_SYSTEM_CSS.split('@media(max-width:600px){', 1)[1].split(
        '@media(max-width:340px)', 1)[0]
    main = mobile.split('[data-testid="stMain"]{', 1)[1].split('}', 1)[0]
    assert 'width:100%!important' in main
    assert 'max-width:100%!important' in main
    assert 'margin-left:0!important' in main
    assert 'margin-right:0!important' in main

    root = DESIGN_SYSTEM_CSS.split(
        'html,body,.stApp,[data-testid="stAppViewContainer"]{', 1)[1].split('}', 1)[0]
    assert 'max-width:100%' in root
    assert 'overflow-x:clip' in root
    assert 'overflow-y:' not in DESIGN_SYSTEM_CSS

    # The sole viewport-relative width is the desktop app frame, never Home content.
    assert DESIGN_SYSTEM_CSS.count('100vw') == 1
    assert 'max-width:calc(100vw - 32px)' in DESIGN_SYSTEM_CSS


def test_home_horizontal_children_can_shrink_regression():
    assert ('.opora-home-section-header{display:flex;align-items:center;'
            'justify-content:space-between;width:100%;max-width:100%;min-width:0') in DESIGN_SYSTEM_CSS
    today = DESIGN_SYSTEM_CSS.split(
        '.st-key-home_today_header [data-testid="stHorizontalBlock"]{', 1)[1].split('}', 1)[0]
    assert 'width:100%!important' in today
    assert 'max-width:100%!important' in today
    assert 'min-width:0!important' in today

    support = DESIGN_SYSTEM_CSS.split('[class*="st-key-home_support_"]{', 1)[1].split('}', 1)[0]
    assert 'width:100%' in support
    assert 'max-width:100%' in support
    assert 'min-width:0' in support

    metric_grid = DESIGN_SYSTEM_CSS.split('.opora-metric-grid--home{', 1)[1].split('}', 1)[0]
    assert 'width:100%' in metric_grid
    assert 'max-width:100%' in metric_grid
    assert 'grid-template-columns:repeat(2,minmax(0,1fr))' in metric_grid
    assert '.opora-metric-grid--home .opora-metric{min-width:0' in DESIGN_SYSTEM_CSS

    # Bottom navigation keeps the native st.bottom/container/button implementation.
    source = inspect.getsource(bottom_nav)
    assert 'with st.bottom:' in source
    assert 'key="bottom_nav",horizontal=True,wrap=False' in source
    assert 'st.button(label,key=f"bottom_nav_{route}"' in source


def test_final_home_geometry_and_today_columns_contract():
    home_css = DESIGN_SYSTEM_CSS.split(
        '/* Home visual rhythm is deliberately isolated', 1)[1].split(
        '[data-testid="stButton"] button[kind="primary"]', 1)[0]
    assert '.opora-hero--home{width:100%;max-width:100%;height:180px' in home_css
    assert ('grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;'
            'margin-bottom:14px') in home_css
    assert ('height:82px;min-height:82px;margin:0;padding:11px 13px') in home_css
    assert '[class*="st-key-home_primary_"]{margin:0!important}' in home_css
    assert '.opora-home-reason{width:100%;margin:20px 0 14px;padding:13px 15px' in home_css
    assert 'height:76px!important;min-height:76px!important' in home_css
    assert '.st-key-home_today_header{width:100%;max-width:100%;min-width:0;margin:22px 0 10px!important}' in home_css
    assert ('grid-template-columns:58px minmax(0,1fr)') in home_css

    source = inspect.getsource(home_section_header)
    assert "st.columns([4,1],gap='small',vertical_alignment='center',wrap=False)" in source
    assert source.count('st.button(') == 1


def test_progress_calendar_keeps_missing_data_neutral():
    markup=progress_30_day_grid(['recorded', 'missing', 'unexpected'],render=False)
    assert markup.count('<span class="opora-progress-day ') == 30
    assert markup.count('opora-progress-day--recorded') == 1
    assert markup.count('opora-progress-day--missing') == 29
    assert 'Перерыв' not in markup
    assert 'Пока мало данных' not in markup


def test_progress_sparse_week_and_previews_use_only_supplied_data():
    week=progress_weekly_metrics({'mood':7,'stress':None},render=False)
    assert 'Настроение' in week and '7/10' in week and 'Стресс' in week
    assert 'Нет данных' in week and 'Нет данн...' not in week
    empty=progress_weekly_metrics({},render=False)
    assert empty.count('Нет данных') == 4 and 'None' not in empty
    achievements=progress_achievements([(str(i),f'Этап {i}',True) for i in range(5)],render=False)
    assert achievements.count('opora-progress-achievement ') == 3
    pattern=progress_pattern({'text':'Существующее наблюдение','record_count':4},render=False)
    assert 'Существующее наблюдение' in pattern and '4' in pattern


def test_progress_family_cards_keep_complete_missing_values_and_real_states():
    metrics=progress_metric_cards((("Сон",None),("Тяга","Нет данных")),render=False)
    rows=progress_compact_rows((("SOS",None),),render=False)
    assert metrics.count("Нет данных")==2 and "Нет данн..." not in metrics
    assert "Нет данных" in rows and "text-overflow" not in metrics+rows
    achievements=progress_full_achievements((("7 дней","Неделя",False),),render=False)
    assert "Впереди" in achievements and "Пока впереди" not in achievements
    supplied={"text":"Только сохранённое наблюдение","record_count":3,
              "evidence":{"explanation":"Фактическое объяснение"}}
    pattern=progress_pattern_item(supplied,render=False)
    assert "Только сохранённое наблюдение" in pattern
    assert "прогноз" not in pattern.lower()


def test_shared_hub_design_book_and_action_rail_contract():
    for token, value in (("xs","4px"),("sm","8px"),("md","12px"),
                         ("lg","16px"),("xl","20px"),("2xl","24px")):
        assert f"--opora-space-{token}:{value}" in DESIGN_SYSTEM_CSS
    for declaration in ("--opora-page-inset:16px", "--opora-card-radius:16px",
                        "--opora-card-border:#E4E8E5", "--opora-background:#F8F8F6",
                        "--opora-surface:#FFFFFF", "--opora-accent:#4F806C"):
        assert declaration in DESIGN_SYSTEM_CSS
    assert hub_action_card('Все достижения','Этапы','achievements',render=False)[2]=='achievements'
    source=inspect.getsource(nav_row)
    assert 'hub_action_card(' in source
    rail=DESIGN_SYSTEM_CSS.split('[class*="st-key-hub_action_"] button{',1)[1].split('}',1)[0]
    assert 'gap:0!important' in rail and 'padding:12px 42px 12px 14px' in rail
    content_rail=DESIGN_SYSTEM_CSS.split(
        '[class*="st-key-hub_action_"] button > div{',1)[1].split('}',1)[0]
    for declaration in ('display:flex!important', 'justify-content:flex-start!important',
                        'width:100%!important', 'gap:0!important'):
        assert declaration in content_rail
    assert 'flex:0 0 32px' in DESIGN_SYSTEM_CSS
    markdown=DESIGN_SYSTEM_CSS.split(
        '[class*="st-key-hub_action_"] button [data-testid="stMarkdownContainer"]{',1
    )[1].split('}',1)[0]
    for declaration in ('flex:1 1 auto!important', 'min-width:0!important',
                        'margin:0 0 0 10px!important'):
        assert declaration in markdown


def test_five_hubs_share_layout_primitives_without_global_gap_hack():
    import app
    renderers=(app.render_home,app.render_progress,app.render_support_hub,app.render_care,app.render_about)
    names=('home','progress','support','care','about')
    for renderer,name in zip(renderers,names):
        assert f'with hub_screen("{name}"):' in inspect.getsource(renderer)
    progress=inspect.getsource(app.render_progress)
    assert progress.count('with hub_section(')==4
    assert 'st.space(' not in progress
    assert 'progress_navigation_card("Недельный отчёт"' in progress
    assert 'progress_navigation_card("Все достижения"' in progress
    assert 'progress_navigation_card("Все закономерности"' in progress
    assert '[data-testid="stVerticalBlock"]{gap:' not in DESIGN_SYSTEM_CSS
    assert 'margin:-' not in DESIGN_SYSTEM_CSS
    assert 'translateY' in DESIGN_SYSTEM_CSS  # chevrons only, never whole sections
    assert '.opora-progress-section-header' in DESIGN_SYSTEM_CSS  # legacy detail primitive remains supported


def test_hub_layout_foundation_contract(monkeypatch):
    calls=[]

    class Container:
        def __enter__(self):
            calls.append("enter")

        def __exit__(self, *args):
            calls.append("exit")

    def container(*, key, gap):
        calls.append((key, gap))
        return Container()

    monkeypatch.setattr("ui_components.st.container", container)
    monkeypatch.setattr("ui_components.section_header", lambda title: calls.append(("title", title)))

    hub_screen("home")
    assert calls == [("hub_screen_home", "small")]

    calls.clear()
    with hub_section("Достижения", key="progress_achievements"):
        calls.append("content")
    assert calls == [
        ("hub_section_progress_achievements", "small"),
        "enter",
        ("title", "Достижения"),
        "content",
        "exit",
    ]
    assert inspect.isgeneratorfunction(hub_section.__wrapped__)


def test_layout_css_and_deployment_marker_regressions():
    assert '[data-testid="stVerticalBlock"]:has(.opora-home-header)' not in DESIGN_SYSTEM_CSS
    assert 'padding:16px calc(76px + var(--safe))' not in DESIGN_SYSTEM_CSS
    assert 'padding:16px 16px calc(76px + var(--safe)) 16px' in DESIGN_SYSTEM_CSS
    assert "PR51-CHECK" not in Path("app.py").read_text(encoding="utf-8")


def test_frozen_navigation_and_sos_contracts_remain_intact():
    import app
    assert tuple(x[1] for x in NAV_ITEMS)==('home','progress','support','care','about')
    assert 'with st.bottom:' in inspect.getsource(bottom_nav)
    source=Path(inspect.getsourcefile(app)).read_text()
    assert 'def render_sos():' in source
    assert 'routes={' in source
