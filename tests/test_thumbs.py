import os
import sys
import time

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import thumbs  # noqa: E402


def make(tmp_path, name, size, mode="RGB"):
    p = tmp_path / name
    Image.new(mode, size, (200, 10, 10) if mode == "RGB" else (200, 10, 10, 128)).save(str(p))
    return p


def test_thumbs_created(tmp_path):
    make(tmp_path, "abc.jpg", (1440, 1080))
    m = thumbs.sync(str(tmp_path), ["abc.jpg"])
    assert m == {"abc.jpg": "thumb-abc.jpg"}
    assert Image.open(str(tmp_path / "thumb-abc.jpg")).size == (640, 480)


def test_thumbs_png_rgba(tmp_path):
    make(tmp_path, "abc.png", (800, 600), "RGBA")
    m = thumbs.sync(str(tmp_path), ["abc.png"])
    assert m == {"abc.png": "thumb-abc.jpg"}
    assert Image.open(str(tmp_path / "thumb-abc.jpg")).format == "JPEG"


def test_thumbs_off_ratio(tmp_path):
    make(tmp_path, "w.jpg", (1920, 980))
    thumbs.sync(str(tmp_path), ["w.jpg"])
    w, h = Image.open(str(tmp_path / "thumb-w.jpg")).size
    assert w <= 640 and h <= 480
    assert abs(float(w) / h - 1920.0 / 980) < 0.02


def test_thumbs_skips_unreadable(tmp_path):
    (tmp_path / "bad.jpg").write_text("pas une image")
    m = thumbs.sync(str(tmp_path), ["bad.jpg", "absent.jpg"])
    assert m == {}


def test_thumbs_removes_orphans(tmp_path):
    make(tmp_path, "a.jpg", (100, 100))
    (tmp_path / "thumb-old.jpg").write_bytes(b"x")
    thumbs.sync(str(tmp_path), ["a.jpg"])
    assert not (tmp_path / "thumb-old.jpg").exists()
    assert (tmp_path / "thumb-a.jpg").exists()


def test_thumbs_not_regenerated(tmp_path):
    make(tmp_path, "a.jpg", (1000, 1000))
    thumbs.sync(str(tmp_path), ["a.jpg"])
    t = tmp_path / "thumb-a.jpg"
    old = time.time() + 100
    os.utime(str(t), (old, old))
    before = os.path.getmtime(str(t))
    thumbs.sync(str(tmp_path), ["a.jpg"])
    assert os.path.getmtime(str(t)) == before


def test_thumbs_resample_filter_available():
    from PIL import Image as I
    assert thumbs._resample_filter() in (getattr(I, "LANCZOS", None), getattr(I, "ANTIALIAS", None))
    assert thumbs._resample_filter() is not None


def test_thumbs_progress_callback(tmp_path):
    make(tmp_path, "a.jpg", (800, 600))
    make(tmp_path, "b.jpg", (800, 600))
    make(tmp_path, "c.jpg", (800, 600))
    thumbs.sync(str(tmp_path), ["a.jpg"])  # a : vignette deja a jour
    calls = []
    m = thumbs.sync(str(tmp_path), ["a.jpg", "b.jpg", "c.jpg"], lambda mp: calls.append(dict(mp)))
    assert m == {"a.jpg": "thumb-a.jpg", "b.jpg": "thumb-b.jpg", "c.jpg": "thumb-c.jpg"}
    # vignettes existantes publiees d'abord, puis apres chaque nouvelle vignette
    assert calls == [
        {"a.jpg": "thumb-a.jpg"},
        {"a.jpg": "thumb-a.jpg", "b.jpg": "thumb-b.jpg"},
        {"a.jpg": "thumb-a.jpg", "b.jpg": "thumb-b.jpg", "c.jpg": "thumb-c.jpg"},
    ]


def test_thumbs_no_callback_when_up_to_date(tmp_path):
    make(tmp_path, "a.jpg", (800, 600))
    thumbs.sync(str(tmp_path), ["a.jpg"])
    calls = []
    thumbs.sync(str(tmp_path), ["a.jpg"], calls.append)
    assert calls == []


def test_thumbs_non_ascii_name_logged(tmp_path, capsys):
    name = u"t\u00e9l\u00e9.jpg"
    (tmp_path / name).write_text("pas une image")
    m = thumbs.sync(str(tmp_path), [name, "absent.jpg"])
    assert m == {}
    assert "ignore" in capsys.readouterr().err


def test_collect_assets_skips_info_offers():
    cfg = {
        "categories": [
            {"id": "tv", "kind": "offers", "tile": {"asset_name": "tile.png"}},
            {"id": "inf", "kind": "info", "tile": {"asset_name": "fallback.jpg"}},
        ],
        "offers": [
            {"category": "tv", "asset": {"asset_name": "a.jpg"}},
            {"category": "inf", "asset": {"asset_name": "info.png"}},
            {"category": "tv", "asset": {"asset_name": "a.jpg"}},
            {"category": "tv", "asset": {"asset_name": "video.mp4"}},
        ],
    }
    assert thumbs.collect_assets(cfg) == ["a.jpg", "tile.png", "fallback.jpg"]
