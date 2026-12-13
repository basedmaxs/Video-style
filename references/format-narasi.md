# Format narasi

Satu blok teks = satu adegan. Pisahkan blok dengan satu baris kosong.

| Tulis | Hasil |
|---|---|
| `# Judul` | adegan judul |
| paragraf biasa | teks yang muncul kata demi kata (paragraf panjang dipecah otomatis) |
| `- butir` (boleh diawali satu baris pengantar) | daftar |
| `[angka: 80%] keterangan` | angka besar (angka bulat dihitung naik) |
| `[gambar: foto.jpg] keterangan` | foto dengan zoom pelan; path relatif terhadap file narasi |
| `*kata penting*` | disorot warna aksen |
| `[mulai: 12.5]` di awal blok | paksa adegan mulai pada detik itu |

Contoh lengkap: `examples/narasi.txt`.
