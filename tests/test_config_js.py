import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STUB_IB = """
var console = {log: function(){}, warn: function(){}, error: function(){}};
var ib = {
  assets: {}, node_assets: {}, config: null, saved: [],
  setDefaultStyle: function() {},
  setConfig: function(c) { ib.saved.push(JSON.stringify(c)); },
  ready: new Promise(function() {}),
};
"""


@pytest.fixture
def editor():
    quickjs = pytest.importorskip("quickjs")
    ctx = quickjs.Context()
    ctx.eval(STUB_IB)
    for name in ["vue.js", "vuex.js", "catalog-model.js", "config.js"]:
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            ctx.eval(f.read())
        if name == "vuex.js":
            ctx.eval("Vue.use(Vuex)")  # automatique dans le navigateur (window.Vue)
    with open(os.path.join(ROOT, "node.json"), encoding="utf-8") as f:
        defaults = {o["name"]: o["default"] for o in json.load(f)["options"]}
    ctx.eval("store.dispatch('init', {assets: {}, node_assets: {}, config: %s});"
             "store.subscribe(function(m, s) { ib.setConfig(s.config) })" % json.dumps(defaults))
    return ctx


def commit(ctx, mutation, payload):
    ctx.eval("store.commit(%s, %s)" % (json.dumps(mutation), json.dumps(payload)))


def saved(ctx):
    return json.loads(ctx.eval("ib.saved[ib.saved.length - 1]"))


def test_editor_codes_and_saved_config(editor):
    commit(editor, "add_category", {"id": "c-ll"})
    commit(editor, "update_category", {"id": "c-ll", "key": "prefix", "val": "LL"})
    for n in (1, 2):
        commit(editor, "add_offer", {"id": "o%d" % n, "category_id": "c-ll", "asset_id": n, "added": "2026-12-05"})
    commit(editor, "delete_offer", "o2")
    commit(editor, "add_offer", {"id": "o3", "category_id": "c-ll", "asset_id": 3, "added": "2026-12-05"})
    cfg = saved(editor)
    assert [o["code"] for o in cfg["offers"]] == ["LL001", "LL003"]
    assert cfg["code_counters"] == {"LL": 3}
    assert cfg["offers"][0] == {"id": "o1", "category": "c-ll", "code": "LL001", "asset": 1,
                                "added": "2026-12-05", "ends": ""}


def test_editor_info_offer_has_no_code(editor):
    commit(editor, "add_offer", {"id": "i1", "category_id": "cat-infos-sav", "asset_id": 7, "added": "2026-12-05"})
    cfg = saved(editor)
    assert cfg["offers"][-1]["code"] == "" and cfg["code_counters"] == {}


def test_editor_move_category(editor):
    commit(editor, "move_category", {"id": "cat-hifi", "delta": -1})
    assert [c["id"] for c in saved(editor)["categories"]][:2] == ["cat-hifi", "cat-tv"]


def test_prefix_can_change_after_codes_were_issued(editor):
    editor.eval("store.dispatch('init', {assets: {}, node_assets: {}, config: {"
                "categories: [{id: 'c', name: 'TV', kind: 'offers', prefix: 'TV'}],"
                "offers: [{id: 'o1', category: 'c', code: 'TV001', asset: 1, added: '', ends: ''}],"
                "code_counters: {TV: 1, TL: 2}}})")
    commit(editor, "update_category", {"id": "c", "key": "prefix", "val": "TL"})
    commit(editor, "add_offer", {"id": "o2", "category_id": "c", "asset_id": 2, "added": "2026-12-05"})
    cfg = saved(editor)
    # l'offre existante garde son code, la nouvelle continue la numerotation du prefixe
    assert [o["code"] for o in cfg["offers"]] == ["TV001", "TL003"]
    assert cfg["code_counters"] == {"TV": 1, "TL": 3}


def test_new_category_settings_saved(editor):
    commit(editor, "set_config", {"key": "new_category", "val": False})
    commit(editor, "set_config", {"key": "new_category_name", "val": "Arrivages"})
    cfg = saved(editor)
    assert cfg["new_category"] is False and cfg["new_category_name"] == "Arrivages"


def test_header_title_saved(editor):
    commit(editor, "set_config", {"key": "header_title", "val": "Occasions SAV"})
    assert saved(editor)["header_title"] == "Occasions SAV"


def test_badge_and_placement_settings_saved(editor):
    commit(editor, "set_config", {"key": "new_badge_text", "val": "Arrivage"})
    commit(editor, "set_config", {"key": "summary_specials_bottom", "val": False})
    cfg = saved(editor)
    assert cfg["new_badge_text"] == "Arrivage" and cfg["summary_specials_bottom"] is False


def test_tile_label_settings_per_category(editor):
    commit(editor, "add_category", {"id": "c-x"})
    cat = [c for c in saved(editor)["categories"] if c["id"] == "c-x"][0]
    assert cat["show_name"] is True and cat["show_count"] is True
    commit(editor, "update_category", {"id": "c-x", "key": "show_name", "val": False})
    commit(editor, "set_config", {"key": "new_category_show_count", "val": False})
    cfg = saved(editor)
    cat = [c for c in cfg["categories"] if c["id"] == "c-x"][0]
    assert cat["show_name"] is False and cfg["new_category_show_count"] is False
