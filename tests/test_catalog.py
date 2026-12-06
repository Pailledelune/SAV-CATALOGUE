from helpers import lua_table, py

OK = {"valid": True, "today": "2026-12-05"}


def cat(cid, name="Cat", kind="offers", **kw):
    d = {"id": cid, "name": name, "kind": kind, "prefix": "", "tile": "t-" + cid}
    d.update(kw)
    return d


def offer(oid, category="c1", code="TV001", **kw):
    d = {"id": oid, "category": category, "code": code, "asset": "a-" + oid,
         "added": "2026-01-01", "ends": ""}
    d.update(kw)
    return d


def build(lua, cats, offers, clock=OK, **extra):
    cfg = {"categories": cats, "offers": offers}
    cfg.update(extra)
    mod = lua.execute('return require "catalog"')
    return py(mod.build(lua_table(lua, cfg), lua_table(lua, clock)))


def ids(lst):
    return [o["id"] for o in lst]


def test_date_ordinal(lua):
    mod = lua.execute('return require "catalog"')
    assert mod.date_ordinal("1970-01-01") == 0
    assert mod.date_ordinal("2026-12-05") == 20792
    assert mod.date_ordinal("x") is None


def test_expired_hidden(lua):
    offers = [offer("a", ends="2026-12-05"), offer("b", code="TV002", ends="2026-12-06"),
              offer("c", code="TV003", ends="")]
    m = build(lua, [cat("c1")], offers)
    assert sorted(ids(m["by_category"]["c1"])) == ["b", "c"]
    assert "a" not in m["offer_by_id"]


def test_is_new(lua):
    offers = [offer("a", added="2026-11-29"), offer("b", code="TV002", added="2026-11-28")]
    m = build(lua, [cat("c1")], offers, new_days=7)
    assert m["offer_by_id"]["a"]["is_new"] is True
    assert m["offer_by_id"]["b"]["is_new"] is False


def test_invalid_clock_shows_expired_without_badge(lua):
    offers = [offer("a", added="2026-12-05", ends="2020-01-01")]
    m = build(lua, [cat("c1")], offers, clock={"valid": False, "today": "2026-12-05"})
    assert ids(m["by_category"]["c1"]) == ["a"]
    assert m["offer_by_id"]["a"]["is_new"] is False


def test_empty_category_hidden(lua):
    m = build(lua, [cat("c1"), cat("c2")], [offer("a", "c1"), offer("b", "c2", ends="2026-01-01")])
    assert [s["id"] for s in m["summary"]] == ["c1"]


def test_summary_count(lua):
    offers = [offer("a", code="TV001"), offer("b", code="TV002"), offer("c", code="TV003", ends="2026-01-01")]
    m = build(lua, [cat("c1", "TV")], offers)
    assert m["summary"] == [{"id": "c1", "name": "TV", "tile": "t-c1", "count": 2, "kind": "offers",
                             "show_name": True, "show_count": True}]


def test_info_not_in_summary(lua):
    cats = [cat("c1"), cat("i1", kind="info")]
    offers = [offer("a", "c1"), offer("p1", "i1", code=""), offer("p2", "i1", code="")]
    m = build(lua, cats, offers)
    assert [s["id"] for s in m["summary"]] == ["c1"]
    assert ids(m["info_pages"]) == ["p1", "p2"]
    assert ids(m["idle_offers"]) == ["a"]


def test_in_idle_flag(lua):
    cats = [cat("c1", in_idle=False), cat("c2")]
    m = build(lua, cats, [offer("a", "c1"), offer("b", "c2", code="TV002")])
    assert ids(m["idle_offers"]) == ["b"]
    assert ids(m["by_category"]["c1"]) == ["a"]


def test_sorted_newest_first(lua):
    offers = [offer("t1", code="TV001"), offer("t2", code="TV002"),
              offer("t9", code="TV009"), offer("t10", code="TV010")]
    m = build(lua, [cat("c1")], offers)
    assert ids(m["by_category"]["c1"]) == ["t10", "t9", "t2", "t1"]


def test_offer_of_unknown_category_ignored(lua):
    m = build(lua, [cat("c1")], [offer("a", "c1"), offer("z", "nope")])
    assert "z" not in m["offer_by_id"]
    assert ids(m["idle_offers"]) == ["a"]
    assert "nope" not in m["by_category"]


