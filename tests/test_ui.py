# ui.lua avec une API info-beamer factice (resource) : police et fleches.
# Une police absente est simulee par un retour nil : une erreur Lua levee sous
# pcall declenche, sous Windows, le rapport du faulthandler de pytest (LuaJIT
# deroule les erreurs par exceptions SEH). ui.set_font traite les deux cas
# par la meme branche (pcall puis "ok and font").

STUB = """
loaded, draws = {}, {}
resource = {
    load_font = function(name)
        if name ~= "default-font.ttf" and name ~= "autre.ttf" then return nil end
        loaded[#loaded + 1] = name
        return {name = name,
                width = function(self, t, s) return #t * s end,
                write = function() return 1 end}
    end,
    create_colored_texture = function()
        return {draw = function(self, x1, y1, x2, y2) draws[#draws + 1] = {x1, y1, x2, y2} end}
    end,
}
print = function() end
"""


def load_ui(lua):
    lua.execute(STUB)
    return lua.eval('require "ui"')


def test_font_default_and_option(lua):
    ui = load_ui(lua)
    assert ui.font.name == "default-font.ttf"
    ui.set_font("autre.ttf")
    assert ui.font.name == "autre.ttf"
    ui.set_font(None)
    assert ui.font.name == "default-font.ttf"


def test_missing_font_falls_back(lua):
    ui = load_ui(lua)
    ui.set_font("absente.ttf")
    assert ui.font.name == "default-font.ttf"


def test_no_font_at_all_does_not_crash(lua):
    lua.execute(STUB)
    lua.execute('resource.load_font = function() return nil end')
    ui = lua.eval('require "ui"')
    assert ui.fit_size("Bonjour", 40, 100) == 40
    ui.text_center(lua.table(0, 0, 100, 100), "Bonjour", 40, lua.table(1, 1, 1))


def test_arrow_is_drawn_without_glyph(lua):
    ui = load_ui(lua)
    ui.arrow(lua.table(0, 100, 130, 980), "left", lua.table(0, 0, 0))
    draws = [tuple(d.values()) for d in lua.globals().draws.values()]
    assert len(draws) > 10
    # pointe a gauche : la premiere bande est la plus basse
    assert (draws[0][3] - draws[0][1]) < (draws[-1][3] - draws[-1][1])
    assert all(0 <= d[0] and d[2] <= 130 and 100 <= d[1] and d[3] <= 980 for d in draws)
