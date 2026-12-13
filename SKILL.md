---
name: video-narasi
description: Membuat video animasi dari rekaman suara dan teks narasi pengguna, lengkap dengan teks bergerak yang mengikuti jeda bicara. Gunakan setiap kali pengguna memberi voice, voice over, rekaman, atau narasi dan ingin dijadikan video, reels, shorts, atau TikTok, termasuk bila hanya berkata "buatkan videonya".
---

# Video dari suara dan narasi

Pengguna hanya memberi **rekaman suara** dan **narasi**. Urusan tampilan diambil dari file gaya, jadi jangan menanyakan warna atau font setiap kali.

> Status gaya: `scripts/videokit/styles/default.json` masih gaya sementara. Video referensi pengguna belum pernah dipelajari, jadi jangan menyebut hasilnya meniru referensi.

## Langkah
1. Simpan narasi ke file teks memakai format di `references/format-narasi.md`. Kata-katanya harus sama dengan yang diucapkan, karena pembagian waktu dihitung dari panjang teks. Cukup tambahkan jeda baris dan tanda (`#`, `-`, `*sorot*`).
2. Periksa waktu: `python scripts/make_video.py timing --voice suara.mp3 --narration narasi.txt`
3. Lihat pratinjau sebelum render penuh: ganti `timing` dengan `preview`, tambahkan `--out pratinjau.png`, lalu buka gambarnya. Cari teks yang terlalu kecil, terpotong, atau terlalu padat.
4. Render: `python scripts/make_video.py render --voice suara.mp3 --narration narasi.txt --out video.mp4`
5. Kirim videonya.

Opsi: `--ratio 9:16|16:9|1:1|4:5`, `--style gaya.json`, `--srt teks.srt` (lebih presisi daripada deteksi jeda).

## Bila waktunya meleset
Waktu adegan diperkirakan dari jeda suara dan panjang teks; ini bukan pengenalan ucapan. Minta file SRT, atau tambahkan `[mulai: detik]` pada blok yang meleset.

## Menyesuaikan gaya
Salin `default.json`, ubah nilainya, pakai lewat `--style`. Bila pengguna memberi video referensi, ambil cuplikan bingkainya dengan ffmpeg, lihat satu per satu, lalu catat warna, font, tata letak, gerakan, dan tempo ke file gaya baru. Gerakan atau tata letak yang tidak bisa diatur lewat JSON ditambahkan di `scenes.py` dan `render.py`.

Butuh: Python 3.9+, Pillow 10.1+, ffmpeg.
