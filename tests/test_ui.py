# ui.lua avec une API info-beamer factice (resource) : police et fleches.
# Une police absente est simulee par un retour nil : une erreur Lua levee sous
# pcall declenche, sous Windows, le rapport du faulthandler de pytest (LuaJIT
# deroule les erreurs par exceptions SEH). ui.set_font traite les deux cas
# par la meme branche (pcall puis "ok and font").

STUB = """
loaded, draws = {}, {}
resource = {
    load_font = function(name)
        if name ~= "DejaVuSans.ttf" and name ~= "autre.ttf" then return nil end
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
    assert ui.font.name == "DejaVuSans.ttf"
    ui.set_font("autre.ttf")
    assert ui.font.name == "autre.ttf"
    ui.set_font(None)
    assert ui.font.name == "DejaVuSans.ttf"


def test_missing_font_falls_back(lua):
    ui = load_ui(lua)
    ui.set_font("absente.ttf")
    assert ui.font.name == "DejaVuSans.ttf"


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


def test_image_cover_fills_box_with_texcoords(lua):
    ui = load_ui(lua)
    lua.execute("""
        img_draws = {}
        cache = {ready = function(f)
            return {draw = function(self, ...) img_draws[#img_draws + 1] = {...} end}, 800, 800
        end}
    """)
    lua.eval("function(ui) ui.image(cache, 'tv.png', {0, 0, 400, 800}, 1, nil, nil, nil, true) end")(ui)
    d = list(lua.globals().img_draws[1].values())
    # toute la case est couverte, l'image est recadree a gauche et a droite
    assert d[:5] == [0, 0, 400, 800, 1]
    assert abs(d[5] - 0.25) < 1e-9 and d[6] == 0 and abs(d[7] - 0.75) < 1e-9 and d[8] == 1


def test_image_default_still_fits(lua):
    ui = load_ui(lua)
    lua.execute("""
        img_draws = {}
        cache = {ready = function(f)
            return {draw = function(self, ...) img_draws[#img_draws + 1] = {...} end}, 800, 800
        end}
    """)
    lua.eval("function(ui) ui.image(cache, 'tv.png', {0, 0, 400, 800}) end")(ui)
    d = list(lua.globals().img_draws[1].values())
    assert d == [0, 200, 400, 600, 1]


def test_wrap_keeps_size_by_breaking_lines(lua):
    ui = load_ui(lua)
    # police factice : largeur = nb d'octets x taille
    size, lines = ui.fit_wrapped("NOUVEAUX ARRIVAGES SAV", 40, 20, 240, 150)
    lines = list(lines.values())
    assert len(lines) > 1
    assert size >= 24
    assert all(len(l.encode()) * size <= 240 for l in lines)
    assert " ".join(lines) == "NOUVEAUX ARRIVAGES SAV"


def test_wrap_short_text_stays_on_one_line(lua):
    ui = load_ui(lua)
    size, lines = ui.fit_wrapped("TV", 40, 20, 240, 150)
    assert size == 40 and list(lines.values()) == ["TV"]


def test_wrap_shrinks_when_lines_do_not_fit_height(lua):
    ui = load_ui(lua)
    size, lines = ui.fit_wrapped("UN DEUX TROIS QUATRE CINQ SIX", 40, 16, 120, 60)
    n = len(list(lines.values()))
    assert n * size * 1.15 <= 60 + 1e-9 or size == 16
