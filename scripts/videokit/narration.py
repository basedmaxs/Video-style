"""Format narasi: tiap blok (dipisah baris kosong) menjadi satu adegan."""
import re
from dataclasses import dataclass, field


@dataclass
class Scene:
    kind: str                      # title | text | list | number | image
    text: str = ""                 # teks utama atau keterangan; *kata* = sorotan
    items: list = field(default_factory=list)
    value: str = ""                # angka, atau nama file gambar
    start: float = None            # dari [mulai: detik]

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
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        start = None
        if lines:
            m = re.match(r"\[mulai:\s*([\d.]+)\s*\]\s*", lines[0], re.I)
            if m:
                start = float(m.group(1))
                lines[0] = lines[0][m.end():]
                lines = [l for l in lines if l]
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
        new[0].start = start
        scenes += new
    if not scenes:
        raise ValueError("Narasi kosong.")
    return scenes
