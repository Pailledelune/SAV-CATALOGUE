from helpers import lua_table, py


def new(lua, **kw):
    mod = lua.execute('return require "gesture"')
    return mod.new(lua_table(lua, kw))


def feed(g, steps):
    out = []
    for down, x, y in steps:
        out.append(py(g.update(g, down, x, y)))
    return out


def test_tap(lua):
    g = new(lua)
    r = feed(g, [(True, 100, 100), (True, 105, 102), (False, 110, 105)])
    assert r[:2] == [None, None]
    assert r[2] == {"type": "tap", "x": 100, "y": 100}


def test_swipe_left(lua):
    g = new(lua)
    r = feed(g, [(True, 800, 500), (True, 600, 510), (False, 600, 510)])
    assert r[:2] == [None, None]
    assert r[2] == {"type": "swipe", "dir": "left"}


def test_swipe_never_taps(lua):
    g = new(lua)
    r = feed(g, [(True, 100, 100), (True, 300, 100), (True, 105, 100), (False, 105, 100)])
    assert r[:3] == [None, None, None]
    assert r[3] == {"type": "swipe", "dir": "right"}


def test_vertical_ignored(lua):
    g = new(lua)
    r = feed(g, [(True, 100, 100), (False, 110, 400)])
    assert r == [None, None]


def test_repeated_down_no_event(lua):
    g = new(lua)
    r = feed(g, [(True, 100, 100)] * 5)
    assert r == [None] * 5


def test_release_without_press_no_event(lua):
    g = new(lua)
    assert feed(g, [(False, 10, 10), (False, 10, 10)]) == [None, None]
