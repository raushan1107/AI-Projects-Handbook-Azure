"""
make_sample_images.py - draws four simple "product photos" with printed labels.

Run with:  python make_sample_images.py
Real product photos are copyrighted, so we generate our own. You can (and
should) also try photos of real products from your own kitchen.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "sample_images"
OUT.mkdir(exist_ok=True)


def font(size: int):
    for name in ["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def centred(draw, y, text, size, fill, cx=450):
    f = font(size)
    w = draw.textlength(text, font=f)
    draw.text((cx - w / 2, y), text, font=f, fill=fill)


def background(colour="#efe9df"):
    img = Image.new("RGB", (900, 900), colour)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 700, 900, 900], fill="#d8cdbb")  # a shelf
    return img, d


# 1. Glass storage jar with a printed label
img, d = background()
d.rounded_rectangle([270, 170, 630, 700], radius=40, fill="#cfe3e8", outline="#8fb3bd", width=6)
d.rounded_rectangle([290, 110, 610, 180], radius=18, fill="#b5895a", outline="#8a6440", width=4)
for y in range(560, 690, 14):
    d.ellipse([310 + (y % 5) * 30, y, 340 + (y % 5) * 30, y + 12], fill="#e2b84a")
d.rectangle([300, 300, 600, 500], fill="#fffdf7", outline="#555", width=3)
centred(d, 318, "ShopNest", 40, "#1767b1")
centred(d, 372, "Airtight Glass Jar", 30, "#222")
centred(d, 412, "750 ml  |  Borosilicate", 24, "#444")
centred(d, 452, "Bamboo lid", 24, "#444")
img.save(OUT / "glass-jar.png")

# 2. Box of microfibre cloths
img, d = background("#e6ecf2")
d.polygon([(220, 260), (640, 260), (700, 220), (280, 220)], fill="#2f8f6f")
d.rectangle([220, 260, 640, 700], fill="#3aa57f", outline="#1f6b52", width=5)
d.polygon([(640, 260), (700, 220), (700, 660), (640, 700)], fill="#2a7d61")
d.rectangle([250, 300, 610, 520], fill="#ffffff")
centred(d, 315, "MICROFIBRE", 42, "#1f6b52", cx=430)
centred(d, 368, "Cleaning Cloths", 34, "#222", cx=430)
centred(d, 420, "Pack of 8  -  40 x 40 cm", 26, "#444", cx=430)
centred(d, 465, "Lint-free  -  Washable", 24, "#444", cx=430)
centred(d, 580, "SN-1006", 30, "#ffffff", cx=430)
img.save(OUT / "microfibre-cloths.png")

# 3. Copper bottle with a hanging tag
img, d = background("#f3ece4")
d.rounded_rectangle([380, 240, 520, 700], radius=50, fill="#c06a35", outline="#8e4a22", width=5)
d.rectangle([410, 170, 490, 250], fill="#b45f2e", outline="#8e4a22", width=4)
for y in range(300, 680, 40):
    d.arc([390, y, 510, y + 40], 200, 340, fill="#d98652", width=4)
d.line([(490, 200), (600, 330)], fill="#555", width=3)
d.rounded_rectangle([560, 320, 780, 470], radius=12, fill="#fff8e7", outline="#555", width=3)
centred(d, 335, "Pure Copper", 28, "#8e4a22", cx=670)
centred(d, 375, "Water Bottle", 26, "#222", cx=670)
centred(d, 415, "1 litre", 26, "#444", cx=670)
img.save(OUT / "copper-bottle.png")

# 4. Cast iron tawa with no text at all (OCR should find nothing)
img, d = background("#ece8e1")
d.ellipse([200, 330, 640, 600], fill="#2b2b2b", outline="#111", width=8)
d.ellipse([240, 360, 600, 570], fill="#3a3a3a")
d.rounded_rectangle([620, 440, 860, 490], radius=20, fill="#222")
img.save(OUT / "cast-iron-tawa.png")

print(f"Saved 4 images to {OUT}")
