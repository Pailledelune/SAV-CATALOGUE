from helpers import lua_table, py


def mod(lua):
    return lua.execute('return require "layout"')


def test_fit_4_3_in_content(lua):
    m = mod(lua)
    content = lua_table(lua, [0, 100, 1920, 980])
    x1, y1, x2, y2 = m.fit(1440, 1080, content)
    assert abs((x2 - x1) - 1173.33) < 0.01
    assert abs((y2 - y1) - 880) < 0.01
    assert abs(x1 - (1920 - (x2 - x1)) / 2) < 0.01
    assert abs(y1 - 100) < 0.01


def test_fit_wide_letterbox(lua):
    m = mod(lua)
    x1, y1, x2, y2 = m.fit(1920, 1080, lua_table(lua, [0, 0, 1000, 1000]))
    assert y1 > 0 and x1 == 0 and x2 == 1000


def test_grid_3x2_gap20(lua):
    m = mod(lua)
    content = [0, 100, 1920, 980]
    cells = py(m.grid(3, 2, lua_table(lua, content), 20))
    assert len(cells) == 6
    for x1, y1, x2, y2 in cells:
        assert abs((x2 - x1) / (y2 - y1) - 4 / 3) < 0.01
        assert x1 >= 0 and x2 <= 1920 and y1 >= 100 and y2 <= 980
    assert [c[1] for c in cells[:3]] == [cells[0][1]] * 3
    assert cells[3][1] > cells[0][1]
    assert cells[1][0] > cells[0][0]


def test_pages(lua):
    m = mod(lua)
    assert m.pages(0, 6) == 1
    assert m.pages(6, 6) == 1
    assert m.pages(7, 6) == 2


def test_page_slice_last(lua):
    m = mod(lua)
    items = lua_table(lua, [1, 2, 3, 4, 5, 6, 7, 8])
    assert py(m.page_slice(items, 6, 2)) == [7, 8]
    assert py(m.page_slice(items, 6, 1)) == [1, 2, 3, 4, 5, 6]
    assert len(list(m.page_slice(items, 6, 3).keys())) == 0


GRID_BOX = [130, 115, 1790, 965]


def test_summary_grid_24_per_page_fixed_size(lua):
    m = mod(lua)
    assert m.SUMMARY_PER_PAGE == 24
    rects = py(m.summary_grid(30, lua_table(lua, GRID_BOX)))
    assert len(rects) == 24
    # 6 colonnes x 4 rangees, la grille pleine occupe toute la largeur
    assert rects[0][0] == 130 and rects[5][2] == 1790
    assert rects[0][1] == 116 and rects[23][3] == 964
    assert len(list(m.summary_grid(0, lua_table(lua, [0, 0, 100, 100])).keys())) == 0


def test_summary_tile_size_does_not_depend_on_count(lua):
    m = mod(lua)
    for n in (1, 5, 9, 16, 20, 24):
        for x1, y1, x2, y2 in py(m.summary_grid(n, lua_table(lua, GRID_BOX))):
            assert (x2 - x1, y2 - y1) == (260, 197), n


def test_summary_partial_grid_is_centered(lua):
    m = mod(lua)
    rects = py(m.summary_grid(9, lua_table(lua, GRID_BOX)))
    # 2 rangees centrees verticalement ; la derniere (3 tuiles) centree
    top, bottom = rects[0][1], rects[-1][3]
    assert abs((top - 115) - (965 - bottom)) <= 1
    left, right = rects[6][0], rects[8][2]
    assert abs((left - 130) - (1790 - right)) <= 1
    assert rects[0][0] == 130 and rects[5][2] == 1790


def test_hit_topmost(lua):
    m = mod(lua)
    regions = lua_table(lua, [
        {"id": "a", "rect": [0, 0, 100, 100]},
        {"id": "b", "rect": [50, 50, 150, 150]},
    ])
    assert m.hit(regions, 60, 60) == "b"
    assert m.hit(regions, 10, 10) == "a"
    assert m.hit(regions, 99, 99) == "b"
    assert m.hit(regions, 0, 0) == "a"
    assert m.hit(regions, 150, 150) is None
    assert m.hit(regions, 100, 10) is None
    assert m.hit(regions, 500, 500) is None


