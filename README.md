# Secure Data Exchange (Gerai - Hub)

Simulasi pertukaran data paket pelanggan yang aman antara **Gerai** (pengirim) dan **Hub** (penerima).
Data berupa dokumen **DOCX**. Jika dokumen atau paket diubah, Hub akan **menolak**.

Program berjalan di terminal, di satu komputer (simulasi lokal, tanpa jaringan).

## Teknologi

| Komponen | Algoritma | Fungsi |
|---|---|---|
| Enkripsi | AES-256-GCM | Menjaga kerahasiaan isi dokumen |
| Hash | SHA-256 | Mendeteksi perubahan data |
| Tanda tangan digital | RSA-2048 (PSS) | Membuktikan keaslian dari Gerai dan data tidak berubah |

## Persyaratan

- Python 3.9 atau lebih baru
- Library pada `requirements.txt` (`cryptography`, `python-docx`)

## Instalasi

```
python -m pip install -r requirements.txt
```

## Menjalankan

Buka terminal di folder proyek, lalu:

```
python main.py
```

(Jika `python` tidak dikenali, coba `py main.py`.)

## Struktur folder

```
main.py              program utama
requirements.txt     daftar library
keys/                kunci AES dan RSA (dibuat menu 1)
paket_dibuat/        DOCX asli dan paket terenkripsi dari Gerai
paket_diterima/      DOCX hasil dekripsi yang lolos verifikasi di Hub
```

Satu paket terenkripsi berada dalam satu folder `paket_<nama dokumen>/` berisi:

| File | Isi |
|---|---|
| `dokumen_terenkripsi.bin` | Dokumen terenkripsi AES-GCM |
| `iv.bin` | Nonce untuk AES-GCM |
| `hash.txt` | Hash SHA-256 dari ciphertext |
| `signature.bin` | Tanda tangan RSA atas ciphertext |
| `docx_hash.txt` | Hash SHA-256 dari isi DOCX asli |
| `docx_signature.bin` | Tanda tangan RSA atas isi DOCX asli |

## Menu

| Menu | Fungsi |
|---|---|
| 1. Buat Kunci | Membuat kunci AES-256 dan pasangan kunci RSA-2048 |
| 2. Buat DOCX | Mengisi 8 data paket dan menyimpannya sebagai DOCX |
| 3. Enkripsi (Gerai) | Mengenkripsi DOCX, membuat hash dan tanda tangan |
| 4. Deskripsi dan Verifikasi (Hub) | Memeriksa hash dan tanda tangan, mendekripsi, lalu menyimpan jika lolos |
| 5. Simulasi Serangan | Mengganti isi dokumen di dalam paket untuk menguji penolakan |
| 6. Keluar | Menutup program |

## Alur penggunaan

1. **Menu 1**: buat kunci (cukup sekali).
2. **Menu 2**: buat DOCX data paket.
3. **Menu 3**: pilih dokumen, program membuat paket terenkripsi.
4. **Menu 4**: pilih paket, Hub memeriksa lalu menerima. Hasil ada di `paket_diterima/`.

### Alur Gerai

```
DOCX -> enkripsi AES-GCM -> ciphertext
ciphertext -> hash SHA-256
ciphertext -> tanda tangan RSA (kunci privat)
DOCX -> hash dan tanda tangan RSA (untuk memeriksa DOCX kiriman)
```

### Alur Hub

```
1. Hash ciphertext dihitung ulang, dibandingkan dengan hash.txt
2. Tanda tangan RSA diverifikasi (kunci publik)
3. Dekripsi AES-GCM
4. DOCX kiriman dibandingkan dengan hash dan tanda tangan DOCX asli
-> semua lolos: DITERIMA dan disimpan | ada yang gagal: DITOLAK
```

## Demo penolakan

### A. DOCX diubah setelah dienkripsi

1. Jalankan menu 1, 2, dan 3.
2. Buka `paket_dibuat/data_paket_xxx.docx` di Word, ubah isinya, lalu simpan.
3. Jalankan menu 4 dan pilih paket tersebut.
4. Hasil: `[DITOLAK] ... DOCX telah diubah`.

### B. Dokumen diganti di dalam paket (menu 5)

1. Salin DOCX di `paket_dibuat/` dengan nama lain (misalnya `editan.docx`), ubah isinya, lalu simpan.
2. Jalankan menu 5, pilih paket asli, lalu masukkan path file editan.
3. Program membuat paket baru berakhiran `_DIUBAH`.
4. Jalankan menu 4 dan pilih paket `_DIUBAH`.
5. Hasil: `[DITOLAK] ... Hash tidak cocok.`

Paket asli (tanpa perubahan) tetap diterima.

## Peran tiap algoritma

- **AES-GCM**: hanya pemegang kunci AES yang bisa membuka isi dokumen. GCM juga memiliki pengecekan integritas sendiri.
- **SHA-256**: sidik jari data. Perubahan sekecil apa pun menghasilkan hash yang berbeda.
- **RSA-PSS**: tanda tangan dengan kunci privat dan verifikasi dengan kunci publik. Hash saja tidak cukup karena penyerang bisa menghitung ulang hash, tetapi tidak bisa memalsukan tanda tangan tanpa kunci privat.

## Catatan

- Program ini simulasi lokal untuk keperluan pembelajaran. Kunci disimpan di folder `keys/` tanpa password.
- Pada sistem nyata, kunci privat tidak boleh dibagikan dan kunci AES dikirim dengan aman (misalnya dibungkus kunci publik penerima).
- Jika folder `keys/` dihapus lalu dibuat ulang, paket lama tidak dapat diverifikasi lagi. Buat ulang paket lewat menu 3.
- Paket yang dibuat dengan versi lama (tanpa `docx_hash.txt`) tetap bisa diverifikasi, tetapi pemeriksaan DOCX kiriman dilewati.
- Gunakan data dummy.
