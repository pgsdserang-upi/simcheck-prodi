# SimCheck Prodi

Aplikasi web pemeriksaan kemiripan (similarity) dokumen akademik untuk
lingkup program studi. Mahasiswa mengunggah dokumen (PDF/DOCX/TXT), sistem
membandingkannya dengan **repository dokumen internal institusi**, lalu
menampilkan skor similarity beserta bagian teks yang cocok.

> **Disclaimer** — Similarity menunjukkan kemiripan teks dan **bukan**
> keputusan otomatis mengenai plagiarisme. Hasil harus ditinjau oleh
> mahasiswa, dosen, atau pengelola program studi.

## Fungsi Aplikasi (Tahap 1)

- Registrasi dan login mahasiswa; login admin prodi.
- Unggah dokumen PDF (berbasis teks), DOCX, dan TXT (maks. 20 MB).
- Pemeriksaan similarity terhadap repository internal.
- Laporan hasil: skor keseluruhan, kontribusi per sumber, teks dengan
  highlight, dan detail potongan yang cocok.
- Dashboard admin: seluruh submission, pencarian nama/NIM, filter status,
  urut berdasarkan similarity, catatan admin, status **Revisi** /
  **Disetujui**.
- Repository Institusi: unggah/hapus dokumen pembanding, bangun ulang
  indeks, dan tombol **Tambahkan Dokumen Final ke Repository Institusi**
  untuk submission yang sudah disetujui (dengan deteksi duplikat SHA-256).

## Keterbatasan Tahap 1

- **Belum ada pencarian internet.** Pembanding hanya dokumen repository
  internal yang diunggah admin atau dokumen final yang disetujui.
- Belum ada OCR — PDF hasil scan tanpa lapisan teks ditolak dengan pesan
  yang jelas.
- Belum ada ekspor laporan PDF (laporan dapat diunduh sebagai JSON).
- Belum ada integrasi Supabase/PostgreSQL/penyimpanan cloud (arsitektur
  sudah disiapkan lewat SQLAlchemy dan abstraksi storage).
- Pemeriksaan berjalan sinkron saat unggah (tanpa antrian background).
- Pembatasan percobaan login disimpan di memori (hilang saat restart).

## Cara Instalasi & Menjalankan di Windows

