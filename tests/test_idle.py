from helpers import py

PRE = """
local idle = require("idle")
local function mk(prefix, n)
  local t = {}
  for i = 1, n do t[i] = {id = prefix .. i} end
  return t
end
local function lbl(r)
  if r.kind == "welcome" then return "W" end
  return r.kind .. ":" .. r.offer.id
end
local function take(q, n)
  local out = {}
  for i = 1, n do out[i] = lbl(q:next()) end
  return out
end
local function rng_one(n) return 1 end
"""


def run(lua, body):
    return py(lua.execute(PRE + body))


def test_idle_no_repeat_in_round(lua):
    r = run(lua, """
    local seq = {3, 2, 4, 1, 2, 5, 1}
    local i = 0
    local q = idle.new(function(n) i = i + 1; return (seq[(i - 1) % #seq + 1] - 1) % n + 1 end)
    q:set_content(mk("o", 5), {}, 99)
    return take(q, 5)
    """)
    assert len(set(r)) == 5
    assert all(x.startswith("offer:o") for x in r)
    r2 = run(lua, """
    local q = idle.new(function(n) return n end)
    q:set_content(mk("o", 5), {}, 99)
    local a = take(q, 5)
    local b = take(q, 5)
    return {a, b}
    """)
    assert len(set(r2[0])) == 5 and len(set(r2[1])) == 5


def test_idle_info_every(lua):
    r = run(lua, """
    local q = idle.new(rng_one)
    q:set_content(mk("o", 6), mk("i", 2), 3)
    return take(q, 10)
    """)
    kinds = [x.split(":")[0] for x in r]
    assert kinds == ["offer"] * 3 + ["info"] + ["offer"] * 3 + ["info"] + ["offer"] * 2
    assert r[3] == "info:i1" and r[7] == "info:i2"
    assert len(set(r[0:3] + r[4:7])) == 6


def test_idle_info_every_default(lua):
    r = run(lua, """
    local q = idle.new(rng_one)
    q:set_content(mk("o", 10), mk("i", 1), nil)
    return take(q, 6)
    """)
    assert [x.split(":")[0] for x in r] == ["offer"] * 5 + ["info"]


def test_idle_infos_only(lua):
    r = run(lua, """
    local q = idle.new(rng_one)
    q:set_content({}, mk("i", 2), 3)
    return take(q, 3)
    """)
    assert r == ["info:i1", "info:i2", "info:i1"]


def test_idle_empty(lua):
    r = run(lua, """
    local q = idle.new(rng_one)
    local a = lbl(q:next())
    q:set_content({}, {}, 3)
    return {a, lbl(q:next())}
    """)
    assert r == ["W", "W"]


def test_idle_content_change(lua):
    r = run(lua, """
    local q = idle.new(rng_one)
    q:set_content(mk("o", 5), {}, 99)
    local first = take(q, 2)
    q:set_content({{id = "o4"}, {id = "o5"}, {id = "n1"}}, {}, 99)
    local rest = take(q, 12)
    return {first, rest}
    """)
    first, rest = r
    assert all(x in ("offer:o4", "offer:o5", "offer:n1") for x in rest)


def test_idle_content_change_to_empty_and_info_reset(lua):
    r = run(lua, """
    local q = idle.new(rng_one)
    q:set_content(mk("o", 3), mk("i", 3), 1)
    local a = take(q, 4)  -- o i1 o i2
    q:set_content({}, mk("j", 1), 1)
    return {a, take(q, 2)}
    """)
    assert r[1] == ["info:j1", "info:j1"]
