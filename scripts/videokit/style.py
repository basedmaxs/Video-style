import json
from pathlib import Path

from PIL import ImageFont

DEFAULT = Path(__file__).parent / "styles" / "default.json"
RATIOS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
FONT_DIRS = [Path("/usr/share/fonts"), Path("/Library/Fonts"), Path("C:/Windows/Fonts"),
             Path.home() / ".fonts", Path.home() / "Library/Fonts"]


def load_style(path=None, ratio=None):
    """Gaya default, ditimpa isi file `path` (boleh sebagian saja)."""
    style = json.loads(DEFAULT.read_text(encoding="utf-8"))
    base = DEFAULT.parent
    if path:
        user = json.loads(Path(path).read_text(encoding="utf-8"))
        unknown = set(user) - set(style)
        if unknown:
            raise ValueError(f"Kunci gaya tidak dikenal: {', '.join(sorted(unknown))}")
        style.update(user)
        base = Path(path).parent
    if ratio:
        style["ratio"] = ratio
    if style["ratio"] not in RATIOS:
        raise ValueError(f"Rasio harus salah satu dari {', '.join(RATIOS)}")
    style["width"], style["height"] = RATIOS[style["ratio"]]
    style["_base"] = base
    return style


_cache = {}


def font(style, kind, size):
    name = style[f"font_{kind}"]
    key = (str(style["_base"]), name, size)
    if key not in _cache:
        path = style["_base"] / name
        if not path.is_file():
            path = next((p for d in FONT_DIRS if d.is_dir() for p in d.rglob(Path(name).name)), None)
        if path is None:
            print(f"Peringatan: font {name} tidak ditemukan, memakai font bawaan.")
            _cache[key] = ImageFont.load_default(size)
        else:
            _cache[key] = ImageFont.truetype(str(path), size)
    return _cache[key]
