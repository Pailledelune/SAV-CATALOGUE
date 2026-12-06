import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_node_json_options():
    opts = {o["name"]: o for o in json.load(open(os.path.join(ROOT, "node.json"), encoding="utf-8"))["options"]}
    for name in ["categories", "offers", "code_counters", "grid_cols", "grid_rows", "idle_timeout",
                 "idle_duration", "info_every", "new_days", "selection_max", "banner_mode",
                 "banner_logo", "banner_name", "banner_messages", "banner_image", "opening_hours"]:
        assert name in opts
    offer_fields = {i["name"]: i for i in opts["offers"]["items"]}
    assert offer_fields["asset"]["type"] == "resource"
    assert opts["grid_cols"]["default"] == 3 and opts["idle_timeout"]["default"] == 90


def load(name):
    return json.load(open(os.path.join(ROOT, name), encoding="utf-8"))


def test_node_json_font_option():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    assert opts["font"]["type"] == "font"
    assert opts["font"]["default"] == "DejaVuSans.ttf"


def test_node_json_permissions_and_optional():
    node = load("node.json")
    assert "gpio" not in node["permissions"]
    assert set(node["permissions"]) == {"input", "network"}
    assert ".*(html|js)$" in node["optional"]
    assert "^(dev|docs|tests|tools|modeles)/" in node["optional"]


def test_grid_labels():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    assert opts["grid_cols"]["title"] == "Colonnes de la grille d'offres"
    assert opts["grid_rows"]["title"] == "Lignes de la grille d'offres"


def test_package_desc():
    assert load("package.json")["desc"] == (
        u"Borne tactile catalogue des produits d'occasion du SAV "
        u"(basée sur le Touch Player d'info-beamer)")


def test_control_ui_declared_and_present():
    meta = json.load(open(os.path.join(ROOT, "node.json"), encoding="utf-8"))
    assert meta["control_ui"] == "control.html"
    assert os.path.exists(os.path.join(ROOT, "control.html"))


def test_new_category_options():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    assert opts["new_category"]["type"] == "boolean" and opts["new_category"]["default"] is True
    assert opts["new_category_name"]["default"] == "NOUVEAUTÉS"


def test_banner_background_option():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    assert opts["banner_background"]["default"] == "transparent"
    assert [v for v, _ in opts["banner_background"]["options"]] == ["transparent", "dark"]


def test_header_title_option():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    assert opts["header_title"]["type"] == "string"
    assert opts["header_title"]["default"] == "Nos offres d'occasion"


def test_new_badge_and_summary_placement_options():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    assert opts["new_badge_text"]["type"] == "string"
    assert opts["new_badge_text"]["default"] == "Nouveau"
    assert opts["summary_specials_bottom"]["type"] == "boolean"
    assert opts["summary_specials_bottom"]["default"] is True


def test_tile_name_and_count_options_per_category():
    opts = {o["name"]: o for o in load("node.json")["options"]}
    # plus de reglage global : par categorie, et pour NOUVEAUTES dans les reglages
    assert "tile_show_name" not in opts and "tile_show_count" not in opts
    items = {i["name"]: i for i in opts["categories"]["items"]}
    for key in ("show_name", "show_count"):
        assert items[key]["type"] == "boolean" and items[key]["default"] is True
    for key in ("new_category_show_name", "new_category_show_count"):
        assert opts[key]["type"] == "boolean" and opts[key]["default"] is True
