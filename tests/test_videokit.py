import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from videokit import load_style, make_video, parse, plan  # noqa: E402
from videokit.timing import duration, speech_from_audio, speech_from_srt  # noqa: E402


class Narration(unittest.TestCase):
    def test_kinds(self):
        scenes = parse((ROOT / "examples/narasi.txt").read_text(encoding="utf-8"))
        self.assertEqual([s.kind for s in scenes], ["title", "text", "list", "number", "text"])
        self.assertEqual(len(scenes[2].items), 3)

    def test_tags(self):
        a, b = parse("[latar: kota] [wajah: kaget] halo\n\nlagi")
        self.assertEqual((a.backdrop, a.face, a.text, b.backdrop), ("kota", "kaget", "halo", "kota"))
        with self.assertRaises(ValueError):
            parse("[pose: terbang] halo")

    def test_long_paragraph_is_split_without_losing_words(self):
        text = "Kalimat pertama cukup panjang. " * 6
        scenes = parse(text, 60)
        self.assertGreater(len(scenes), 1)
        self.assertEqual(" ".join(s.text for s in scenes).split(), text.split())


class Timing(unittest.TestCase):
    def test_snaps_to_pause(self):
        scenes = parse("aaaa aaaa\n\nbbbb bbbb")
        self.assertEqual(plan(scenes, 10, [(0, 4.4), (5.0, 10)])[0][1], 4.7)

    def test_manual_start(self):
        self.assertEqual(plan(parse("a\n\n[mulai: 3] b"), 10, [(0, 10)])[1][0], 3)

    def test_too_short(self):
        with self.assertRaises(ValueError):
            plan(parse("a\n\nb\n\nc"), 1, [(0, 1)])

    def test_srt(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "a.srt")
            p.write_text("1\n00:00:00,500 --> 00:00:02,000\nhalo\n")
            self.assertEqual(speech_from_srt(p, 5), [(0.5, 2.0)])


class EndToEnd(unittest.TestCase):
    def test_render(self):
        with tempfile.TemporaryDirectory() as d:
            voice, text, out = Path(d, "v.wav"), Path(d, "n.txt"), Path(d, "o.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=4",
                            "-af", "volume=0:enable='between(t,1.8,2.3)'", str(voice)], check=True)
            text.write_text("# Judul\n\nIsi *penting*")
            self.assertEqual(len(speech_from_audio(voice, 4)), 2)
            for name in ("default", "teks"):
                style = load_style(ROOT / f"scripts/videokit/styles/{name}.json", "1:1")
                make_video(voice, text, out, style, log=lambda *_: None)
                self.assertAlmostEqual(duration(out), 4, delta=0.1)


if __name__ == "__main__":
    unittest.main()
