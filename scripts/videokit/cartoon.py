"""Satu adegan kartun: latar + maskot + papan + teks 1-2 kata, dengan gerak kamera."""
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from . import art
from .style import font
from .timing import at_fraction

MOVES = [(1.00, 1.10, 0, 0), (1.10, 1.00, 0, 0), (1.10, 1.10, -1, 1), (1.02, 1.14, 0, -0.6), (1.10, 1.10, 1, -1)]


def captions(scene, speech, start, end, per):
    """[(detik_relatif, teks)] berisi 1-`per` kata per tampilan."""
    words = [w.replace("*", "") for w in scene.spoken_text.split()]
    words = [w for w in words if w]
    chunks = []
    for w in words:
        last = chunks[-1] if chunks else None
        if last and len(last) < per and len(" ".join(last + [w])) <= 12 and not re.search(r"[.,!?;:]$", last[-1]):
            last.append(w)
        else:
            chunks.append([w])
    total = sum(len(" ".join(c)) for c in chunks) or 1
    out, done = [], 0
    for c in chunks:
        out.append((max(0.0, at_fraction(speech, start, end, done / total) - start), " ".join(c)))
        done += len(" ".join(c))
    return out


def _picture(base, name):
    path = Path(base) / name
    if not path.is_file():
        raise ValueError(f"Gambar tidak ditemukan: {path}")
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def _fit_font(style, text, size, width):
    while size > 24 and font(style, "caption", size).getlength(text) > width:
        size = int(size * 0.92)
    return font(style, "caption", size), size


def _board(scene, style, base, k):
    """Papan di atas maskot: judul, angka, daftar, atau gambar. Mengembalikan [(detik_urutan, sprite, y)]."""
    W, H = style["width"], style["height"]
    wide = int(min(W * 0.86, 940 * k))

    def card(text, size, fill, ink):
        f, size = _fit_font(style, text, size, wide - 60 * k)
        img = Image.new("RGBA", (int(f.getlength(text) + 70 * k), int(size * 1.55)))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), int(28 * k), fill=fill,
                            outline=art.INK, width=max(2, int(7 * k)))
        d.text((img.width / 2, img.height / 2), text, font=f, fill=ink, anchor="mm")
        return img

    top = int(H * 0.09)
    plain = scene.text.replace("*", "")
    if scene.kind == "number":
        return [(0, card(scene.value, int(170 * k), "#FFF4DE", "#E4572E"), top)]
    if scene.kind == "title":
        words, lines = plain.split(), [""]
        for w in words:
            if lines[-1] and len(lines[-1]) + len(w) > 15:
                lines.append("")
            lines[-1] = f"{lines[-1]} {w}".strip()
        return [(0, card(line, int(96 * k), "#FFD23F", art.INK), top + int(i * 160 * k)) for i, line in enumerate(lines)]
    if scene.kind == "list":
        return [(i + 1, card(item.replace("*", ""), int(64 * k), "#FFF4DE", art.INK), top + int(i * 132 * k))
                for i, item in enumerate(scene.items)]
    if scene.kind == "image":
        photo = ImageOps.contain(_picture(base, scene.value), (wide, int(H * 0.30)), Image.LANCZOS)
        edge = max(4, int(16 * k))
        return [(0, ImageOps.expand(photo, edge, "#FFF4DE").convert("RGBA"), top)]
    return []


class Shot:
    def __init__(self, index, scene, style, speech, start, end, base):
        self.style, self.speech, self.start, self.length = style, speech, start, end - start
        self.index, self.scene = index, scene
        W, H = style["width"], style["height"]
        self.k = min(W, H) / 1080
        if scene.backdrop in art.BACKGROUNDS:
            self.bg = art.background(scene.backdrop, W, H)
        else:
            self.bg = art.vignette(ImageOps.fit(_picture(base, scene.backdrop), (W, H), Image.LANCZOS), 0.3)
        self.words = captions(scene, speech, start, end, style["words_per_caption"])
        self.board = _board(scene, style, base, self.k)
        side = (0.5, 0.32, 0.68)[index % 3] if not self.board else 0.5
        wide_frame = W > H
        self.height = int(H * ((0.50 if self.board else 0.62) if wide_frame else 0.41 if self.board else (0.50, 0.46, 0.54)[index % 3]))
        self.cx, self.feet = int(W * side), int(H * (0.95 if wide_frame else 0.82))
        self.item_times = []
        if scene.kind == "list":
            spoken = max(len(scene.spoken), 1)
            done = len(scene.text.replace("*", ""))
            for item in scene.items:
                self.item_times.append(at_fraction(speech, start, end, min(done / spoken, 0.92)) - start)
                done += len(item.replace("*", "")) + 1

    def __call__(self, t):
        style, k = self.style, self.k
        W, H = style["width"], style["height"]
        z0, z1, pan0, pan1 = MOVES[self.index % len(MOVES)]
        p = min(t / self.length, 1)
        p = p * p * (3 - 2 * p)
        zoom = z0 + (z1 - z0) * p
        cw, ch = W / zoom, H / zoom
        left = (W - cw) * (0.5 + 0.5 * (pan0 + (pan1 - pan0) * p))
        top = (H - ch) * 0.6
        img = self.bg.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))

        now = self.start + t
        talking = any(a <= now < b for a, b in self.speech)
        mouth = (1, 2, 1, 0)[int(now * 11) % 4] if talking else 0
        blink = (now % 3.3) < 0.12
        enter = min(t / 0.35, 1)
        bounce = 1 + 2.2 * (enter - 1) ** 3 + 1.2 * (enter - 1) ** 2
        height = int(self.height * (0.9 + 0.1 * zoom))
        robot = art.mascot(self.scene.face, self.scene.pose, mouth, blink, height)
        x = int(self.cx - robot.width / 2)
        y = int(self.feet - height * 0.96 + math.sin(now * 2.4) * 7 * k + (1 - bounce) * 60 * k)
        shade = art.shadow(int(robot.width * 0.9), int(60 * k))
        img.paste(shade, (int(self.cx - shade.width / 2), int(self.feet - shade.height / 2)), shade)
        img.paste(robot, (x, y), robot)

        for order, sprite, by in self.board:
            at = self.item_times[order - 1] if order else 0.0
            if t >= at:
                self._pop(img, sprite, W // 2, by + sprite.height // 2, min((t - at) / 0.25, 1))

        current = next(((at, w) for at, w in reversed(self.words) if at <= t), None)
        if current:
            at, word = current
            f, size = _fit_font(style, word, int(style["size_caption"] * k), W * 0.9)
            stroke = max(3, int(size * 0.11))
            label = Image.new("RGBA", (int(f.getlength(word)) + stroke * 4, int(size * 1.7)))
            ImageDraw.Draw(label).text((label.width / 2, label.height / 2), word, font=f, anchor="mm",
                                       fill="#FFFFFF", stroke_width=stroke, stroke_fill="#000000")
            self._pop(img, label, W // 2, int(H * style["caption_y"]), min((t - at) / 0.12, 1))
        return img

    @staticmethod
    def _pop(img, sprite, cx, cy, p):
        if p < 1:
            s = 0.82 + 0.18 * (1 - (1 - p) ** 3)
            sprite = sprite.resize((max(1, int(sprite.width * s)), max(1, int(sprite.height * s))), Image.BILINEAR)
        img.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)
