# -*- coding: utf-8 -*-
"""
analisis_lalu_lintas.py
Program akhir PjBL Bahasa Pemrograman (TS2531309).

Kasus : Analisis volume lalu lintas berdasarkan jam, arah, dan jenis kendaraan.
Satuan: jam (jam, 0-23); jumlah kendaraan (kend); volume/arus (kend/jam);
        komposisi (%); durasi interval (menit).

Cara pakai:
    python analisis_lalu_lintas.py
    python analisis_lalu_lintas.py data.csv --keluaran hasil --durasi 60

Keluaran (folder 'hasil' secara bawaan):
    hasil_volume_lalu_lintas.csv, rekap_per_jam.csv, ringkasan_komposisi.csv,
    grafik_volume_per_jam.png, grafik_komposisi_kendaraan.png
"""
import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")                      # menyimpan gambar tanpa jendela
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

KOLOM_WAJIB = ["jam", "arah", "sepeda_motor", "kendaraan_ringan", "kendaraan_berat"]
KOLOM_KENDARAAN = ["sepeda_motor", "kendaraan_ringan", "kendaraan_berat"]
NAMA_JENIS = {"sepeda_motor": "Sepeda motor",
              "kendaraan_ringan": "Kendaraan ringan",
              "kendaraan_berat": "Kendaraan berat"}
DURASI_BAWAAN_MENIT = 60                   # asumsi: 1 baris = 1 jam pengamatan


# --------------------------------------------------------------------------
# Fungsi pendukung
# --------------------------------------------------------------------------
def fmt_angka(n):
    """Memformat bilangan bulat dengan pemisah ribuan titik (kend)."""
    return f"{int(round(n)):,}".replace(",", ".")


def fmt_desimal(x, digit=2):
    """Memformat bilangan desimal dengan koma desimal (mis. 70,10)."""
    return f"{x:,.{digit}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def format_interval(jam):
    """Mengubah jam awal (jam) menjadi teks interval, mis. 17 -> '17.00-18.00'."""
    return f"{jam:02d}.00-{jam + 1:02d}.00"


def konversi_ke_arus(jumlah, durasi_menit=DURASI_BAWAAN_MENIT):
    """Mengubah jumlah kendaraan dalam satu interval menjadi arus per jam.

    Rumus: q (kend/jam) = jumlah (kend) x 60 / durasi (menit).

    Parameter:
        jumlah (float): jumlah kendaraan pada interval (kend).
        durasi_menit (float): lama interval pengamatan (menit), harus > 0.
    Mengembalikan:
        float: arus lalu lintas (kend/jam).
    """
    if durasi_menit <= 0:
        raise ValueError("Durasi interval harus lebih besar dari nol (menit).")
    return jumlah * 60.0 / durasi_menit


