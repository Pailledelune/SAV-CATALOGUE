import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def lua():
    import lupa.luajit21 as lj

    rt = lj.LuaRuntime(unpack_returned_tuples=True)
    path = ROOT.replace("\\", "/") + "/?.lua;"
    rt.execute("package.path = ... .. package.path", path)
    return rt


class JsContext:
    def __init__(self, ctx):
        self.ctx = ctx

    def call(self, name, *args):
        payload = json.dumps(list(args))
        out = self.ctx.eval(
            "(function(){var r = %s.apply(null, JSON.parse(%s));"
            " return r === undefined ? 'null' : JSON.stringify(r);})()"
            % (name, json.dumps(payload))
        )
        return json.loads(out)


@pytest.fixture
def js():
    import quickjs

    path = os.path.join(ROOT, "catalog-model.js")
    if not os.path.exists(path):
        pytest.skip("catalog-model.js absent")
    ctx = quickjs.Context()
    with open(path, encoding="utf-8") as f:
        ctx.eval(f.read())
    return JsContext(ctx)
