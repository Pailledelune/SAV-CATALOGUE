from helpers import py

SETUP = """
local selection = require("selection")
local s = selection.new(%d)
"""


def run(lua, max_n, body):
    return lua.execute(SETUP % max_n + body)


def test_selection_max(lua):
    r = run(lua, 2, """
    local r = {s:toggle("a"), s:toggle("b"), s:toggle("c")}
    r[4] = s:count()
    return r
    """)
    assert py(r) == ["added", "added", "full", 2]


def test_selection_toggle_remove(lua):
    r = run(lua, 2, """
    local r = {s:toggle("a"), s:has("a"), s:toggle("a"), s:has("a")}
    s:toggle("a"); s:toggle("b")
    r[5] = s:toggle("a")   -- present while full -> removed
    r[6] = s:count()
    s:remove("b")
    r[7] = s:count()
    s:toggle("x"); s:clear()
    r[8] = s:count()
    return r
    """)
    assert py(r) == ["added", True, "removed", False, "removed", 1, 0, 0]


def test_selection_order_and_prune(lua):
    r = run(lua, 5, """
    s:toggle("a"); s:toggle("b"); s:toggle("c")
    local before = s:ids()
    s:prune({b = true})
    return {before, s:ids(), s:count()}
    """)
    before, after, n = py(r)
    assert before == ["a", "b", "c"]
    assert after == ["b"]
    assert n == 1
