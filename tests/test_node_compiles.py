import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_node_lua_compiles(lua):
    src = open("node.lua", encoding="utf-8").read()
    ok, err = lua.execute("return function(s) local f, e = loadstring(s) return f ~= nil, e end")(src)
    assert ok, err


def test_ui_lua_compiles(lua):
    src = open("ui.lua", encoding="utf-8").read()
    ok, err = lua.execute("return function(s) local f, e = loadstring(s) return f ~= nil, e end")(src)
    assert ok, err


@pytest.mark.parametrize("name", ["node.lua", "ui.lua"])
def test_required_modules_exist(name):
    import re
    src = open(os.path.join(ROOT, name), encoding="utf-8").read()
    builtin = {"json"}
    for mod in re.findall(r"""require\s*\(?\s*["']([\w.]+)["']""", src):
        if mod in builtin:
            continue
        assert os.path.exists(os.path.join(ROOT, mod + ".lua")), mod
