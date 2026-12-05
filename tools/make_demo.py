# -*- coding: utf-8 -*-
"""Genere les images d'offres de demonstration (demo-*.jpg) a la racine du paquet.

Usage : python tools/make_demo.py
Offres : 1440x1080 (4:3). Page info : 1920x980.
Ces images servent uniquement aux essais ; supprimez les offres "demo" du
catalogue avant la mise en service.
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "DejaVuSans.ttf")

OFFERS = [
    ("demo-tv-1.jpg", (25, 60, 120), "TV LED 55\"", ["4K UHD - Smart TV", "Très bon état", "Garantie 6 mois"], "249 €"),
    ("demo-tv-2.jpg", (35, 80, 140), "TV OLED 65\"", ["4K HDR - 120 Hz", "Reconditionnée", "Garantie 6 mois"], "690 €"),
    ("demo-tv-3.jpg", (20, 45, 95), "TV LED 32\"", ["HD Ready - 3 HDMI", "Petite rayure au dos", "Garantie 3 mois"], "89 €"),
    ("demo-hifi-1.jpg", (120, 40, 40), "Barre de son", ["Caisson sans fil", "Bluetooth / HDMI ARC", "Garantie 6 mois"], "129 €"),
    ("demo-hifi-2.jpg", (140, 60, 30), "Enceinte Bluetooth", ["Autonomie 20 h", "Étanche IPX7", "Garantie 3 mois"], "59 €"),
    ("demo-info-1.jpg", (30, 100, 80), "PC portable 15,6\"", ["Core i5 - 16 Go - SSD 512 Go", "Windows 11", "Garantie 6 mois"], "399 €"),
    ("demo-info-2.jpg", (40, 120, 100), "Imprimante jet d'encre", ["Wi-Fi - recto verso", "Cartouches neuves", "Garantie 3 mois"], "49 €"),
    ("demo-gem-1.jpg", (80, 80, 90), "Lave-linge 8 kg", ["1400 tr/min - classe A", "Révisé en atelier", "Garantie 6 mois"], "299 €"),
    ("demo-gem-2.jpg", (95, 95, 110), "Réfrigérateur combiné", ["No Frost - 300 L", "Retour client, comme neuf", "Garantie 6 mois"], "449 €"),
    ("demo-pem-1.jpg", (150, 100, 20), "Robot pâtissier", ["1000 W - bol 5 L", "Complet avec accessoires", "Garantie 3 mois"], "119 €"),
    ("demo-pem-2.jpg", (130, 85, 25), "Aspirateur balai", ["Sans fil - 40 min", "Batterie neuve", "Garantie 3 mois"], "99 €"),
]


def font(size):
    return ImageFont.truetype(FONT, size)


def centered(draw, y, text, f, fill, width):
    w = draw.textbbox((0, 0), text, font=f)[2]
    draw.text(((width - w) // 2, y), text, font=f, fill=fill)


def offer(name, color, title, lines, price):
    W, H = 1440, 1080
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    # bandeau clair en bas pour le prix
    d.rectangle([0, 760, W, H], fill=(245, 245, 245))
    d.text((60, 50), "EXEMPLE - OFFRE DE TEST", font=font(40), fill=(255, 220, 120))
    centered(d, 200, title, font(110), (255, 255, 255), W)
    y = 400
    for line in lines:
        centered(d, y, line, font(60), (230, 230, 230), W)
        y += 95
    centered(d, 820, price, font(170), color, W)
    img.save(os.path.join(ROOT, name), quality=85)


def info_page():
    W, H = 1920, 980
    img = Image.new("RGB", (W, H), (0, 90, 160))
    d = ImageDraw.Draw(img)
    centered(d, 120, "Le SAV vous informe", font(110), (255, 255, 255), W)
    y = 360
    for line in ["Tous nos produits d'occasion sont testés en atelier",
                 "et vendus avec une garantie.",
                 "Notez le code de l'offre (ex. TV001)",
                 "et présentez-le à un vendeur."]:
        centered(d, y, line, font(64), (235, 235, 235), W)
        y += 110
    d.text((60, 40), "EXEMPLE - PAGE DE TEST", font=font(40), fill=(255, 220, 120))
    img.save(os.path.join(ROOT, "demo-infos-sav.jpg"), quality=85)


if __name__ == "__main__":
    for o in OFFERS:
        offer(*o)
    info_page()
    print("ok")
