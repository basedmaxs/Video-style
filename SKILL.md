---
name: video-narasi
description: Membuat video kartun vertikal dari rekaman suara dan teks narasi pengguna, dengan maskot robot, latar ilustrasi, dan teks per kata. Gunakan setiap kali pengguna memberi voice, voice over, rekaman, atau narasi dan ingin dijadikan video, reels, shorts, atau TikTok, termasuk bila hanya berkata "buatkan videonya".
---

# Video dari suara dan narasi

Pengguna hanya memberi **rekaman suara** dan **narasi**. Urusan tampilan diambil dari file gaya, jadi jangan menanyakan warna atau font setiap kali.

> Gaya bawaan "kartun" disusun dari pengamatan video referensi pengguna (lihat `references/gaya-referensi.md`), dengan maskot dan gambar asli. Jangan meniru maskot kanal referensi. Gaya teks bergerak tanpa maskot: `--style scripts/videokit/styles/teks.json`.

## Langkah
1. Simpan narasi ke file teks memakai format di `references/format-narasi.md`. Kata-katanya harus sama dengan yang diucapkan, karena pembagian waktu dihitung dari panjang teks. Tambahkan jeda baris, tanda (`#`, `-`), dan pilih sendiri `[latar]`, `[wajah]`, `[pose]` tiap blok sesuai isi ceritanya; pengguna tidak perlu memilihnya.
2. Periksa waktu: `python scripts/make_video.py timing --voice suara.mp3 --narration narasi.txt`
3. Lihat pratinjau sebelum render penuh: ganti `timing` dengan `preview`, tambahkan `--out pratinjau.png`, lalu buka gambarnya. Cari teks yang terlalu kecil, terpotong, atau terlalu padat.
4. Render: `python scripts/make_video.py render --voice suara.mp3 --narration narasi.txt --out video.mp4`
5. Kirim videonya.

Opsi: `--ratio 9:16|16:9|1:1|4:5`, `--style gaya.json`, `--srt teks.srt` (lebih presisi daripada deteksi jeda).

## Bila waktunya meleset
Waktu adegan diperkirakan dari jeda suara dan panjang teks; ini bukan pengenalan ucapan. Minta file SRT, atau tambahkan `[mulai: detik]` pada blok yang meleset.

## Menyesuaikan gaya
Salin file di `scripts/videokit/styles/`, ubah nilainya, pakai lewat `--style`. Latar dan maskot ada di `art.py`, tata letak dan gerak kamera di `cartoon.py`. Ilustrasi milik pengguna dipakai lewat `[latar: file.png]` atau `[gambar: file.png]`.

Butuh: Python 3.9+, Pillow 10.1+, ffmpeg.
