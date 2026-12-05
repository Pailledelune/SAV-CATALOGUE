from helpers import lua_table, py


def select(lua, used, frame, max_cached, max_age):
    f = lua.execute("return function(u, f, m, a) local r = require('evict').select(u, f, m, a) table.sort(r) return r end")
    return py(f(lua_table(lua, used), frame, max_cached, max_age))


def test_under_cap_recent_kept(lua):
    assert select(lua, {"a": 10, "b": 9}, 10, 12, 300) == {}


def test_old_entries_disposed_whatever_the_count(lua):
    assert select(lua, {"a": 10, "b": 9, "c": 800}, 1000, 12, 300) == ["a", "b"]


def test_over_cap_oldest_unused_first(lua):
    used = {"a": 5, "b": 3, "c": 4, "d": 10, "e": 10}
    assert select(lua, used, 10, 3, 300) == ["b", "c"]


def test_in_use_this_frame_never_disposed(lua):
    used = {"a": 10, "b": 10, "c": 10, "d": 9}
    assert select(lua, used, 10, 2, 300) == ["d"]
