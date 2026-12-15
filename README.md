# Web Proyek Analisis Volume Lalu Lintas

Dua pilihan, pilih salah satu.

## Opsi 1: GitHub Pages (halaman statis)
Folder: `opsi1_github_pages/` (index.html, 2 grafik PNG, 3 CSV hasil)

1. Buat repositori publik di github.com (misalnya `analisis-lalu-lintas`).
2. Add file > Upload files: unggah SEMUA isi folder `opsi1_github_pages/` (bukan foldernya), lalu Commit changes.
3. Settings > Pages > Source: Deploy from a branch > branch `main`, folder `/ (root)` > Save.
4. Tunggu 1-2 menit. Alamat: https://NAMA-AKUN.github.io/NAMA-REPOSITORI/

Sebelum diunggah, buka index.html di editor teks dan ganti "Kelompok: ........" di bagian footer.

## Opsi 2: Streamlit (pengunjung bisa unggah CSV)
Folder: `opsi2_streamlit/` (app.py, analisis_lalu_lintas.py, contoh CSV, requirements.txt)

1. Unggah SEMUA isi folder `opsi2_streamlit/` ke repositori GitHub.
2. Buka share.streamlit.io, masuk dengan akun GitHub, klik Create app.
3. Pilih repositori dan branch, isi Main file path: `app.py`, lalu Deploy.

Uji lokal: pip install -r requirements.txt, lalu streamlit run app.py

## Catatan
- Data contoh bersifat ilustratif. Jangan cantumkan NIM atau data pribadi di repositori publik.
- Cantumkan tautan web dan pernyataan penggunaan AI di laporan.
