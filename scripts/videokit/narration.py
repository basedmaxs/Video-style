"""Format narasi: tiap blok (dipisah baris kosong) menjadi satu adegan."""
import re
from dataclasses import dataclass, field

from .art import FACES, POSES


@dataclass
class Scene:
    kind: str                      # title | text | list | number | image
    text: str = ""                 # teks utama atau keterangan; *kata* = sorotan
    items: list = field(default_factory=list)
    value: str = ""                # angka, atau nama file gambar
    start: float = None            # dari [mulai: detik]
    backdrop: str = ""             # [latar: nama atau file]
    face: str = ""                 # [wajah: ...]
    pose: str = ""                 # [pose: ...]

    @property
    def spoken_text(self):
        parts = [self.value if self.kind == "number" else "", self.text, *self.items]
        return " ".join(p for p in parts if p)

    @property
    def spoken(self):
        """Teks yang dianggap dibacakan, untuk membagi waktu."""
        parts = [self.value if self.kind == "number" else "", self.text, *self.items]
        return " ".join(p for p in parts if p).replace("*", "")


def _split_long(text, limit):
    """Pecah paragraf panjang per kalimat, lalu per koma, lalu per kata."""
    if len(text) <= limit:
        return [text]
    for pattern in (r"(?<=[.!?])\s+", r"(?<=[,;:])\s+", r"\s+"):
        pieces = re.split(pattern, text)
        if len(pieces) > 1:
            break
    else:
        return [text]
    chunks = [pieces[0]]
    for piece in pieces[1:]:
        if len(chunks[-1]) + 1 + len(piece) <= limit:
            chunks[-1] += " " + piece
        else:
            chunks.append(piece)
    return [c for chunk in chunks for c in _split_long(chunk, limit)]


def parse(source, max_chars=90):
    scenes = []
    for block in re.split(r"\n\s*\n", source.replace("\r\n", "\n").lstrip("\ufeff")):
        tags = {}

        def take(m):
            tags[m[1].lower()] = m[2]
            return ""

        # tag pengatur boleh ditulis di mana saja dalam blok
        block = re.sub(r"\[(mulai|latar|wajah|pose):\s*([^\]]+?)\s*\][ \t]*", take, block, flags=re.I)
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        tag = re.match(r"\[(angka|gambar):\s*(.+?)\s*\]\s*(.*)", lines[0], re.I)
        if lines[0].startswith("#"):
            new = [Scene("title", " ".join(l.lstrip("# ") for l in lines))]
        elif tag:
            kind = "number" if tag[1].lower() == "angka" else "image"
            caption = " ".join([tag[3], *lines[1:]]).strip()
            new = [Scene(kind, caption, value=tag[2])]
        elif any(l.startswith("- ") for l in lines):
            items = [l[2:].strip() for l in lines if l.startswith("- ")]
            head = " ".join(l for l in lines if not l.startswith("- "))
            new = [Scene("list", head, items=items)]
        else:
            new = [Scene("text", c) for c in _split_long(" ".join(lines), max_chars)]
        new[0].start = float(tags["mulai"]) if "mulai" in tags else None
        for scene in new:
            scene.backdrop, scene.face, scene.pose = (tags.get(k, "") for k in ("latar", "wajah", "pose"))
        scenes += new
    if not scenes:
        raise ValueError("Narasi kosong.")
    _fill_defaults(scenes)
    return scenes


def _fill_defaults(scenes):
    """Latar diteruskan dari adegan sebelumnya; tanpa tag sama sekali, berganti tiap dua adegan."""
    rooms = ["ruang", "kota", "kantor", "alam", "malam"]
    tagged, previous = any(s.backdrop for s in scenes), "ruang"
    for i, s in enumerate(scenes):
        previous = s.backdrop or (previous if tagged else rooms[(i // 2) % len(rooms)])
        s.backdrop = previous
        s.face = s.face.lower() or ("senang", "biasa", "mikir", "biasa", "kaget")[i % 5]
        s.pose = s.pose.lower() or ("lambai" if i == 0 else ("diam", "tunjuk", "diam", "angkat")[i % 4])
        for value, allowed, label in ((s.face, FACES, "wajah"), (s.pose, POSES, "pose")):
            if value not in allowed:
                raise ValueError(f"[{label}: {value}] tidak dikenal. Pilihan: {', '.join(allowed)}")