NEW = "__nouveautes__"


def test_new_category_first_on_summary_with_recent_offers(lua):
    offers = [offer("a", "c1", "TV001", added="2026-12-01"),
              offer("b", "c2", "HIFI001", added="2026-12-04"),
              offer("c", "c1", "TV002", added="2026-10-01")]
    m = build(lua, [cat("c1"), cat("c2")], offers, new_days=7)
    first = m["summary"][0]
    assert first["id"] == NEW and first["name"] == "NOUVEAUTÉS" and first["count"] == 2
    assert first["auto"] is True
    # plus recente d'abord, et toujours presente dans sa propre categorie
    assert ids(m["by_category"][NEW]) == ["b", "a"]
    assert ids(m["by_category"]["c1"]) == ["c", "a"]
    assert [s["id"] for s in m["summary"]][1:] == ["c1", "c2"]


def test_new_category_custom_name_and_disabled(lua):
    offers = [offer("a", added="2026-12-05")]
    m = build(lua, [cat("c1")], offers, new_category_name="Arrivages")
    assert m["summary"][0]["name"] == "Arrivages"
    m = build(lua, [cat("c1")], offers, new_category=False)
    assert [s["id"] for s in m["summary"]] == ["c1"]
    assert NEW not in m["by_category"]


def test_new_category_hidden_when_empty_or_no_clock(lua):
    offers = [offer("a", added="2026-01-01")]
    m = build(lua, [cat("c1")], offers)
    assert [s["id"] for s in m["summary"]] == ["c1"]
    m = build(lua, [cat("c1")], [offer("a", added="2026-12-05")],
              clock={"valid": False, "today": "2026-12-05"})
    assert [s["id"] for s in m["summary"]] == ["c1"]


def test_new_category_ignores_info_pages_and_zero_days(lua):
    cats = [cat("c1"), cat("i", kind="info")]
    offers = [offer("a", "c1", added="2026-12-05"), offer("p", "i", code="", added="2026-12-05")]
    m = build(lua, cats, offers)
    assert ids(m["by_category"][NEW]) == ["a"]
    m = build(lua, cats, offers, new_days=0)
    assert NEW not in m["by_category"]


def test_info_category_on_summary_when_checked(lua):
    cats = [cat("c1"), cat("i", name="Infos SAV", kind="info", on_summary=True),
            cat("j", name="Cachee", kind="info", on_summary=False)]
    offers = [offer("a", "c1"), offer("p1", "i", code=""), offer("p2", "i", code=""),
              offer("q", "j", code="")]
    m = build(lua, cats, offers)
    assert [(s["id"], s.get("kind")) for s in m["summary"]] == [("c1", "offers"), ("i", "info")]
    assert m["summary"][1]["count"] == 2
    assert ids(m["info_by_category"]["i"]) == ["p1", "p2"]
    assert "i" not in m["by_category"]


def test_summary_split_regular_and_specials(lua):
    cats = [cat("c1"), cat("i", kind="info", on_summary=True), cat("c2")]
    offers = [offer("a", "c1", added="2026-12-05"), offer("b", "c2"),
              offer("p", "i", code="")]
    m = build(lua, cats, offers)
    assert [s["id"] for s in m["summary_regular"]] == ["c1", "c2"]
    assert [s["id"] for s in m["summary_special"]] == [NEW, "i"]
    m = build(lua, cats, offers, summary_specials_bottom=False)
    assert [s["id"] for s in m["summary_regular"]] == [NEW, "c1", "i", "c2"]
    assert m.get("summary_special", {}) in ({}, [])


def test_summary_entries_carry_label_options(lua):
    cats = [cat("c1", show_name=False), cat("c2", show_count=False), cat("c3")]
    offers = [offer("a", "c1", added="2026-12-05"), offer("b", "c2"), offer("c", "c3")]
    m = build(lua, cats, offers, new_category_show_name=False)
    e = {s["id"]: (s["show_name"], s["show_count"]) for s in m["summary"]}
    assert e["c1"] == (False, True) and e["c2"] == (True, False) and e["c3"] == (True, True)
    assert e[NEW] == (False, True)
