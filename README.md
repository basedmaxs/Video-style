# videokit: suara + narasi -> video

```bash
pip install .            # perlu ffmpeg terpasang
videokit render --voice suara.mp3 --narration narasi.txt --out video.mp4
```

Tanpa instalasi: `python scripts/make_video.py render ...`

Perintah: `timing`, `preview`, `render`. Format narasi ada di `references/format-narasi.md`.

Sebagai library:

```python
from videokit import load_style, make_video
make_video("suara.mp3", "narasi.txt", "video.mp4", load_style(ratio="9:16"))
```

Gaya bawaan: kartun dengan maskot robot (`styles/default.json`). Alternatif teks bergerak: `--style scripts/videokit/styles/teks.json`.
Catatan pengamatan video referensi: `references/gaya-referensi.md`.
Font: Inter Black dan Poppins. Bila tidak ada, dipakai font bawaan; taruh file `.ttf` di samping file gaya atau pasang di sistem.

Tes: `python -m unittest tests/test_videokit.py`
