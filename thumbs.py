"""Generation des vignettes (Pillow) pour la borne."""
from __future__ import print_function

import os
import sys

THUMB_SIZE = (640, 480)
IMAGE_EXTS = (".jpg", ".jpeg", ".png")


def _log(msg):
    sys.stderr.write("[thumbs] %s\n" % (msg,))


def thumb_name(asset_name):
    return "thumb-%s.jpg" % os.path.splitext(asset_name)[0]


def _make(src, dst):
    from PIL import Image

    tmp = dst + ".tmp"
    img = Image.open(src)
    img.load()
    img.thumbnail(THUMB_SIZE)
    if img.mode != "RGB":
        img = img.convert("RGB")
    try:
        img.save(tmp, "JPEG", quality=85)
        if os.name == "nt" and os.path.exists(dst):
            os.remove(dst)
        os.rename(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def sync(node_dir, asset_names):
    mapping = {}
    for name in asset_names:
        if not name.lower().endswith(IMAGE_EXTS):
            continue
        src = os.path.join(node_dir, name)
        tname = thumb_name(name)
        dst = os.path.join(node_dir, tname)
        try:
            if (not os.path.exists(dst)
                    or os.path.getmtime(dst) < os.path.getmtime(src)):
                _make(src, dst)
            mapping[name] = tname
        except Exception as e:
            _log("ignore %s: %s" % (name, e))
    wanted = set(mapping.values())
    for f in os.listdir(node_dir):
        if f.startswith("thumb-") and f.endswith(".jpg") and f not in wanted:
            try:
                os.remove(os.path.join(node_dir, f))
            except OSError as e:
                _log("suppression %s: %s" % (f, e))
    return mapping
