from helpers import lua_table, py


def test_luajit_available(lua):
    assert lua.eval("jit.version").startswith("LuaJIT 2.1")


def test_roundtrip(lua):
    t = lua_table(lua, {"a": [1, 2], "b": {"c": "x"}})
    assert py(t) == {"a": [1, 2], "b": {"c": "x"}}
