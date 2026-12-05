from helpers import lua_table, py

SETUP = """
local catalog = require("catalog")
local app = require("app")
local function cfg(n)
    local offers = {}
    for i = 1, n do
        offers[#offers + 1] = {id = "o" .. i, code = "A" .. i, asset = "a" .. i .. ".jpg", category = "c1"}
    end
    return {
        categories = {{id = "c1", name = "Un", kind = "offers", tile = "t.jpg"},
                      {id = "c2", name = "Deux", kind = "offers", tile = "t.jpg"}},
        offers = offers,
    }
end
local function model(n) return catalog.build(cfg(n), {valid = false}) end
local a = app.new({per_page = 6, idle_timeout = 90, selection_max = 12})
a:set_model(model(8))
"""


def run(lua, body):
    return lua.execute(SETUP + body)


def test_idle_touch_goes_to_summary(lua):
    r = run(lua, """
    local before = a.state.screen
    a:action("touch", nil, 1)
    return {before, a.state.screen}
    """)
    assert py(r) == ["idle", "summary"]


def test_open_category_page1(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("open_category", "nope", 3)
    return {a.state.screen, a.state.category, a.state.page}
    """)
    assert py(r) == ["grid", "c1", 1]


def test_next_page_bounded(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("next_page", nil, 3)
    a:action("next_page", nil, 4)
    local p = a.state.page
    a:action("prev_page", nil, 5)
    a:action("prev_page", nil, 6)
    return {p, a.state.page}
    """)
    assert py(r) == [2, 1]


def test_close_offer_returns_to_its_page(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    local id = a.model.by_category.c1[8].id
    a:action("open_offer", id, 3)
    local z = {a.state.screen, a.state.offer == id}
    a:action("close_offer", nil, 4)
    return {z[1], z[2], a.state.screen, a.state.page}
    """)
    assert py(r) == ["zoom", True, "grid", 2]


def test_timeout_to_idle_clears_selection(lua):
    r = run(lua, """
    a:action("touch", nil, 10)
    a:action("open_category", "c1", 10)
    a:action("open_offer", "o1", 10)
    a:action("toggle_selection", nil, 10)
    a:tick(99)
    local s1, c1 = a.state.screen, a.selection:count()
    a:tick(100)
    return {s1, c1, a.state.screen, a.selection:count()}
    """)
    assert py(r) == ["zoom", 1, "idle", 0]


def test_model_change_offer_removed(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("open_offer", "o8", 3)
    a:set_model(model(3))
    return {a.state.screen, a.state.category, a.state.page}
    """)
    assert py(r) == ["grid", "c1", 1]


def test_model_change_page_out_of_range(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("next_page", nil, 3)
    a:set_model(model(3))
    return {a.state.screen, a.state.page}
    """)
    assert py(r) == ["grid", 1]


def test_model_change_category_gone(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:set_model(model(0))
    return {a.state.screen}
    """)
    assert py(r) == ["summary"]


def test_model_change_prunes_selection(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("toggle_selection", "o1", 2)
    a:action("toggle_selection", "o8", 3)
    a:set_model(model(3))
    return a.selection:ids()
    """)
    assert py(r) == ["o1"]


def test_toggle_selection_from_zoom(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("open_offer", "o2", 3)
    a:action("toggle_selection", nil, 4)
    local added = a.selection:has("o2")
    a:action("toggle_selection", nil, 5)
    return {added, a.selection:has("o2")}
    """)
    assert py(r) == [True, False]


def test_model_change_selection_from_zoom_offer_removed(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("open_offer", "o8", 3)
    a:action("show_selection", nil, 4)
    a:set_model(model(3))
    return {a.state.screen, a.state.from, tostring(a.state.offer), a.state.category}
    """)
    assert py(r) == ["selection", "grid", "nil", "c1"]


def test_model_change_selection_from_grid_category_gone(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("show_selection", nil, 3)
    a:set_model(model(0))
    return {a.state.screen, a.state.from, tostring(a.state.category)}
    """)
    assert py(r) == ["selection", "summary", "nil"]


def test_clear_selection_action(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("toggle_selection", "o1", 2)
    a:action("toggle_selection", "o2", 3)
    a:action("show_selection", nil, 4)
    local before = a.selection:count()
    a:action("clear_selection", nil, 5)
    return {before, a.selection:count(), a.state.screen, a.last_activity}
    """)
    assert py(r) == [2, 0, "selection", 5]


def test_to_idle_forces_idle_and_clears_selection(lua):
    r = run(lua, """
    a:action("touch", nil, 1)
    a:action("open_category", "c1", 2)
    a:action("open_offer", "o1", 3)
    a:action("toggle_selection", nil, 4)
    a:to_idle()
    return {a.state.screen, tostring(a.state.offer), tostring(a.state.category),
            a.selection:count()}
    """)
    assert py(r) == ["idle", "nil", "nil", 0]


INFO_SETUP = """
local catalog = require("catalog")
local app = require("app")
local m = catalog.build({
    categories = {{id = "c1", name = "Un", kind = "offers"},
                  {id = "i", name = "Infos", kind = "info", on_summary = true}},
    offers = {{id = "o1", code = "A1", asset = "a.jpg", category = "c1"},
              {id = "p1", code = "", asset = "p1.jpg", category = "i"},
              {id = "p2", code = "", asset = "p2.jpg", category = "i"}},
}, {valid = false})
local a = app.new({per_page = 6, idle_timeout = 90, selection_max = 12})
a:set_model(m)
a:action("touch", nil, 1)
"""


def test_info_category_opens_page_viewer(lua):
    r = lua.execute(INFO_SETUP + """
    a:action("open_category", "i", 2)
    local first = {a.state.screen, a.state.offer}
    a:action("next_offer", nil, 3)
    a:action("next_offer", nil, 4)
    local last = a.state.offer
    a:action("prev_offer", nil, 5)
    local back = a.state.offer
    a:action("close_offer", nil, 6)
    return {first[1], first[2], last, back, a.state.screen}
    """)
    assert py(r) == ["info", "p1", "p2", "p1", "summary"]


def test_info_viewer_falls_back_to_summary_when_pages_removed(lua):
    r = lua.execute(INFO_SETUP + """
    a:action("open_category", "i", 2)
    a:set_model(catalog.build({categories = {{id = "c1", name = "Un", kind = "offers"}},
        offers = {{id = "o1", code = "A1", asset = "a.jpg", category = "c1"}}}, {valid = false}))
    return a.state.screen
    """)
    assert py(r) == "summary"