def test_cover_square_in_tall_box_crops_sides(lua):
    m = mod(lua)
    # image carree dans une case plus haute que large : on recadre a gauche/droite
    tx1, ty1, tx2, ty2 = m.cover(800, 800, lua_table(lua, [0, 0, 400, 800]))
    assert (ty1, ty2) == (0, 1)
    assert abs(tx1 - 0.25) < 1e-9 and abs(tx2 - 0.75) < 1e-9


def test_cover_square_in_wide_box_crops_top_bottom(lua):
    m = mod(lua)
    tx1, ty1, tx2, ty2 = m.cover(800, 800, lua_table(lua, [0, 0, 800, 400]))
    assert (tx1, tx2) == (0, 1)
    assert abs(ty1 - 0.25) < 1e-9 and abs(ty2 - 0.75) < 1e-9


def test_cover_same_ratio_keeps_whole_image(lua):
    m = mod(lua)
    assert tuple(m.cover(1440, 1080, lua_table(lua, [0, 0, 400, 300]))) == (0, 0, 1, 1)


def test_header_is_70px_and_content_follows(lua):
    m = mod(lua)
    assert py(m.ZONES.header) == [0, 0, 1920, 70]
    assert py(m.ZONES.content) == [0, 70, 1920, 980]


def items(lua, names):
    return lua_table(lua, [lua_table(lua, {"id": n}) for n in names])


def place(lua, regular, special, page):
    m = mod(lua)
    out = m.summary_layout(items(lua, regular), items(lua, special), page,
                           lua_table(lua, GRID_BOX))
    return [(e["item"]["id"], py(e["rect"])) for e in out.values()]


def cols_rows(rect):
    # colonne / rangee (0..5 / 0..3) d'une tuile 260x197 dans GRID_BOX
    return round((rect[0] - 130) / 280), round((rect[1] - 101) / 217)


def test_specials_pinned_bottom_center_row_4(lua):
    got = place(lua, ["a", "b", "c", "d", "e", "f", "g"], ["new", "info"], 1)
    pos = {i: cols_rows(r) for i, r in got}
    assert pos["new"] == (2, 3) and pos["info"] == (3, 3)
    # les categories ordinaires partent du haut, la rangee incomplete centree
    assert [pos[k][1] for k in "abcdefg"] == [0] * 6 + [1]
    assert pos["g"][0] == 2 or pos["g"][0] == 3


def test_regulars_fill_row_4_sides_then_next_page(lua):
    reg = ["r%d" % i for i in range(25)]
    got = place(lua, reg, ["new", "info"], 1)
    assert len(got) == 24
    pos = {i: cols_rows(r) for i, r in got}
    assert pos["new"] == (2, 3) and pos["info"] == (3, 3)
    row4 = sorted(c for i, (c, r) in pos.items() if r == 3 and i.startswith("r"))
    assert row4 == [0, 1, 4, 5]
    page2 = place(lua, reg, ["new", "info"], 2)
    assert [i for i, _ in page2] == ["r22", "r23", "r24"]
    m = mod(lua)
    assert m.summary_pages(25, 2) == 2 and m.summary_pages(22, 2) == 1
    assert m.summary_pages(0, 0) == 1


def test_no_specials_keeps_centered_grid(lua):
    got = place(lua, ["a", "b", "c"], [], 1)
    m = mod(lua)
    expect = py(m.summary_grid(3, lua_table(lua, GRID_BOX)))
    assert [r for _, r in got] == expect


def test_tile_label_name_and_count_options(lua):
    m = mod(lua)
    assert m.tile_label("Téléviseurs", 3, True, True) == "Téléviseurs (3)"
    assert m.tile_label("Téléviseurs", 3, False, True) == "(3)"
    assert m.tile_label("Téléviseurs", 3, True, False) == "Téléviseurs"
    # ni nom ni quantite : pas de bande, le visuel occupe toute la tuile
    assert m.tile_label("Téléviseurs", 3, False, False) is None
