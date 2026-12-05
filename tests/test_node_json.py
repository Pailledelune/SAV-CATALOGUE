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
