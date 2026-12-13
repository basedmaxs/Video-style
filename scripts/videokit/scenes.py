"""Menyusun tiap adegan menjadi elemen: sprite, posisi, dan waktu muncul."""
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .style import font
from .timing import at_fraction


@dataclass
class Element:
    draw: object          # fungsi(t) -> sprite RGBA
    x: int
    y: int
    at: float             # detik relatif terhadap awal adegan
    anim: str = "rise"


def _still(sprite):
    return lambda t: sprite


def _words(text):
    """'ini *sangat penting*' -> [('ini', False), ('sangat', True), ('penting', True)]"""
    out, hot = [], False
    for raw in text.split():
        if raw.startswith("*"):
            hot = True
        out.append((raw.replace("*", ""), hot))
        if re.search(r"\*\W*$", raw):
            hot = False
    return [w for w in out if w[0]]


def _wrap(words, f, width):
    space = f.getlength(" ")
    lines, line, used = [], [], 0
    for word, hot in words:
        w = f.getlength(word)
        if line and used + space + w > width:
            lines.append((line, used))
            line, used = [], 0
        used += w + (space if line else 0)
        line.append((word, hot, w))
    if line:
        lines.append((line, used))
    return lines


def _layout(style, text, kind, size, width, height):
    """Perkecil huruf sampai teks muat di kotak width x height."""
    words = _words(text)
    while True:
        f = font(style, kind, size)
        lines = _wrap(words, f, width)
        line_h = int(size * 1.3)
        fits = len(lines) * line_h <= height and all(u <= width for _, u in lines)
        if fits or size <= 20:
            return f, lines, line_h
        size = int(size * 0.92)


def _sprite(word, f, color):
    a, d = f.getmetrics()
    img = Image.new("RGBA", (int(f.getlength(word)) + 8, a + d + 8))
    ImageDraw.Draw(img).text((4, 4), word, font=f, fill=color)
    return img


def _text_block(style, layout, x, y, width, times, align, color=None):
    f, lines, line_h = layout
    out, k = [], 0
    space = f.getlength(" ")
    for row, (line, used) in enumerate(lines):
        cx = x + ((width - used) / 2 if align == "center" else 0)
        for word, hot, w in line:
            fill = style["accent_color"] if hot else (color or style["text_color"])
            out.append(Element(_still(_sprite(word, f, fill)), int(cx) - 4,
                               y + row * line_h - 4, times[k], style["word_anim"]))
            cx += w + space
            k += 1
    return out


def _times(text, speech, start, end, lead=0.0, tail=1.0):
    """Waktu tiap kata, sebanding dengan panjang huruf di porsi bicara."""
    words = [w for w, _ in _words(text)]
    total = sum(len(w) for w in words) or 1
    out, done = [], 0
    for w in words:
        frac = lead + (tail - lead) * done / total
        out.append(max(0.0, at_fraction(speech, start, end, frac) - start))
        done += len(w)
    return out


