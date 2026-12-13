"""Gambar asli: latar ilustrasi dan maskot robot 'Bimo'. Semua digambar dengan kode."""
import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

INK = "#2B2440"


def gradient(w, h, top, bottom):
    g = Image.linear_gradient("L").resize((w, h))
    return Image.composite(Image.new("RGB", (w, h), bottom), Image.new("RGB", (w, h), top), g)


def glow(img, x, y, r, color, strength=0.6):
    layer = Image.new("L", img.size, 0)
    ImageDraw.Draw(layer).ellipse((x - r, y - r, x + r, y + r), fill=int(255 * strength))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55))
    img.paste(Image.new("RGB", img.size, color), (0, 0), layer)


def vignette(img, strength=0.45):
    w, h = img.size
    m = Image.new("L", (w // 8, h // 8), int(255 * strength))
    ImageDraw.Draw(m).ellipse((-w // 40, -h // 60, w // 8 + w // 40, h // 8 + h // 60), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(w // 48)).resize((w, h))
    img.paste(Image.new("RGB", (w, h), "#0B0820"), (0, 0), m)
    return img


def _cloud(d, x, y, s):
    for dx, dy, r in ((0, 0, 60), (70, -30, 80), (150, 0, 65), (75, 15, 75)):
        d.ellipse((x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s), fill="#FFFFFF")


def _room(img, d, W, H, u, rng):
    img.paste(gradient(W, H, "#3E2A4F", "#8A4B4A"))
    floor = int(H * 0.66)
    wx, wy, ww, wh = int(W * 0.56), int(H * 0.14), int(W * 0.32), int(H * 0.22)
    d.rectangle((wx - 16 * u, wy - 16 * u, wx + ww + 16 * u, wy + wh + 16 * u), fill="#5A3428")
    img.paste(gradient(ww, wh, "#4C4A9E", "#FFA65C"), (wx, wy))
    d.ellipse((wx + ww * 0.55, wy + wh * 0.55, wx + ww * 0.83, wy + wh * 0.55 + ww * 0.28), fill="#FFE08A")
    d.line((wx + ww / 2, wy, wx + ww / 2, wy + wh), fill="#5A3428", width=int(10 * u))
    d.line((wx, wy + wh / 2, wx + ww, wy + wh / 2), fill="#5A3428", width=int(10 * u))
    for row in (0.22, 0.34):
        y = H * row
        d.rectangle((W * 0.07, y, W * 0.44, y + 18 * u), fill="#6B3D2E")
        x = W * 0.09
        while x < W * 0.40:
            bw, bh = rng.randint(22, 44) * u, rng.randint(70, 130) * u
            d.rectangle((x, y - bh, x + bw, y), fill=rng.choice(["#E76F51", "#2A9D8F", "#E9C46A", "#8E7DBE"]))
            x += bw + 6 * u
    d.rectangle((0, floor, W, H), fill="#A8673F")
    for i in range(-6, 14):
        d.line((W / 2 + (i - 4) * W * 0.07, floor, W / 2 + (i - 4) * W * 0.22, H), fill="#8D5232", width=int(5 * u))
    d.rectangle((0, floor - 24 * u, W, floor), fill="#5A3428")
    glow(img, W * 0.12, H * 0.45, W * 0.3, "#FFC46B", 0.45)


def _city(img, d, W, H, u, rng):
    img.paste(gradient(W, H, "#3F8FE0", "#CDEBFF"))
    for x, y in ((0.08, 0.13), (0.58, 0.22), (0.80, 0.08)):
        _cloud(d, W * x, H * y, u)
    ground = int(H * 0.66)
    for colors, low, high in ((["#9DB4DE", "#B3C4E8"], 0.34, 0.50), (["#E8856B", "#F2B75C", "#5FB7A5", "#8E7DBE"], 0.46, 0.58)):
        x = -20 * u
        while x < W:
            bw, top = rng.randint(150, 260) * u, H * rng.uniform(low, high)
            d.rectangle((x, top, x + bw - 8 * u, ground), fill=rng.choice(colors))
            for wy in range(int(top + 30 * u), int(ground - 50 * u), int(70 * u)):
                for wx in range(int(x + 24 * u), int(x + bw - 50 * u), int(58 * u)):
                    d.rounded_rectangle((wx, wy, wx + 30 * u, wy + 40 * u), 5 * u, fill="#FFF3C4")
            x += bw
    d.rectangle((0, ground, W, H), fill="#C9C2D6")
    d.rectangle((0, H * 0.73, W, H), fill="#4B4862")
    for i in range(8):
        d.rectangle((i * W * 0.15, H * 0.85, i * W * 0.15 + W * 0.08, H * 0.85 + 18 * u), fill="#FFE08A")


def _nature(img, d, W, H, u, rng):
    img.paste(gradient(W, H, "#52A9E8", "#FFF0C9"))
    glow(img, W * 0.78, H * 0.17, W * 0.2, "#FFF6C2", 0.8)
    d.ellipse((W * 0.71, H * 0.13, W * 0.85, H * 0.13 + W * 0.14), fill="#FFE27A")
    for x, y in ((0.06, 0.20), (0.50, 0.10)):
        _cloud(d, W * x, H * y, u)
    d.ellipse((-W * 0.4, H * 0.45, W * 0.7, H * 0.95), fill="#8FD0A0")
    d.ellipse((W * 0.3, H * 0.50, W * 1.5, H * 1.0), fill="#6CBF86")
    d.rectangle((0, H * 0.66, W, H), fill="#4FA66B")
    for x, y, s in ((0.10, 0.60, 1.3), (0.90, 0.63, 1.1), (0.76, 0.57, 0.7)):
        cx, cy, r = W * x, H * y, 110 * u * s
        d.rectangle((cx - 18 * u * s, cy, cx + 18 * u * s, cy + 190 * u * s), fill="#7A4A33")
        d.ellipse((cx - r, cy - r * 1.3, cx + r, cy + r * 0.6), fill="#2F8F62")
        d.ellipse((cx - r * 0.7, cy - r * 1.6, cx + r * 0.5, cy - r * 0.3), fill="#3BA873")
    for _ in range(70):
        x, y = rng.uniform(0, W), rng.uniform(H * 0.7, H)
        d.line((x, y, x + 8 * u, y - 26 * u), fill="#78C58A", width=int(6 * u))


def _office(img, d, W, H, u, rng):
    img.paste(gradient(W, H, "#D9ECF2", "#A9CEDB"))
    floor = int(H * 0.66)
    d.rectangle((0, 0, W, H * 0.07), fill="#F4F7F8")
    for x in (0.12, 0.44, 0.76):
        d.rounded_rectangle((W * x, H * 0.025, W * (x + 0.16), H * 0.05), 8 * u, fill="#FFFFFF")
    for x in (0.07, 0.62):
        d.rounded_rectangle((W * x, H * 0.14, W * (x + 0.31), H * 0.34), 12 * u, fill="#FFFFFF", outline="#5C7C8A", width=int(8 * u))
    pts = [(W * (0.10 + 0.05 * i), H * y) for i, y in enumerate((0.30, 0.27, 0.28, 0.22, 0.24, 0.18))]
    d.line(pts, fill="#E76F51", width=int(12 * u), joint="curve")
    for row in range(4):
        d.rounded_rectangle((W * 0.66, H * (0.17 + row * 0.04), W * (0.90 - 0.04 * (row % 2)), H * (0.17 + row * 0.04) + 18 * u), 8 * u, fill="#9BB7C4")
    d.rectangle((0, floor, W, H), fill="#6E7F99")
    d.rectangle((0, floor, W, floor + 22 * u), fill="#58677F")
    for x in (0.02, 0.84):
        d.rounded_rectangle((W * x, floor - 130 * u, W * x + 120 * u, floor + 30 * u), 18 * u, fill="#D9825F")
        for dx in (-60, 20, 100):
            d.ellipse((W * x + dx * u - 20 * u, floor - 280 * u + abs(dx) * u, W * x + dx * u + 80 * u, floor - 110 * u), fill="#3E9C6E")


def _night(img, d, W, H, u, rng):
    img.paste(gradient(W, H, "#0B1033", "#33306B"))
    for _ in range(170):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H * 0.6), rng.uniform(1.5, 5) * u
        d.ellipse((x - r, y - r, x + r, y + r), fill="#FFFFFF")
    glow(img, W * 0.22, H * 0.17, W * 0.2, "#8FA6FF", 0.6)
    d.ellipse((W * 0.14, H * 0.12, W * 0.30, H * 0.12 + W * 0.16), fill="#F4F1D0")
    d.ellipse((-W * 0.3, H * 0.60, W * 0.8, H * 1.1), fill="#28245A")
    d.ellipse((W * 0.2, H * 0.63, W * 1.4, H * 1.1), fill="#1D1A45")


BACKGROUNDS = {"ruang": _room, "kota": _city, "alam": _nature, "kantor": _office, "malam": _night}


@lru_cache(maxsize=12)
def background(name, w, h):
    img = Image.new("RGB", (w, h))
    BACKGROUNDS[name](img, ImageDraw.Draw(img), w, h, min(w, h) / 1080, random.Random(name))
    return vignette(img)


FACES = ("biasa", "senang", "kaget", "mikir", "sedih")
POSES = ("diam", "tunjuk", "angkat", "lambai")


@lru_cache(maxsize=256)
def mascot(face, pose, mouth, blink, height):
    """Robot Bimo pada kanvas 600x800, lalu diperkecil ke `height` piksel."""
    ss = 2
    img = Image.new("RGBA", (600 * ss, 800 * ss))
    d = ImageDraw.Draw(img)

    def box(shape, xy, fill, line=10, radius=0, outline=INK):
        xy = [v * ss for v in xy]
        kw = dict(fill=fill, outline=outline if line else None, width=line * ss)
        if shape == "round":
            d.rounded_rectangle(xy, radius * ss, **kw)
        else:
            d.ellipse(xy, **kw)

    def stroke(pts, fill, width):
        pts = [(x * ss, y * ss) for x, y in pts]
        d.line(pts, fill=fill, width=width * ss, joint="curve")
        r = width * ss / 2
        for x, y in (pts[0], pts[-1]):
            d.ellipse((x - r, y - r, x + r, y + r), fill=fill)

    # kaki
    for x in (228, 318):
        box("round", (x, 640, x + 54, 738), "#6F62B5", radius=20)
        box("round", (x - 16, 712, x + 70, 766), "#FF9F45", radius=26)
    # antena, badan, kepala
    stroke([(300, 130), (300, 62)], INK, 14)
    box("oval", (268, 22, 332, 86), "#FF9F45")
    box("round", (188, 440, 412, 670), "#9D8DF1", radius=78)
    box("round", (248, 500, 352, 590), "#FFF4DE", radius=24, line=8)
    box("oval", (278, 523, 322, 567), "#4FD1C5", line=7)
    for x in (58, 494):
        box("round", (x, 228, x + 48, 340), "#4FD1C5", radius=22)
    box("round", (86, 118, 514, 450), "#FFF4DE", radius=110)
    box("round", (128, 166, 472, 402), "#201B3A", radius=72, line=8)
    # tangan melayang
    hands = {"diam": ((132, 590), (468, 590)), "tunjuk": ((132, 590), (540, 440)),
             "angkat": ((74, 420), (526, 420)), "lambai": ((132, 590), (530, 370))}[pose]
    for x, y in hands:
        box("oval", (x - 44, y - 44, x + 44, y + 44), "#FFF4DE")
    if pose == "tunjuk":
        box("round", (548, 376, 582, 444), "#FFF4DE", radius=17)
    # wajah di layar
    c = "#6FF7E8"
    for x in (222, 378):
        y = 254
        if blink:
            stroke([(x - 30, y), (x + 30, y)], c, 14)
        elif face == "senang":
            stroke([(x - 32, y + 14), (x, y - 18), (x + 32, y + 14)], c, 16)
        elif face == "kaget":
            box("oval", (x - 40, y - 46, x + 40, y + 34), None, line=14, outline=c)
        elif face == "mikir" and x < 300:
            stroke([(x - 32, y - 6), (x + 32, y - 6)], c, 16)
        else:
            box("oval", (x - 24, y - 38, x + 24, y + 30), c, line=0)
            if face == "sedih":
                side = 1 if x < 300 else -1
                stroke([(x - 36 * side, y - 40), (x + 30 * side, y - 66)], c, 12)
    if mouth:
        h = 24 if mouth == 1 else 46
        box("round", (262, 340 - h // 3, 338, 340 - h // 3 + h), c, radius=h // 2, line=0)
    elif face == "senang":
        stroke([(264, 336), (300, 364), (336, 336)], c, 14)
    elif face == "kaget":
        box("oval", (280, 330, 320, 370), c, line=0)
    elif face == "sedih":
        stroke([(266, 364), (300, 342), (334, 364)], c, 14)
    else:
        stroke([(272, 350), (328, 350)], c, 14)
    return img.resize((round(height * 0.75), height), Image.LANCZOS)


def shadow(w, h):
    img = Image.new("RGBA", (w, h))
    ImageDraw.Draw(img).ellipse((w * 0.1, h * 0.25, w * 0.9, h * 0.75), fill=(10, 6, 30, 110))
    return img.filter(ImageFilter.GaussianBlur(h * 0.12))
