import streamlit as pd_st  # Menggunakan alias agar tidak bentrok jika ada fungsi bawaan
import sqlite3
from datetime import datetime

# --- 1. PENGATURAN HALAMAN STREAMLIT ---
pd_st.set_page_config(
    page_title="Kas Kelas Digital",
    page_icon="💰",
    layout="wide"
)

# --- 2. FUNGSI DATABASE (SQLite) ---
def get_db_connection():
    conn = sqlite3.connect('kas_kelas_streamlit.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Tabel Siswa
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS siswa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            total_bayar INTEGER DEFAULT 0
        )
    ''')
    # Tabel Transaksi
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipe TEXT NOT NULL,
            jumlah INTEGER NOT NULL,
            keterangan TEXT NOT NULL,
            tanggal TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Isi data siswa default jika masih kosong
    cursor.execute("SELECT COUNT(*) FROM siswa")
    if cursor.fetchone()[0] == 0:
        contoh_siswa = [('Budi Santoso', 0), ('Siti Aminah', 0), ('Andi Wijaya', 0), ('Rian Hidayat', 0)]
        cursor.executemany("INSERT INTO siswa (nama, total_bayar) VALUES (?, ?)", contoh_siswa)
    conn.commit()
    conn.close()

# Jalankan inisialisasi database
init_db()

# --- 3. LOGIKA BACKEND & AMBIL DATA ---
conn = get_db_connection()

# Ambil total kas masuk dan keluar
total_masuk = conn.execute("SELECT SUM(jumlah) FROM transaksi WHERE tipe='Masuk'").fetchone()[0] or 0
total_keluar = conn.execute("SELECT SUM(jumlah) FROM transaksi WHERE tipe='Keluar'").fetchone()[0] or 0
saldo_total = total_masuk - total_keluar

# Ambil daftar siswa untuk dropdown & tabel
daftar_siswa = conn.execute("SELECT * FROM siswa ORDER BY nama ASC").fetchall()
siswa_dict = {s['nama']: s['id'] for s in daftar_siswa}

# Ambil riwayat transaksi
riwayat_transaksi = conn.execute("SELECT tipe, jumlah, keterangan, tanggal FROM transaksi ORDER BY tanggal DESC").fetchall()

conn.close()

# --- 4. TAMPILAN FRONTEND (STREAMLIT) ---

# Header Aplikasi
pd_st.title("💰 Sistem Kas Kelas Digital")
pd_st.markdown("Aplikasi pencatatan keuangan kelas yang transparan, rapi, dan otomatis.")
pd_st.divider()

# KOTAK SALDO UTAMA
pd_st.metric(
    label="TOTAL SALDO KAS SEKARANG", 
    value=f"Rp {saldo_total:,.0f}".replace(",", "."),
    delta=f"Masuk: Rp {total_masuk:,.0f} | Keluar: Rp {total_keluar:,.0f}".replace(",", ".")
)
pd_st.divider()

# MEMBUAT KOLOM UNTUK INPUT TRANSAKSI (Aksi kiri dan kanan)
col1, col2 = pd_st.columns(2)

with col1:
    pd_st.subheader("📥 Setor Kas Siswa")
    with pd_st.form("form_bayar", clear_on_submit=True):
        nama_terpilih = pd_st.selectbox("Pilih Nama Siswa", options=list(siswa_dict.keys()))
        jumlah_bayar = pd_st.number_input("Jumlah Uang (Rp)", min_value=1000, step=5000, value=10000)
        submit_bayar = pd_st.form_submit_button("Simpan Pembayaran", type="primary")
        
        if submit_bayar:
            id_siswa = siswa_dict[nama_terpilih]
            conn = get_db_connection()
            # Update total bayar siswa
            conn.execute("UPDATE siswa SET total_bayar = total_bayar + ? WHERE id = ?", (jumlah_bayar, id_siswa))
            # Tambah ke log transaksi
            conn.execute("INSERT INTO transaksi (tipe, jumlah, keterangan) VALUES (?, ?, ?)",
                         ('Masuk', jumlah_bayar, f"Pembayaran kas oleh {nama_terpilih}"))
            conn.commit()
            conn.close()
            pd_st.success(f"Berhasil! {nama_terpilih} menyetor Rp {jumlah_bayar:,.0f}".replace(",", "."))
            pd_st.rerun() # Refresh halaman biar data langsung update

with col2:
    pd_st.subheader("📤 Catat Pengeluaran Kelas")
    with pd_st.form("form_keluar", clear_on_submit=True):
        keterangan_keluar = pd_st.text_input("Keterangan Keperluan", placeholder="Contoh: Beli spidol & sapu baru")
        jumlah_keluar = pd_st.number_input("Jumlah Pengeluaran (Rp)", min_value=1000, step=5000, value=20000)
        submit_keluar = pd_st.form_submit_button("Catat Pengeluaran", type="secondary")
        
        if submit_keluar:
            if keterangan_keluar.strip() == "":
                pd_st.error("Keterangan pengeluaran tidak boleh kosong!")
            else:
                conn = get_db_connection()
                # Tambah ke log transaksi
                conn.execute("INSERT INTO transaksi (tipe, jumlah, keterangan) VALUES (?, ?, ?)",
                             ('Keluar', jumlah_keluar, keterangan_keluar))
                conn.commit()
                conn.close()
                pd_st.success(f"Berhasil mencatat pengeluaran: Rp {jumlah_keluar:,.0f}".replace(",", "."))
                pd_st.rerun()

pd_st.divider()

# MEMBUAT KOLOM UNTUK TABEL DATA
col_tabel1, col_tabel2 = pd_st.columns(2)

with col_tabel1:
    pd_st.subheader("👥 Tabungan Per Siswa")
    # Format data siswa ke bentuk list agar mudah dibaca Streamlit
    data_siswa_tabel = [{"Nama Siswa": s['nama'], "Total Bayar": f"Rp {s['total_bayar']:,.0f}".replace(",", ".")} for s in daftar_siswa]
    pd_st.table(data_siswa_tabel)

with col_tabel2:
    pd_st.subheader("📜 Riwayat Transaksi")
    if not riwayat_transaksi:
        pd_st.info("Belum ada transaksi.")
    else:
        data_transaksi_tabel = []
        for t in riwayat_transaksi:
            simbol = "🟢 [MASUK]" if t['tipe'] == 'Masuk' else "🔴 [KELUAR]"
            data_transaksi_tabel.append({
                "Jenis": simbol,
                "Keterangan": t['keterangan'],
                "Nominal": f"Rp {t['jumlah']:,.0f}".replace(",", ".")
            })
        pd_st.dataframe(data_transaksi_tabel, use_container_width=True)