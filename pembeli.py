from datetime import datetime, date
from tabulate import tabulate
from koneksi import get_koneksi

def lihat_katalog():
    conn = get_koneksi()
    if not conn:
        return False
    cur = conn.cursor()
    # Hanya menampilkan produk berstatus Tersedia, stok > 0, dan belum kedaluwarsa
    cur.execute("""
        SELECT kode_produk, nama_produk, kategori_produk, supplier, satuan, harga_jual, stok_produk
        FROM produk
        WHERE status_produk = 'Tersedia' AND stok_produk > 0 AND tanggal_kedaluwarsa > CURRENT_DATE
        ORDER BY produk_id ASC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    print("\n=== KATALOG PRODUK AGROINDUSTRI (LAYAK JUAL) ===")
    if not rows:
        print("[!] Belum ada produk yang tersedia saat ini.")
        return False

    headers = ["Kode", "Nama Produk", "Kategori", "Supplier", "Satuan", "Harga (Rp)", "Stok"]
    print(tabulate(rows, headers=headers, tablefmt="grid"))
    return True

def beli_langsung():
    if not lihat_katalog():
        return

    kode = input("\nMasukkan Kode Produk yang ingin dibeli : ").strip().upper()
    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()

    cur.execute("""
        SELECT produk_id, kode_produk, nama_produk, harga_jual, stok_produk, tanggal_kedaluwarsa, status_produk
        FROM produk
        WHERE kode_produk = %s
    """, (kode,))
    produk = cur.fetchone()

    if not produk:
        print("[!] Kode produk tidak ditemukan.")
        cur.close()
        conn.close()
        return

    produk_id, kode_produk, nama_produk, harga_satuan, stok_produk, tgl_exp, status_produk = produk

    if status_produk != "Tersedia" or stok_produk <= 0 or tgl_exp <= date.today():
        print("[!] Produk sedang tidak tersedia atau sudah melewati batas kelayakan.")
        cur.close()
        conn.close()
        return

    try:
        jumlah_beli = int(input(f"Masukkan Jumlah Beli (maks. {stok_produk})    : "))
        if jumlah_beli <= 0 or jumlah_beli > stok_produk:
            print("[!] Jumlah pembelian tidak valid atau melebihi stok tersedia.")
            cur.close()
            conn.close()
            return
    except ValueError:
        print("[!] Jumlah beli harus berupa angka.")
        cur.close()
        conn.close()
        return

    nama_pembeli = input("Masukkan Nama Pembeli                   : ").strip()
    if not nama_pembeli:
        print("[!] Nama pembeli tidak boleh kosong.")
        cur.close()
        conn.close()
        return

    # Ambil data rekening/debit tujuan toko dari tabel admin
    cur.execute("SELECT nama_bank_toko, no_rekening_toko, atas_nama_rekening FROM admin LIMIT 1")
    rekening = cur.fetchone()
    if not rekening:
        print("[!] Data rekening toko belum diatur oleh Admin di database.")
        cur.close()
        conn.close()
        return

    nama_bank, no_rek, atas_nama = rekening
    rekening_tujuan = f"{nama_bank} - {no_rek} (a.n. {atas_nama})"
    total_harga = harga_satuan * jumlah_beli

    print("\n--- RINCIAN PEMBAYARAN DEBIT ---")
    print(f"Nama Pembeli      : {nama_pembeli}")
    print(f"Produk            : {nama_produk} ({jumlah_beli} x Rp {harga_satuan:,})")
    print(f"Total Pembayaran  : Rp {total_harga:,}")
    print(f"Metode Pembayaran : Debit")
    print(f"Rekening Tujuan   : {rekening_tujuan}")
    print("--------------------------------")

    konfirmasi = input("Sudah melakukan transfer Debit ke rekening di atas? (y/n): ").strip().lower()
    if konfirmasi != "y":
        print("[!] Transaksi dibatalkan.")
        cur.close()
        conn.close()
        return

    # Buat Kode Transaksi Unik (Contoh: TRX-20261124-001)
    cur.execute("SELECT COALESCE(MAX(id_transaksi), 0) + 1 FROM transaksi")
    urutan = cur.fetchone()[0]
    kode_transaksi = f"TRX-{datetime.now().strftime('%Y%m%d')}-{urutan:03d}"

    cur.execute("""
        INSERT INTO transaksi (
            kode_transaksi, nama_pembeli, produk_id, jumlah_beli, harga_satuan,
            total_harga, metode_pembayaran, rekening_tujuan_toko, status_transaksi
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        kode_transaksi, nama_pembeli, produk_id, jumlah_beli, harga_satuan,
        total_harga, "Debit", rekening_tujuan, "Menunggu Konfirmasi"
    ))

    cur.execute("UPDATE produk SET stok_produk = stok_produk - %s WHERE produk_id = %s", (jumlah_beli, produk_id))
    conn.commit()
    cur.close()
    conn.close()

    print("\n[v] Pembelian berhasil dicatat!")
    print(f"    KODE TRANSAKSI ANDA : {kode_transaksi}")
    print("    Simpan kode ini untuk mengecek status konfirmasi pesanan Anda.")

def cek_status_transaksi():
    kode_trx = input("\nMasukkan Kode Transaksi Anda (contoh: TRX-20261124-001): ").strip().upper()
    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()

    cur.execute("""
        SELECT t.kode_transaksi, t.nama_pembeli, p.nama_produk, t.jumlah_beli,
               t.total_harga, t.metode_pembayaran, t.rekening_tujuan_toko, t.status_transaksi
        FROM transaksi t
        JOIN produk p ON t.produk_id = p.produk_id
        WHERE t.kode_transaksi = %s
    """, (kode_trx,))
    hasil = cur.fetchone()
    cur.close()
    conn.close()

    if not hasil:
        print("[!] Kode transaksi tidak ditemukan. Pastikan penulisan sudah benar.")
        return

    headers = [
        "Kode Transaksi", "Nama Pembeli", "Nama Produk", "Jumlah",
        "Total Harga (Rp)", "Metode", "Rekening Tujuan", "Status"
    ]
    print("\n=== STATUS TRANSAKSI PEMBELIAN ===")
    print(tabulate([hasil], headers=headers, tablefmt="grid"))

def menu_pembeli():
    while True:
        print("\n==========================================")
        print("               MENU PEMBELI               ")
        print("==========================================")
        print("1. Lihat Daftar Produk Tersedia")
        print("2. Lakukan Pembelian Langsung (Debit)")
        print("3. Cek Status Transaksi")
        print("0. Kembali ke Menu Awal")
        pilihan = input("Pilih menu (0-3): ").strip()

        if pilihan == "1":
            lihat_katalog()
        elif pilihan == "2":
            beli_langsung()
        elif pilihan == "3":
            cek_status_transaksi()
        elif pilihan == "0":
            break
        else:
            print("[!] Pilihan tidak valid.")
