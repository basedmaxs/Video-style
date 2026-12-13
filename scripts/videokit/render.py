"""Satu file mp4 per adegan, digabung tanpa encode ulang, lalu diberi suara."""
import math
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

from .cartoon import Shot
from .narration import parse
from .scenes import build
from .timing import duration, plan, speech_from_audio, speech_from_srt


def _background(style):
    W, H = style["width"], style["height"]
    colors = style["background"]
    if isinstance(colors, str):
        return Image.new("RGB", (W, H), colors)
    top, bottom = (ImageColor.getrgb(c) for c in colors)
    column = Image.new("RGB", (1, H))
    for y in range(H):
        column.putpixel((0, y), tuple(round(a + (b - a) * y / (H - 1)) for a, b in zip(top, bottom)))
    return column.resize((W, H))


def _frame(bg, elements, style, t, fade, progress):
    img = bg.copy()
    for el in elements:
        if t < el.at:
            continue
        p = min((t - el.at) / max(style["anim_seconds"], 1e-6), 1)
        ease = 1 - (1 - p) ** 3
        sprite, x, y = el.draw(t), el.x, el.y
        alpha = 1.0 if el.anim == "none" else ease
        if el.anim == "rise":
            y += round((1 - ease) * 36)
        elif el.anim == "pop" and p < 1:
            s = 0.6 + 0.4 * ease
            w, h = max(1, round(sprite.width * s)), max(1, round(sprite.height * s))
            x += (sprite.width - w) // 2
            y += (sprite.height - h) // 2
            sprite = sprite.resize((w, h), Image.BILINEAR)
        mask = sprite.getchannel("A")
        if alpha < 1:
            mask = mask.point(lambda v: int(v * alpha))
        img.paste(sprite, (x, y), mask)
    if fade < 1:
        img = Image.blend(bg, img, max(fade, 0))
    if style["progress_bar"]:
        ImageDraw.Draw(img).rectangle(
            (0, style["height"] - 10, int(style["width"] * progress), style["height"]),
            fill=style["accent_color"])
    return img


def _setup(voice, narration, style, srt):
    narration = Path(narration)
    scenes = parse(narration.read_text(encoding="utf-8"), style["max_chars_per_scene"])
    total = duration(voice)
    speech = speech_from_srt(srt, total) if srt else speech_from_audio(voice, total)
    return scenes, total, speech, plan(scenes, total, speech), narration.parent


def _shot(i, scene, style, speech, a, b, base, bg):
    """Kembalikan (fungsi t -> bingkai, waktu pratinjau) untuk satu adegan."""
    if style["mode"] == "kartun":
        shot = Shot(i, scene, style, speech, a, b, base)
        late = max(shot.item_times, default=0) + 0.4
        return shot, min(max((b - a) * 0.6, late), b - a)
    els = build(scene, style, speech, a, b, base)
    t = max(b - a, max(e.at for e in els) + 1.0)
    return (lambda now: _frame(bg, els, style, now, 1, 0)), t


def preview(voice, narration, out, style, srt=None):
    """Satu gambar berisi semua adegan."""
    scenes, total, speech, times, base = _setup(voice, narration, style, srt)
    bg = _background(style)
    tw = 360
    th = round(tw * style["height"] / style["width"])
    cols = min(4, len(scenes))
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12,
                              math.ceil(len(scenes) / cols) * (th + 12) + 12), "#808080")
    for i, (scene, (a, b)) in enumerate(zip(scenes, times)):
        shot, t = _shot(i, scene, style, speech, a, b, base, bg)
        sheet.paste(shot(t).resize((tw, th), Image.LANCZOS),
                    (12 + (i % cols) * (tw + 12), 12 + (i // cols) * (th + 12)))
    sheet.save(out)
    return out


def make_video(voice, narration, out, style, srt=None, log=print):
    scenes, total, speech, times, base = _setup(voice, narration, style, srt)
    fps, W, H = style["fps"], style["width"], style["height"]
    bg = _background(style)
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    total_frames = math.ceil(total * fps)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        names, previous = [], None
        for i, (scene, (a, b)) in enumerate(zip(scenes, times)):
            first = round(a * fps)
            last = total_frames if i == len(scenes) - 1 else round(b * fps)
            cartoon = style["mode"] == "kartun"
            if cartoon:
                shot = Shot(i, scene, style, speech, a, b, base)
            else:
                els = build(scene, style, speech, a, b, base)
            count = last - first
            name = f"scene_{i:03d}.mp4"
            proc = subprocess.Popen(
                ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                 "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                 "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(tmp / name)],
                stdin=subprocess.PIPE)
            fade_n = max(1, round(style["fade_seconds"] * fps))
            for n in range(count):
                if cartoon:
                    img = shot(n / fps)
                    # transisi larut dari bingkai terakhir adegan sebelumnya
                    if previous is not None and n < fade_n:
                        img = Image.blend(previous, img, (n + 1) / (fade_n + 1))
                else:
                    fade = min(1.0, (count - 1 - n) / fade_n)
                    if i > 0:
                        fade = min(fade, (n + 1) / fade_n)
                    if i == len(scenes) - 1:
                        fade = 1.0
                    img = _frame(bg, els, style, n / fps, fade, (first + n + 1) / total_frames)
                proc.stdin.write(img.tobytes())
            previous = img if count else previous
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError(f"ffmpeg gagal pada adegan {i + 1}")
            names.append(name)
            log(f"adegan {i + 1}/{len(scenes)} ({scene.kind}) {a:.1f}-{b:.1f} dtk")
        (tmp / "list.txt").write_text("".join(f"file '{n}'\n" for n in names))
        partial = tmp / "final.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
             "-i", str(voice), "-map", "0:v", "-map", "1:a:0", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(partial)], check=True)
        os.replace(partial, out)
    return out