def _bar(color, width, height, start, seconds=0.5):
    def draw(t):
        p = min(max((t - start) / seconds, 0), 1)
        img = Image.new("RGBA", (width, height))
        w = int(width * (1 - (1 - p) ** 3))
        if w >= height:
            ImageDraw.Draw(img).rounded_rectangle(
                ((width - w) // 2, 0, (width + w) // 2 - 1, height - 1), height // 2, fill=color)
        return img
    return draw


def build(scene, style, speech, start, end, base_dir):
    W, H, M, align = style["width"], style["height"], style["margin"], style["align"]
    inner, safe = W - 2 * M, H - 2 * M
    k = min(W, H) / 1080
    size = lambda key: int(style[key] * k)

    if scene.kind in ("title", "text"):
        title = scene.kind == "title"
        text = scene.text.upper() if title and style["uppercase_title"] else scene.text
        lay = _layout(style, text, "bold", size("size_title" if title else "size_text"), inner, safe * 0.75)
        height = len(lay[1]) * lay[2]
        y = (H - height) // 2
        els = _text_block(style, lay, M, y, inner, _times(text, speech, start, end, tail=0.9), align)
        if title:
            bw = int(240 * k)
            bx = (W - bw) // 2 if align == "center" else M
            els.append(Element(_bar(style["accent_color"], bw, int(14 * k), 0.15),
                               bx, y + height + int(30 * k), 0.15, "none"))
        return els

    if scene.kind == "list":
        els, y = [], M + int(safe * 0.1)
        spoken = max(len(scene.spoken), 1)
        lead = len(scene.text.replace("*", "")) / spoken
        if scene.text:
            lay = _layout(style, scene.text, "bold", size("size_text"), inner, safe * 0.25)
            els += _text_block(style, lay, M, y, inner,
                               _times(scene.text, speech, start, end, tail=lead), "left")
            y += len(lay[1]) * lay[2] + int(60 * k)
        room = (H - M - y) / len(scene.items)
        done = lead * spoken
        indent = int(70 * k)
        for item in scene.items:
            lay = _layout(style, item, "regular", size("size_item"), inner - indent, room * 0.85)
            at = max(0.0, at_fraction(speech, start, end, min(done / spoken, 0.92)) - start)
            dot = Image.new("RGBA", (int(22 * k),) * 2)
            ImageDraw.Draw(dot).ellipse((0, 0, dot.width - 1, dot.height - 1), fill=style["accent_color"])
            els.append(Element(_still(dot), M, y + (lay[2] - dot.height) // 2 - int(8 * k), at, "pop"))
            count = len(_words(item))
            els += _text_block(style, lay, M + indent, y, inner - indent,
                               [at + i * 0.05 for i in range(count)], "left")
            y += len(lay[1]) * lay[2] + int(40 * k)
            done += len(item.replace("*", "")) + 1
        # pusatkan seluruh daftar secara vertikal
        shift = max(0, (H - (y - int(40 * k))) - (M + int(safe * 0.1))) // 2
        for el in els:
            el.y += shift
        return els

    if scene.kind == "number":
        m = re.match(r"(\D*?)(\d[\d.,]*)(.*)", scene.value)
        fsize = size("size_number")
        f = font(style, "bold", fsize)
        while f.getlength(scene.value) > inner and fsize > 40:
            fsize = int(fsize * 0.92)
            f = font(style, "bold", fsize)
        box = (inner, int(fsize * 1.4))

        def draw(t):
            label = scene.value
            # angka bulat dihitung naik; format lain (desimal/ribuan) tampil apa adanya
            if m and m[2].isdigit():
                p = min(t / 0.9, 1)
                label = f"{m[1]}{round(int(m[2]) * (1 - (1 - p) ** 3))}{m[3]}"
            img = Image.new("RGBA", box)
            ImageDraw.Draw(img).text((box[0] / 2, box[1] / 2), label, font=f,
                                     fill=style["accent_color"], anchor="mm")
            return img

        top = int(H * 0.5 - box[1] * 0.8)
        els = [Element(draw, M, top, 0.0, "pop")]
        if scene.text:
            lay = _layout(style, scene.text, "regular", size("size_item"), inner, safe * 0.3)
            times = _times(scene.text, speech, start, end,
                           lead=len(scene.value) / max(len(scene.spoken), 1), tail=0.92)
            els += _text_block(style, lay, M, top + box[1] + int(20 * k), inner, times, "center")
        return els

    # image
    path = Path(base_dir) / scene.value
    if not path.is_file():
        raise ValueError(f"Gambar tidak ditemukan: {path}")
    photo = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    bw, bh = inner, int(safe * (0.65 if scene.text else 0.9))
    big = ImageOps.fit(photo, (int(bw * 1.08), int(bh * 1.08)), Image.LANCZOS)
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), int(36 * k), fill=255)
    length = end - start

    def zoom(t):
        s = 1.08 - 0.08 * min(t / length, 1)
        cw, ch = bw * s, bh * s
        left, top = (big.width - cw) / 2, (big.height - ch) / 2
        frame = big.resize((bw, bh), Image.BILINEAR, box=(left, top, left + cw, top + ch)).convert("RGBA")
        frame.putalpha(mask)
        return frame

    els = [Element(zoom, M, M, 0.0, "fade")]
    if scene.text:
        y = M + bh + int(50 * k)
        lay = _layout(style, scene.text, "bold", size("size_item"), inner, H - M - y)
        els += _text_block(style, lay, M, y, inner,
                           _times(scene.text, speech, start, end, tail=0.9), align)
    return els
