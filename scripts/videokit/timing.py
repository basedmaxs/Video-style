"""Menentukan kapan tiap adegan dan kata muncul, dari jeda suara atau file SRT."""
import re
import subprocess
from pathlib import Path

MIN_SCENE = 0.6


def duration(audio):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
        capture_output=True, text=True)
    if out.returncode or not out.stdout.strip():
        raise ValueError(f"Tidak bisa membaca audio: {audio}\n{out.stderr.strip()}")
    return float(out.stdout.strip())


def speech_from_audio(audio, total, noise_db=-35, min_pause=0.25):
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio), "-vn",
         "-af", f"silencedetect=noise={noise_db}dB:d={min_pause}", "-f", "null", "-"],
        capture_output=True, text=True, check=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    ends += [total] * (len(starts) - len(ends))
    speech, cursor = [], 0.0
    for s, e in zip(starts, ends):
        if s - cursor > 0.05:
            speech.append((cursor, s))
        cursor = e
    if total - cursor > 0.05:
        speech.append((cursor, total))
    return speech or [(0.0, total)]


def speech_from_srt(path, total):
    stamp = r"(\d+):(\d+):(\d+)[,.](\d+)"
    cues = []
    for m in re.finditer(stamp + r"\s*-->\s*" + stamp, Path(path).read_text(encoding="utf-8-sig")):
        g = m.groups()
        a, b = (int(h) * 3600 + int(mi) * 60 + int(s) + float("0." + ms)
                for h, mi, s, ms in (g[:4], g[4:]))
        if a < total and b > a:
            cues.append((a, min(b, total)))
    if not cues:
        raise ValueError(f"Tidak ada cue yang terbaca di {path}")
    return sorted(cues)


def at_fraction(speech, start, end, frac):
    """Waktu saat `frac` dari porsi bicara di dalam [start, end] sudah berlalu."""
    parts = [(max(a, start), min(b, end)) for a, b in speech if b > start and a < end]
    if not parts:
        return start + (end - start) * frac
    left = sum(b - a for a, b in parts) * frac
    for a, b in parts:
        if left <= b - a:
            return a + left
        left -= b - a
    return parts[-1][1]


def plan(scenes, total, speech, snap=1.5):
    """Kembalikan daftar (mulai, selesai) untuk tiap adegan."""
    n = len(scenes)
    if total < n * MIN_SCENE:
        raise ValueError(f"Audio {total:.1f} dtk terlalu pendek untuk {n} adegan.")
    weights = [max(len(s.spoken), 1) for s in scenes]
    pauses = [(a[1] + b[0]) / 2 for a, b in zip(speech, speech[1:])]
    bounds, done = [0.0], 0
    for i in range(1, n):
        done += weights[i - 1]
        low, high = bounds[-1] + MIN_SCENE, total - (n - i) * MIN_SCENE
        if scenes[i].start is not None:
            t = scenes[i].start
            if not low <= t <= high:
                raise ValueError(f"[mulai: {t}] pada adegan {i + 1} harus antara {low:.1f} dan {high:.1f}")
        else:
            t = at_fraction(speech, 0, total, done / sum(weights))
            near = [p for p in pauses if low <= p <= high and abs(p - t) <= snap]
            if near:
                t = min(near, key=lambda p: abs(p - t))
        bounds.append(min(max(t, low), high))
    bounds.append(total)
    return list(zip(bounds, bounds[1:]))
