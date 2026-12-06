# -*- coding: utf-8 -*-
"""Genere les modeles d'affichettes (PNG) pour le personnel SAV.

Usage : python tools/make_templates.py [dossier_de_sortie]   (defaut : modeles/)
"""
from __future__ import print_function, unicode_literals

import os
import sys

from PIL import Image, ImageDraw, ImageFont

MARGIN = 40
ZONE_FILL = (225, 225, 225)
ZONE_LINE = (150, 150, 150)
TEXT = (70, 70, 70)
FRAME = (120, 120, 120)

FONT_CANDIDATES = ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")


def _font(size):
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except (IOError, OSError):
            continue
    return ImageFont.load_default()


def _zone(draw, box, label, size=36, hatched=False):
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=ZONE_FILL, outline=ZONE_LINE, width=2)
    if hatched:
        for x in range(x0 - (y1 - y0), x1, 16):
            ax, ay, bx, by = x, y1, x + (y1 - y0), y0
            # decoupe la diagonale aux bords de la zone
            if ax < x0:
                ay -= x0 - ax
                ax = x0
            if bx > x1:
                by += bx - x1
                bx = x1
            draw.line((ax, ay, bx, by), fill=ZONE_LINE, width=1)
    font = _font(size)
    lines = label.split("\n")
    sizes = [_text_size(draw, ln, font) for ln in lines]
    lh = max(sz[1] for sz in sizes) + 6
    total = lh * len(lines)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    top = cy - total // 2
    for i, ln in enumerate(lines):
        w = sizes[i][0]
        if hatched:
            draw.rectangle((cx - w // 2 - 4, top + i * lh - 1,
                            cx + w // 2 + 4, top + i * lh + lh - 3),
                           fill=(255, 255, 255))
        draw.text((cx - w // 2, top + i * lh), ln, fill=TEXT, font=font)


def _text_size(draw, label, font):
    l, t, r, b = draw.textbbox((0, 0), label, font=font)
    return r - l, b - t


def _base(size):
    img = Image.new("RGB", size, (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle((MARGIN, MARGIN, size[0] - MARGIN, size[1] - MARGIN),
                   outline=FRAME, width=3)
    return img, draw


def make_offer(path):
    w, h = 1440, 1080
    img, draw = _base((w, h))
    m = MARGIN
    # zones reservees (en haut)
    _zone(draw, (m, m, m + 220, m + 90), "Réservé au badge\nNouveau", 22,
          hatched=True)
    _zone(draw, (w - m - 260, m, w - m, m + 90),
          "Réservé au code\n(ajouté par la borne)", 22, hatched=True)
    # photo, prix, description
    _zone(draw, (m + 20, m + 110, w - m - 20, 640), "Photo du produit", 44)
    _zone(draw, (m + 20, 660, w - m - 20, 800), "Prix", 60)
    _zone(draw, (m + 20, 820, w - m - 20, h - m - 20),
          "Description / état / garantie", 40)
    img.save(path)


def make_info(path):
    w, h = 1920, 980
    img, draw = _base((w, h))
    m = MARGIN
    _zone(draw, (m + 20, m + 20, w - m - 20, 190), "Titre", 56)
    _zone(draw, (m + 20, 210, 1000, h - m - 20), "Visuel", 48)
    _zone(draw, (1020, 210, w - m - 20, h - m - 20), "Texte", 48)
    img.save(path)


def make_tile(path):
    # tuile du sommaire 260x197 affichee, gabarit au double pour la nettete ;
    # les 88 px du bas (44 a l'ecran) sont couverts par la bande du nom.
    w, h = 520, 394
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    _zone(draw, (0, 0, w - 1, h - 89), "Visuel de la catégorie\n(sujet centré)", 30)
    _zone(draw, (0, h - 88, w - 1, h - 1),
          "Réservé au nom (ajouté par la borne)", 20, hatched=True)
    img.save(path)


def make_tile_full(path):
    # tuile sans nom ni quantite (reglage du sommaire) : toute l'image est visible
    w, h = 520, 394
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    _zone(draw, (0, 0, w - 1, h - 1), "Visuel de la catégorie\n(image entière visible)", 30)
    img.save(path)


def make_templates(output_dir):
    if not os.path.isdir(output_dir):
        os.makedirs(output_dir)
    offer = os.path.join(output_dir, "offre-1440x1080.png")
    info = os.path.join(output_dir, "info-1920x980.png")
    make_offer(offer)
    tile = os.path.join(output_dir, "tuile-520x394.png")
    make_info(info)
    full = os.path.join(output_dir, "tuile-pleine-520x394.png")
    make_tile(tile)
    make_tile_full(full)
    return offer, info, tile, full


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "modeles"
    for p in make_templates(target):
        print(p)