# --------------------------------------------------------------------------
# Fungsi utama pengolahan data
# --------------------------------------------------------------------------
def baca_csv(path):
    """Membaca berkas CSV volume lalu lintas dengan penanganan galat.

    Parameter:
        path (str): lokasi berkas CSV.
    Mengembalikan:
        pandas.DataFrame: data mentah (jumlah kendaraan dalam kend).
    Galat:
        FileNotFoundError: berkas tidak ada.
        ValueError: berkas kosong atau formatnya tidak dapat dibaca.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"Berkas '{path}' tidak ditemukan. Periksa nama dan lokasi berkas.")
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        raise ValueError(f"Berkas '{path}' kosong (tidak berisi data).")
    except (pd.errors.ParserError, UnicodeDecodeError) as galat:
        raise ValueError(f"Format CSV '{path}' tidak dapat dibaca: {galat}")


def validasi_data(df):
    """Memeriksa dan membersihkan data masukan.

    Pemeriksaan: nama kolom wajib, data kosong, nilai numerik dan bulat,
    nilai tidak negatif, jam pada rentang 0-23 (jam), dan isi kolom arah.

    Parameter:
        df (pandas.DataFrame): data mentah (kend).
    Mengembalikan:
        pandas.DataFrame: salinan data valid (kolom bertipe int64; arah huruf kecil).
    Galat:
        ValueError: dengan pesan yang menjelaskan jenis dan lokasi kesalahan.
    """
    df = df.copy()
    df.columns = [str(k).strip().lower().replace(" ", "_") for k in df.columns]

    kolom_hilang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kolom_hilang:
        raise ValueError("Kolom wajib tidak ditemukan: " + ", ".join(kolom_hilang))
    if df.empty:
        raise ValueError("Data kosong: tidak ada baris yang dapat diproses.")

    for kolom in ["jam"] + KOLOM_KENDARAAN:
        angka = pd.to_numeric(df[kolom], errors="coerce")
        if angka.isna().any():
            baris = (angka[angka.isna()].index[:5] + 2).tolist()   # +2: header & indeks 0
            raise ValueError(f"Kolom '{kolom}' berisi nilai kosong atau bukan angka "
                             f"(baris CSV ke-{', '.join(map(str, baris))}).")
        if (angka % 1 != 0).any():
            raise ValueError(f"Kolom '{kolom}' harus berupa bilangan bulat.")
        if (angka < 0).any():
            raise ValueError(f"Kolom '{kolom}' berisi nilai negatif.")
        df[kolom] = angka.astype("int64")

    if ((df["jam"] < 0) | (df["jam"] > 23)).any():
        raise ValueError("Kolom 'jam' harus berada pada rentang 0-23.")

    if df["arah"].isna().any() or (df["arah"].astype(str).str.strip() == "").any():
        raise ValueError("Kolom 'arah' berisi nilai kosong.")
    df["arah"] = df["arah"].astype(str).str.strip().str.lower()
    return df


def hitung_total(df):
    """Menghitung total kendaraan per baris.

    Rumus: total (kend) = sepeda_motor + kendaraan_ringan + kendaraan_berat.

    Parameter:
        df (pandas.DataFrame): data valid (kend).
    Mengembalikan:
        pandas.DataFrame: salinan data dengan kolom 'total' (kend).
    """
    df = df.copy()
    df["total"] = df[KOLOM_KENDARAAN].sum(axis=1)
    return df


def rekap_per_jam(df):
    """Merekap total kendaraan per jam untuk tiap arah dan gabungan.

    Baris dengan pasangan jam-arah sama dijumlahkan (aggfunc='sum') sehingga
    kategori tidak tergandakan.

    Parameter:
        df (pandas.DataFrame): data dengan kolom 'total' (kend).
    Mengembalikan:
        pandas.DataFrame: indeks jam (jam); kolom tiap arah dan 'gabungan' (kend/jam).
    """
    urutan_arah = list(pd.unique(df["arah"]))
    rekap = df.pivot_table(index="jam", columns="arah", values="total",
                           aggfunc="sum", fill_value=0)
    rekap = rekap[urutan_arah]
    rekap.columns.name = None
    rekap["gabungan"] = rekap.sum(axis=1)
    return rekap


def hitung_komposisi(df):
    """Menghitung jumlah dan persentase tiap jenis kendaraan.

    Rumus: persen_i (%) = jumlah_i (kend) / jumlah seluruh kendaraan (kend) x 100.

    Parameter:
        df (pandas.DataFrame): data valid (kend).
    Mengembalikan:
        pandas.DataFrame: kolom jenis_kendaraan, jumlah (kend), persen (%).
    Galat:
        ValueError: bila jumlah seluruh kendaraan nol.
    """
    jumlah = df[KOLOM_KENDARAAN].sum().to_numpy()
    total = jumlah.sum()
    if total == 0:
        raise ValueError("Jumlah seluruh kendaraan nol; komposisi tidak dapat dihitung.")
    persen = np.round(jumlah / total * 100.0, 2)
    return pd.DataFrame({"jenis_kendaraan": [NAMA_JENIS[k] for k in KOLOM_KENDARAAN],
                         "jumlah": jumlah, "persen": persen})


def cari_jam_puncak(rekap, kolom="gabungan"):
    """Mencari jam dengan volume tertinggi pada satu kolom rekap.

    Parameter:
        rekap (pandas.DataFrame): hasil rekap_per_jam() (kend/jam).
        kolom (str): 'gabungan' atau nama arah.
    Mengembalikan:
        tuple: (jam awal interval [jam], volume puncak [kend/jam]).
    """
    nilai = rekap[kolom].to_numpy()
    posisi = int(np.argmax(nilai))
    return int(rekap.index[posisi]), int(nilai[posisi])


# --------------------------------------------------------------------------
# Kelas
# --------------------------------------------------------------------------
class AnalisisLaluLintas:
    """Mewakili satu set data volume lalu lintas (jam, arah, jenis kendaraan).

    Atribut:
        data (DataFrame)        : data valid + kolom total (kend).
        durasi_menit (float)    : durasi tiap interval pengamatan (menit).
        rekap (DataFrame)       : volume per jam, per arah, dan gabungan (kend/jam).
        komposisi (DataFrame)   : jumlah (kend) dan persentase (%) tiap jenis.
        per_arah (DataFrame)    : jumlah tiap jenis kendaraan per arah (kend).
        puncak (dict)           : jam puncak gabungan dan per arah (jam, kend/jam).
        faktor_k (float)        : volume jam puncak / total pengamatan (%).
    """

    def __init__(self, df, durasi_menit=DURASI_BAWAAN_MENIT):
        """Membuat objek dari DataFrame mentah; data langsung divalidasi."""
        self.durasi_menit = durasi_menit
        self.data = hitung_total(validasi_data(df))
        self.jumlah_duplikat = int(self.data.duplicated(["jam", "arah"]).sum())
        self.rekap = None
        self.komposisi = None
        self.per_arah = None
        self.puncak = {}
        self.faktor_k = None

    @classmethod
    def dari_csv(cls, path, durasi_menit=DURASI_BAWAAN_MENIT):
        """Membuat objek langsung dari berkas CSV (path: str)."""
        return cls(baca_csv(path), durasi_menit)

    def hitung(self):
        """Menjalankan seluruh perhitungan dan menyimpan hasilnya di atribut."""
        self.rekap = rekap_per_jam(self.data)
        self.komposisi = hitung_komposisi(self.data)
        self.per_arah = self.data.groupby("arah", sort=False)[KOLOM_KENDARAAN].sum()
        for kolom in self.rekap.columns:                       # gabungan + tiap arah
            jam, vol = cari_jam_puncak(self.rekap, kolom)
            self.puncak[kolom] = (jam, int(konversi_ke_arus(vol, self.durasi_menit)))
        total = int(self.data["total"].sum())
        self.faktor_k = self.puncak["gabungan"][1] / total * 100.0
        return self

    def total_seluruh(self):
        """Jumlah seluruh kendaraan pada data (kend)."""
        return int(self.data["total"].sum())

    def ringkasan_teks(self):
        """Mengembalikan ringkasan hasil sebagai teks (list baris)."""
        arah_list = [k for k in self.rekap.columns if k != "gabungan"]
        baris = ["=" * 62, "RINGKASAN ANALISIS VOLUME LALU LINTAS", "=" * 62,
                 f"Jumlah baris data          : {len(self.data)}",
                 f"Jumlah jam teramati        : {self.rekap.shape[0]} jam",
                 f"Arah                       : {', '.join(arah_list)}",
                 f"Durasi interval (asumsi)   : {fmt_desimal(self.durasi_menit, 0)} menit",
                 f"Total seluruh kendaraan    : {fmt_angka(self.total_seluruh())} kend"]
        for arah in arah_list:
            baris.append(f"  Total arah {arah:<11}: {fmt_angka(self.rekap[arah].sum())} kend")
        rata = float(np.mean(self.rekap["gabungan"].to_numpy()))
        baris += [f"Rata-rata volume gabungan  : {fmt_desimal(rata)} kend/jam",
                  "", "Komposisi jenis kendaraan:"]
        for _, r in self.komposisi.iterrows():
            baris.append(f"  {r.jenis_kendaraan:<18}: {fmt_angka(r.jumlah):>7} kend "
                         f"({fmt_desimal(r.persen)}%)")
        baris += ["", "Jam puncak:"]
        for kolom, (jam, vol) in self.puncak.items():
            baris.append(f"  {kolom:<10}: {format_interval(jam)} = {fmt_angka(vol)} kend/jam")
        baris.append(f"Faktor-K (puncak/total)     : {fmt_desimal(self.faktor_k)} %")
        if self.jumlah_duplikat:
            baris.append(f"Catatan: {self.jumlah_duplikat} baris jam-arah berulang telah digabung.")
        return baris

    def simpan_csv(self, folder):
        """Menyimpan tiga berkas CSV hasil perhitungan ke folder (str)."""
        os.makedirs(folder, exist_ok=True)
        berkas = {}
        hasil = self.data[["jam", "arah"] + KOLOM_KENDARAAN + ["total"]]
        berkas["hasil_volume_lalu_lintas.csv"] = hasil
        rekap = self.rekap.reset_index()
        rekap.insert(1, "interval", [format_interval(j) for j in rekap["jam"]])
        berkas["rekap_per_jam.csv"] = rekap
        berkas["ringkasan_komposisi.csv"] = self.komposisi
        for nama, tabel in berkas.items():
            tabel.to_csv(os.path.join(folder, nama), index=False)
        return list(berkas)

    def buat_grafik(self, folder):
        """Membuat dan menyimpan dua grafik Matplotlib (PNG) ke folder (str)."""
        os.makedirs(folder, exist_ok=True)
        sumbu_ribuan = FuncFormatter(lambda v, _: fmt_angka(v))
        arah_list = [k for k in self.rekap.columns if k != "gabungan"]

        # Grafik 1: volume per jam
        fig, ax = plt.subplots(figsize=(10, 5.6))
        jam = self.rekap.index.to_numpy()
        for arah in arah_list:
            ax.plot(jam, self.rekap[arah], marker="o", ms=3.5, lw=1.6,
                    label=f"Arah {arah}")
        ax.plot(jam, self.rekap["gabungan"], marker="s", ms=4, lw=2.4,
                color="black", label="Gabungan")
        jam_p, vol_p = self.puncak["gabungan"]
        ax.scatter([jam_p], [vol_p], s=170, facecolors="none", edgecolors="red",
                   linewidths=2, zorder=5)
        ax.annotate(f"Puncak {format_interval(jam_p)}\n{fmt_angka(vol_p)} kend/jam",
                    xy=(jam_p, vol_p), xytext=(jam_p - 8.5, vol_p + 220),
                    arrowprops=dict(arrowstyle="->", color="red"), color="red")
        ax.set_title("Volume Lalu Lintas per Jam menurut Arah (Data Ilustratif)")
        ax.set_xlabel("Jam (awal interval 1 jam, 0-23)")
        ax.set_ylabel("Volume lalu lintas (kend/jam)")
        ax.set_xticks(range(0, 24))
        ax.yaxis.set_major_formatter(sumbu_ribuan)
        ax.set_ylim(0, vol_p * 1.18)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper left")
        fig.tight_layout()
        fig.savefig(os.path.join(folder, "grafik_volume_per_jam.png"), dpi=200)
        plt.close(fig)

        # Grafik 2: komposisi jenis kendaraan per arah
        fig, ax = plt.subplots(figsize=(8.5, 5.6))
        x = np.arange(len(KOLOM_KENDARAAN))
        lebar = 0.8 / len(arah_list)
        for i, arah in enumerate(arah_list):
            nilai = self.per_arah.loc[arah, KOLOM_KENDARAAN].to_numpy()
            batang = ax.bar(x + (i - (len(arah_list) - 1) / 2) * lebar, nilai,
                            lebar, label=f"Arah {arah}")
            for b, v in zip(batang, nilai):
                ax.text(b.get_x() + b.get_width() / 2, v, fmt_angka(v),
                        ha="center", va="bottom", fontsize=9)
        ax.set_xticks(x)
        ax.set_xticklabels([NAMA_JENIS[k] for k in KOLOM_KENDARAAN])
        ax.set_title("Komposisi Jenis Kendaraan per Arah, 24 Jam (Data Ilustratif)")
        ax.set_xlabel("Jenis kendaraan (kategori)")
        ax.set_ylabel("Jumlah kendaraan (kend)")
        ax.yaxis.set_major_formatter(sumbu_ribuan)
        ax.set_ylim(0, self.per_arah.to_numpy().max() * 1.15)
        teks = "Komposisi gabungan:\n" + "\n".join(
            f"{r.jenis_kendaraan}: {fmt_desimal(r.persen)}%"
            for _, r in self.komposisi.iterrows())
        ax.text(0.98, 0.95, teks, transform=ax.transAxes, ha="right", va="top",
                fontsize=9, bbox=dict(boxstyle="round", fc="white", ec="gray"))
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend(loc="center right")
        fig.tight_layout()
        fig.savefig(os.path.join(folder, "grafik_komposisi_kendaraan.png"), dpi=200)
        plt.close(fig)
        return ["grafik_volume_per_jam.png", "grafik_komposisi_kendaraan.png"]

    def jalankan(self, folder):
        """Menghitung, mencetak ringkasan, menyimpan CSV dan grafik (folder: str)."""
        self.hitung()
        print("\n".join(self.ringkasan_teks()))
        berkas = self.simpan_csv(folder) + self.buat_grafik(folder)
        print("\nBerkas keluaran di folder '" + folder + "':")
        for nama in berkas:
            print("  -", nama)
        return berkas


# --------------------------------------------------------------------------
# Program utama
# --------------------------------------------------------------------------
def main(argumen=None):
    """Titik masuk program; mengembalikan 0 bila sukses dan 1 bila ada galat."""
    pengurai = argparse.ArgumentParser(description="Analisis volume lalu lintas dari CSV.")
    pengurai.add_argument("berkas", nargs="?", default="contoh_volume_lalu_lintas.csv",
                          help="berkas CSV masukan")
    pengurai.add_argument("--keluaran", default="hasil", help="folder keluaran")
    pengurai.add_argument("--durasi", type=float, default=DURASI_BAWAAN_MENIT,
                          help="durasi tiap interval (menit)")
    arg = pengurai.parse_args(argumen)
    try:
        AnalisisLaluLintas.dari_csv(arg.berkas, arg.durasi).jalankan(arg.keluaran)
    except FileNotFoundError as galat:
        print(f"[GALAT] {galat}", file=sys.stderr)
        return 1
    except ValueError as galat:
        print(f"[GALAT] Data tidak sah: {galat}", file=sys.stderr)
        return 1
    except OSError as galat:
        print(f"[GALAT] Gagal menulis keluaran: {galat}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
