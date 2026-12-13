import argparse
import sys

from .render import _setup, make_video, preview
from .style import RATIOS, load_style


def main(argv=None):
    ap = argparse.ArgumentParser(prog="videokit", description="Suara + narasi -> video")
    ap.add_argument("command", choices=["timing", "preview", "render"])
    ap.add_argument("--voice", required=True, help="rekaman suara (mp3/wav/m4a)")
    ap.add_argument("--narration", required=True, help="file teks narasi")
    ap.add_argument("--out", help="file hasil (.mp4 untuk render, .png untuk preview)")
    ap.add_argument("--style", help="file JSON gaya")
    ap.add_argument("--ratio", choices=list(RATIOS))
    ap.add_argument("--srt", help="subtitle, untuk waktu yang lebih presisi")
    args = ap.parse_args(argv)
    try:
        style = load_style(args.style, args.ratio)
        if args.command == "timing":
            scenes, _, _, times, _ = _setup(args.voice, args.narration, style, args.srt)
            for i, (s, (a, b)) in enumerate(zip(scenes, times), 1):
                print(f"{i:>2}  {a:6.2f}-{b:6.2f}  {s.kind:<6}  {s.spoken[:60]}")
        elif args.command == "preview":
            print(preview(args.voice, args.narration, args.out or "preview.png", style, args.srt))
        else:
            print(make_video(args.voice, args.narration, args.out or "video.mp4", style, args.srt))
    except (ValueError, OSError, RuntimeError) as e:
        sys.exit(f"Gagal: {e}")
