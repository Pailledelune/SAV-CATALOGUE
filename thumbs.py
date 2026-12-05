"""Generation des vignettes (Pillow) pour la borne."""
from __future__ import print_function

import os
import sys

THUMB_SIZE = (640, 480)
IMAGE_EXTS = (".jpg", ".jpeg", ".png")


def _log(msg):
    try:
        sys.stderr.write("[thumbs] %s\n" % (msg,))
    except Exception:
        # Python 2 : un nom non ASCII ne doit jamais interrompre la passe
        sys.stderr.write("[thumbs] %r\n" % (msg,))


def _err(e):
    try:
        return "%s" % (e,)
    except Exception:
        return repr(e)


def _asset_name(res):
    if isinstance(res, dict):
        return res.get("asset_name") or ""
    return ""


def collect_assets(cfg):
    """Images dont la borne affiche une vignette : offres des categories
    "offers" (pas les pages d'informations) et tuiles de categorie."""
    info = set(c.get("id") for c in cfg.get("categories") or []
               if isinstance(c, dict) and c.get("kind") == "info")
    names = []
    for key, field in (("offers", "asset"), ("categories", "tile")):
        for item in cfg.get(key) or []:
            if not isinstance(item, dict):
                continue
            if key == "offers" and item.get("category") in info:
                continue
            name = _asset_name(item.get(field))
            if name and name.lower().endswith(IMAGE_EXTS) and name not in names:
                names.append(name)
    return names


def thumb_name(asset_name):
    return "thumb-%s.jpg" % os.path.splitext(asset_name)[0]


def _resample_filter():
    from PIL import Image
    # LANCZOS (Pillow recent) ; ANTIALIAS (ancien PIL, retire de Pillow 10)
    return getattr(Image, "LANCZOS", None) or getattr(Image, "ANTIALIAS", None)


def _make(src, dst):
    from PIL import Image

    tmp = dst + ".tmp"
    img = Image.open(src)
    if img.format == "JPEG":
        # decodage JPEG reduit directement a une taille proche : bien plus rapide
        img.draft("RGB", THUMB_SIZE)
    img.load()
    resample = _resample_filter()
    if resample is None:
        img.thumbnail(THUMB_SIZE)
    else:
        img.thumbnail(THUMB_SIZE, resample)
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


def sync(node_dir, asset_names, on_progress=None):
    """Genere les vignettes manquantes ou perimees et renvoie la table
    image -> vignette. on_progress(table) est appele avec la table partielle
    avant la premiere generation puis apres chaque nouvelle vignette, pour
    que la borne en profite sans attendre la fin de la passe."""
    mapping = {}
    pending = []
    for name in asset_names:
        if not name.lower().endswith(IMAGE_EXTS):
            continue
        src = os.path.join(node_dir, name)
        tname = thumb_name(name)
        dst = os.path.join(node_dir, tname)
        try:
            if (os.path.exists(dst)
                    and os.path.getmtime(dst) >= os.path.getmtime(src)):
                mapping[name] = tname
            else:
                pending.append(name)
        except Exception as e:
            _log("ignore %r: %s" % (name, _err(e)))
    if pending and on_progress:
        on_progress(dict(mapping))
    for name in pending:
        tname = thumb_name(name)
        try:
            _make(os.path.join(node_dir, name), os.path.join(node_dir, tname))
        except Exception as e:
            _log("ignore %r: %s" % (name, _err(e)))
            continue
        mapping[name] = tname
        if on_progress:
            on_progress(dict(mapping))
    wanted = set(mapping.values())
    for f in os.listdir(node_dir):
        if f.startswith("thumb-") and f.endswith(".jpg") and f not in wanted:
            try:
                os.remove(os.path.join(node_dir, f))
            except OSError as e:
                _log("suppression %r: %s" % (f, _err(e)))
    return mapping
