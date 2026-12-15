# -*- coding: utf-8 -*-
"""
app.py - Aplikasi web Streamlit untuk analisis volume lalu lintas.

Memakai kelas AnalisisLaluLintas dari analisis_lalu_lintas.py (satu folder).
Jalankan lokal : streamlit run app.py
"""
import os
import tempfile

import pandas as pd
import streamlit as st

from analisis_lalu_lintas import AnalisisLaluLintas, fmt_angka, fmt_desimal, format_interval

BERKAS_CONTOH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "contoh_volume_lalu_lintas.csv")

st.set_page_config(page_title="Analisis Volume Lalu Lintas", layout="wide")
st.title("Analisis Volume Lalu Lintas")
st.caption("Proyek PjBL Bahasa Pemrograman. Data contoh bersifat ilustratif, bukan hasil survei lapangan.")

with st.sidebar:
    st.header("Data masukan")
    berkas = st.file_uploader("Unggah berkas CSV", type="csv")
    st.markdown("Kolom wajib: `jam`, `arah`, `sepeda_motor`, `kendaraan_ringan`, `kendaraan_berat`.")
    durasi = st.number_input("Durasi tiap interval (menit)", min_value=1.0, value=60.0, step=1.0)
    st.caption("Tanpa unggahan, aplikasi memakai data contoh.")

sumber = berkas if berkas is not None else BERKAS_CONTOH

try:
    df = pd.read_csv(sumber)
    analisis = AnalisisLaluLintas(df, durasi).hitung()
except FileNotFoundError:
    st.error("Berkas data contoh tidak ditemukan. Unggah berkas CSV sendiri.")
    st.stop()
except pd.errors.EmptyDataError:
    st.error("Berkas CSV kosong. Unggah berkas yang berisi data.")
    st.stop()
except ValueError as galat:
    st.error(f"Data tidak sah: {galat}")
    st.stop()

arah_list = [k for k in analisis.rekap.columns if k != "gabungan"]
jam_p, vol_p = analisis.puncak["gabungan"]

kolom = st.columns(4)
kolom[0].metric("Total kendaraan", f"{fmt_angka(analisis.total_seluruh())} kend")
kolom[1].metric("Jam puncak gabungan", format_interval(jam_p))
kolom[2].metric("Volume puncak", f"{fmt_angka(vol_p)} kend/jam")
kolom[3].metric("Faktor-K", f"{fmt_desimal(analisis.faktor_k)} %")

if analisis.jumlah_duplikat:
    st.info(f"{analisis.jumlah_duplikat} baris dengan jam dan arah berulang telah digabung.")

kiri, kanan = st.columns(2)
with kiri:
    st.subheader("Puncak per arah")
    st.table(pd.DataFrame(
        [{"Arah": a, "Interval": format_interval(analisis.puncak[a][0]),
          "Volume (kend/jam)": fmt_angka(analisis.puncak[a][1])} for a in arah_list]))
with kanan:
    st.subheader("Komposisi jenis kendaraan")
    tabel = analisis.komposisi.copy()
    tabel["jumlah"] = tabel["jumlah"].map(fmt_angka)
    tabel["persen"] = tabel["persen"].map(lambda p: fmt_desimal(p) + " %")
    tabel.columns = ["Jenis kendaraan", "Jumlah (kend)", "Persentase"]
    st.table(tabel)

with tempfile.TemporaryDirectory() as folder:
    nama_csv = analisis.simpan_csv(folder)
    nama_png = analisis.buat_grafik(folder)
    st.subheader("Grafik")
    g1, g2 = st.columns(2)
    g1.image(os.path.join(folder, nama_png[0]), caption="Volume per jam menurut arah")
    g2.image(os.path.join(folder, nama_png[1]), caption="Komposisi jenis kendaraan per arah")
    st.subheader("Rekap volume per jam (kend/jam)")
    st.dataframe(analisis.rekap)
    st.subheader("Unduh hasil")
    tombol = st.columns(len(nama_csv))
    for t, nama in zip(tombol, nama_csv):
        with open(os.path.join(folder, nama), "rb") as f:
            t.download_button(f"Unduh {nama}", f.read(), file_name=nama, mime="text/csv")
