# Format narasi

Satu blok teks = satu adegan. Pisahkan blok dengan satu baris kosong.

| Tulis | Hasil (mode kartun) |
|---|---|
| `# Judul` | papan judul |
| paragraf biasa | maskot berbicara, teks 1-2 kata |
| `- butir` (boleh diawali satu baris pengantar) | kartu daftar muncul satu per satu |
| `[angka: 10 menit] keterangan` | papan angka |
| `[gambar: foto.jpg] keterangan` | gambar dipajang di atas maskot |

Tag pengatur (boleh di mana saja dalam blok, biasanya di baris pertama):

| Tag | Pilihan |
|---|---|
| `[latar: ...]` | ruang, kota, alam, kantor, malam, atau nama file gambar sendiri |
| `[wajah: ...]` | biasa, senang, kaget, mikir, sedih |
| `[pose: ...]` | diam, tunjuk, angkat, lambai |
| `[mulai: 12.5]` | paksa adegan mulai pada detik itu |

Path file relatif terhadap file narasi. Tanpa `[latar]`, latar adegan sebelumnya diteruskan; bila tidak ada
satu pun tag latar, latar berganti tiap dua adegan. `*sorot*` hanya berpengaruh di mode teks.

Contoh lengkap: `examples/narasi.txt`.
