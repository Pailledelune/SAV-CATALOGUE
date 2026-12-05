def test_allocate_first(js):
    r = js.call("allocateCode", {}, "TV")
    assert r["code"] == "TV001" and r["counters"] == {"TV": 1}


def test_allocate_never_reuses(js):
    assert js.call("allocateCode", {"TV": 7}, "TV")["code"] == "TV008"


def test_allocate_past_999(js):
    assert js.call("allocateCode", {"TV": 999}, "TV")["code"] == "TV1000"


def test_prefix_format(js):
    for bad in ["T", "TELEV", "tv", "T1", ""]:
        assert js.call("validatePrefix", bad, [], {}, None) is not None
    assert js.call("validatePrefix", "HIFI", [], {}, None) is None


def test_prefix_unique(js):
    cats = [{"id": "a", "kind": "offers", "prefix": "TV"}]
    assert js.call("validatePrefix", "TV", cats, {}, None) is not None
    assert js.call("validatePrefix", "TV", cats, {}, "a") is None


def test_recreated_prefix_continues(js):
    # catégorie TV supprimée, compteur conservé
    assert js.call("allocateCode", {"TV": 12}, "TV")["code"] == "TV013"


def test_prefix_locked(js):
    assert js.call("isPrefixLocked", "TV", {"TV": 1}) is True
    assert js.call("isPrefixLocked", "TV", {}) is False


def test_delete_category_with_offers_refused(js):
    msg = js.call("canDeleteCategory", {"id": "a"}, [{"category": "a"}, {"category": "a"}])
    assert "2" in msg
    assert "supprimez-les d'abord" in msg and "déplacez" not in msg
    assert js.call("canDeleteCategory", {"id": "a"}, [{"category": "b"}]) is None


def test_filter_by_category_and_code(js):
    offers = [{"category": "a", "code": "TV001"}, {"category": "a", "code": "TV002"},
              {"category": "b", "code": "HIFI001"}]
    r = js.call("filterOffers", offers, {"category": "a", "query": "tv00"})
    assert [o["code"] for o in r] == ["TV002", "TV001"]


def test_filter_no_digits_sorted_last_stable(js):
    offers = [{"category": "i", "code": ""}, {"category": "a", "code": "TV001"},
              {"category": "i", "code": "", "n": 2}, {"category": "a", "code": "TV010"}]
    r = js.call("filterOffers", offers, {"category": None, "query": ""})
    assert [o["code"] for o in r] == ["TV010", "TV001", "", ""]
    assert r[3].get("n") == 2


def test_validate_prefix_ignores_info_categories(js):
    cats = [{"id": "i", "kind": "info"}]
    assert js.call("validatePrefix", "TV", cats, {}, None) is None


def test_today_iso(js):
    r = js.ctx.eval("todayISO(new Date(2026, 0, 5))")
    assert r == "2026-01-05"


def test_validate_hours(js):
    assert js.call("validateHours", "08:30", "19:30") is None
    assert "fermeture" in js.call("validateHours", "19:30", "08:30")
    assert js.call("validateHours", "10:00", "10:00") is not None