1. Instal **Python 3.12+** dari [python.org](https://www.python.org/downloads/)
   (centang *Add Python to PATH*).
2. Klik dua kali **`jalankan.bat`** — skrip ini otomatis:
   - membuat virtual environment `.venv`;
   - menginstal dependensi;
   - menyalin `.env.example` menjadi `.env` (tanpa menimpa yang sudah ada);
   - menyiapkan database;
   - membuat admin pertama dari `.env` setelah password placeholder diganti;
   - menjalankan aplikasi di **http://127.0.0.1:5000**.

   Pada instalasi pertama, sunting `.env` saat skrip meminta password admin
   yang sebenarnya, lalu jalankan kembali `jalankan.bat`. Password placeholder
   dari `.env.example` sengaja ditolak dan tidak dapat menjadi kredensial admin.

### Membuat Admin

Sunting file `.env` sebelum/ setelah dijalankan pertama kali:

```env
ADMIN_NAME=Admin Prodi
ADMIN_EMAIL=admin@kampus.ac.id
ADMIN_PASSWORD=password-yang-kuat
```

Lalu jalankan (otomatis dilakukan `jalankan.bat`, atau manual):

```bat
.venv\Scripts\activate
set FLASK_APP=run.py
flask create-admin
```

Password tidak pernah ditulis di source code dan disimpan sebagai hash.

### Login Mahasiswa

Buka `http://127.0.0.1:5000/daftar`, isi nama, NIM (6–20 digit), email,
dan password (min. 8 karakter), lalu login.

### Mengunggah Repository (Admin)

Menu **Repository** → isi judul, penulis, jenis dokumen (skripsi, artikel,
tugas mahasiswa, laporan penelitian, dokumen lain), tahun → unggah file.
Status ekstraksi dan jumlah kata tampil di tabel. Tombol **Bangun Ulang
Indeks** mengekstrak ulang seluruh dokumen.

### Melakukan Pemeriksaan (Mahasiswa)

Menu **Unggah Dokumen** → isi judul → pilih file → **Unggah dan Periksa**.
Hasil langsung tampil setelah pemrosesan selesai.

## Metode Similarity

1. Ekstraksi teks (PyMuPDF / python-docx / pembaca TXT).
2. Normalisasi Unicode (NFKC + casefold) dan tokenisasi kata dengan posisi
   karakter asli (untuk highlight).
3. Word shingles 5 kata.
4. Pencarian kandidat sumber dengan Jaccard/containment shingle
   (ambang mengikuti sensitivitas `low`/`medium`/`high`).
5. TF-IDF cosine similarity (scikit-learn) sebagai metrik pendukung.
6. Alignment posisi shingle menjadi deretan kata berurutan.
7. Penggabungan match berdekatan dan penghapusan match tumpang tindih.
8. Verifikasi setiap potongan dengan RapidFuzz (ambang 80).
9. **Overall similarity** = jumlah posisi kata unik yang tercakup match
   valid ÷ jumlah kata dokumen × 100%. Potongan yang cocok dengan beberapa
   sumber dihitung **sekali** untuk skor keseluruhan; setiap sumber tetap
   memiliki nilai kontribusi sendiri.

Match valid minimal **8 kata berurutan**. Seluruh ambang ada di
`config.py` (`Config.SIMILARITY`), bukan tersebar di kode.

## Struktur Folder

```
simcheck-prodi/
├── app/
│   ├── __init__.py          # application factory
│   ├── extensions.py        # db, login, migrate, csrf
│   ├── cli.py               # flask init-db, flask create-admin
│   ├── permissions.py       # decorator role admin/mahasiswa
│   ├── upload_validation.py # validasi ekstensi + signature file
│   ├── report_view.py       # penyusunan laporan + highlight
│   ├── models/              # User, Submission, RepositoryDocument,
│   │                        # SimilarityReport, SourceMatch
│   ├── auth/                # registrasi, login, ubah password
│   ├── student/             # unggah, riwayat, hasil, unduh
│   ├── admin/               # dashboard, repository, persetujuan
│   ├── similarity/          # document_reader, text_normalizer,
│   │                        # shingling, similarity_engine, match_merger,
│   │                        # service
│   ├── storage/             # abstraksi penyimpanan lokal
│   ├── templates/           # HTML (Bahasa Indonesia, dark mode)
│   └── static/              # CSS & JS sederhana
├── migrations/              # Flask-Migrate (Alembic)
├── tests/                   # pytest
├── uploads/                 # submissions/, repository/, reports/ (tidak di-commit)
├── instance/                # database SQLite (tidak di-commit)
├── config.py                # konfigurasi + ambang similarity
├── run.py
├── requirements.txt
├── .env.example
└── jalankan.bat
```

## Menjalankan Test

```bat
.venv\Scripts\activate
python -m pytest
```

Seluruh data uji dibuat secara programatis; tidak ada dokumen mahasiswa
nyata di dalam repository kode.

## Privasi & Keamanan

- Password disimpan sebagai hash (Werkzeug).
- Proteksi CSRF pada seluruh form (Flask-WTF).
- Validasi role dilakukan di server, bukan hanya menyembunyikan menu.
- Mahasiswa hanya dapat mengakses dokumen dan laporan miliknya sendiri.
- Nama file penyimpanan diacak; nama asli hanya dicatat di database; file
  tidak dapat diakses langsung tanpa pemeriksaan izin.
- Validasi ekstensi + signature file; executable/ZIP/script ditolak; isi
  file tidak pernah dieksekusi.
- Isi dokumen tidak dicatat ke log.
- `.env`, database, dan folder `uploads/` tidak di-commit ke Git.

## Fitur yang Belum Tersedia

- Pencarian sumber dari internet.
- OCR untuk PDF hasil scan.
- Ekspor laporan PDF.
- Deployment (Gunicorn sudah ada di requirements sebagai persiapan).
- Notifikasi email dan antrian pemrosesan background.
