import psycopg2
from tabulate import tabulate
from koneksi import get_koneksi

def login_admin():
    print("\n=== LOGIN ADMIN ===")
    username = input("Username : ").strip()
    password = input("Password : ").strip()

    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("SELECT admin_id, nama_admin FROM admin WHERE username = %s AND password = %s", (username, password))
    admin = cur.fetchone()
    cur.close()
    conn.close()

    if not admin:
        print("[!] Login gagal! Username atau password Admin salah.")
        return

    print(f"\n[v] Selamat datang, Admin {admin[1]}!")
    menu_admin()

def tampilkan_semua_produk():
    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        SELECT produk_id, kode_produk, nama_produk, kategori_produk, supplier,
               satuan, harga_jual, stok_produk, tanggal_kedaluwarsa, status_produk
        FROM produk
        ORDER BY produk_id ASC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    headers = ["ID", "Kode", "Nama Produk", "Kategori", "Supplier", "Satuan", "Harga", "Stok", "Kedaluwarsa", "Status"]
    print("\n=== DATA PRODUK AGROINDUSTRI ===")
    print(tabulate(rows, headers=headers, tablefmt="grid") if rows else "[!] Data produk kosong.")

def kelola_produk():
    while True:
        print("\n--- KELOLA DATA PRODUK AGROINDUSTRI ---")
        print("1. Lihat Semua Produk")
        print("2. Tambah Produk Baru")
        print("3. Ubah Data / Status Kelayakan Produk")
        print("4. Hapus Produk")
        print("0. Kembali")
        pilih = input("Pilih submenu (0-4): ").strip()

        if pilih == "1":
            tampilkan_semua_produk()

        elif pilih == "2":
            print("\n-- Tambah Produk Baru --")
            kode = input("Kode Produk (misal PRD004)         : ").strip().upper()
            nama = input("Nama Produk                        : ").strip()
            kategori = input("Kategori (Benih/Pupuk/Olahan Tani) : ").strip()
            supplier = input("Nama Supplier                      : ").strip()
            satuan = input("Satuan (Sak/Karung/Pouch/Botol)    : ").strip()
            try:
                harga = int(input("Harga Jual (Rp)                    : "))
                stok = int(input("Jumlah Stok                        : "))
            except ValueError:
                print("[!] Harga dan stok harus berupa angka.")
                continue
            tgl_exp = input("Tanggal Kedaluwarsa (YYYY-MM-DD)   : ").strip()
            status = input("Status (Tersedia / Tidak Layak)    : ").strip() or "Tersedia"

            conn = get_koneksi()
            if not conn:
                continue
            cur = conn.cursor()
            try:
                cur.execute("""
                    INSERT INTO produk (
                        kode_produk, nama_produk, kategori_produk, supplier,
                        satuan, harga_jual, stok_produk, tanggal_kedaluwarsa, status_produk
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (kode, nama, kategori, supplier, satuan, harga, stok, tgl_exp, status))
                conn.commit()
                print("[v] Produk baru berhasil ditambahkan.")
            except Exception as e:
                conn.rollback()
                print(f"[!] Gagal menambah produk (cek format tanggal/kode unik): {e}")
            finally:
                cur.close()
                conn.close()

        elif pilih == "3":
            tampilkan_semua_produk()
            kode = input("\nMasukkan Kode Produk yang akan diubah: ").strip().upper()
            conn = get_koneksi()
            if not conn:
                continue
            cur = conn.cursor()
            cur.execute("SELECT nama_produk, harga_jual, stok_produk, tanggal_kedaluwarsa, status_produk FROM produk WHERE kode_produk = %s", (kode,))
            data = cur.fetchone()
            if not data:
                print("[!] Kode produk tidak ditemukan.")
                cur.close()
                conn.close()
                continue

            print(f"Data saat ini -> Nama: {data[0]} | Harga: {data[1]} | Stok: {data[2]} | Exp: {data[3]} | Status: {data[4]}")
            print("(Tekan Enter jika tidak ingin mengubah bagian tersebut)")
            harga_baru = input("Harga Jual Baru                  : ").strip()
            stok_baru = input("Stok Baru                        : ").strip()
            exp_baru = input("Tanggal Kedaluwarsa (YYYY-MM-DD) : ").strip()
            status_baru = input("Status (Tersedia / Tidak Layak)  : ").strip()

            harga_final = int(harga_baru) if harga_baru.isdigit() else data[1]
            stok_final = int(stok_baru) if stok_baru.isdigit() else data[2]
            exp_final = exp_baru if exp_baru else data[3]
            status_final = status_baru if status_baru in ["Tersedia", "Tidak Layak"] else data[4]

            try:
                cur.execute("""
                    UPDATE produk
                    SET harga_jual = %s, stok_produk = %s, tanggal_kedaluwarsa = %s, status_produk = %s
                    WHERE kode_produk = %s
                """, (harga_final, stok_final, exp_final, status_final, kode))
                conn.commit()
                print("[v] Data produk berhasil diperbarui.")
            except Exception as e:
                conn.rollback()
                print(f"[!] Gagal memperbarui produk: {e}")
            finally:
                cur.close()
                conn.close()

        elif pilih == "4":
            tampilkan_semua_produk()
            kode = input("\nMasukkan Kode Produk yang akan dihapus: ").strip().upper()
            conn = get_koneksi()
            if not conn:
                continue
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM produk WHERE kode_produk = %s", (kode,))
                if cur.rowcount > 0:
                    conn.commit()
                    print("[v] Produk berhasil dihapus.")
                else:
                    print("[!] Kode produk tidak ditemukan.")
            except psycopg2.IntegrityError:
                conn.rollback()
                print("[!] Produk tidak dapat dihapus karena sudah tercatat pada riwayat transaksi. Ubah status menjadi 'Tidak Layak'.")
            finally:
                cur.close()
                conn.close()

        elif pilih == "0":
            break
        else:
            print("[!] Pilihan tidak valid.")

def cek_peringatan_dini():
    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()
    # Filter stok < 50 unit atau masa kedaluwarsa < 90 hari
    cur.execute("""
        SELECT kode_produk, nama_produk, stok_produk, tanggal_kedaluwarsa,
               (tanggal_kedaluwarsa - CURRENT_DATE) AS sisa_hari, status_produk
        FROM produk
        WHERE stok_produk < 50 OR (tanggal_kedaluwarsa - CURRENT_DATE) < 90
        ORDER BY sisa_hari ASC, stok_produk ASC
    """)
    rows = cur.fetchall()

    print("\n=== PERINGATAN DINI (STOK < 50 ATAU KEDALUWARSA < 90 HARI) ===")
    if not rows:
        print("[v] Semua produk dalam kondisi stok aman dan jauh dari masa kedaluwarsa.")
        cur.close()
        conn.close()
        return

    headers = ["Kode", "Nama Produk", "Sisa Stok", "Tgl Kedaluwarsa", "Sisa Hari", "Status"]
    print(tabulate(rows, headers=headers, tablefmt="grid"))

    ubah = input("\nUbah status produk menjadi 'Tidak Layak'? (y/n): ").strip().lower()
    if ubah == "y":
        kode = input("Masukkan Kode Produk: ").strip().upper()
        cur.execute("UPDATE produk SET status_produk = 'Tidak Layak' WHERE kode_produk = %s", (kode,))
        if cur.rowcount > 0:
            conn.commit()
            print(f"[v] Status produk {kode} berhasil diubah menjadi 'Tidak Layak'.")
        else:
            print("[!] Kode produk tidak ditemukan.")

    cur.close()
    conn.close()

def konfirmasi_transaksi():
    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        SELECT t.id_transaksi, t.kode_transaksi, t.nama_pembeli, p.nama_produk,
               t.jumlah_beli, t.total_harga, t.waktu_transaksi, t.status_transaksi
        FROM transaksi t
        JOIN produk p ON t.produk_id = p.produk_id
        ORDER BY t.id_transaksi DESC
    """)
    rows = cur.fetchall()

    print("\n=== DAFTAR TRANSAKSI MASUK ===")
    if not rows:
        print("[!] Belum ada transaksi masuk.")
        cur.close()
        conn.close()
        return

    headers = ["ID", "Kode Transaksi", "Nama Pembeli", "Produk", "Jumlah", "Total (Rp)", "Waktu", "Status"]
    print(tabulate(rows, headers=headers, tablefmt="grid"))

    kode_trx = input("\nMasukkan Kode Transaksi yang akan diproses (Enter untuk batal): ").strip().upper()
    if not kode_trx:
        cur.close()
        conn.close()
        return

    cur.execute("SELECT id_transaksi, produk_id, jumlah_beli, status_transaksi FROM transaksi WHERE kode_transaksi = %s", (kode_trx,))
    trx = cur.fetchone()
    if not trx:
        print("[!] Kode transaksi tidak ditemukan.")
        cur.close()
        conn.close()
        return

    id_trx, produk_id, jumlah_beli, status_lama = trx
    if status_lama in ["Berhasil", "Ditolak"]:
        print(f"[!] Transaksi ini sudah berstatus '{status_lama}' dan tidak dapat diubah lagi.")
        cur.close()
        conn.close()
        return

    print("Pilih Status Baru:")
    print("1. Diproses")
    print("2. Berhasil")
    print("3. Ditolak (Stok otomatis dikembalikan)")
    opsi = input("Pilihan (1-3): ").strip()

    status_map = {"1": "Diproses", "2": "Berhasil", "3": "Ditolak"}
    if opsi not in status_map:
        print("[!] Pilihan status tidak valid.")
        cur.close()
        conn.close()
        return

    status_baru = status_map[opsi]
    cur.execute("UPDATE transaksi SET status_transaksi = %s WHERE id_transaksi = %s", (status_baru, id_trx))

    # Pengembalian stok otomatis jika pesanan Ditolak
    if status_baru == "Ditolak":
        cur.execute("UPDATE produk SET stok_produk = stok_produk + %s WHERE produk_id = %s", (jumlah_beli, produk_id))
        print(f"[v] Transaksi {kode_trx} DITOLAK. Stok sejumlah {jumlah_beli} unit telah dikembalikan.")
    else:
        print(f"[v] Status transaksi {kode_trx} diperbarui menjadi '{status_baru}'.")

    conn.commit()
    cur.close()
    conn.close()

def laporan_transaksi():
    conn = get_koneksi()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        SELECT t.id_transaksi, t.kode_transaksi, t.nama_pembeli, p.nama_produk,
               t.jumlah_beli, t.total_harga, t.metode_pembayaran, t.rekening_tujuan_toko,
               t.waktu_transaksi, t.status_transaksi
        FROM transaksi t
        JOIN produk p ON t.produk_id = p.produk_id
        ORDER BY t.id_transaksi ASC
    """)
    rows = cur.fetchall()

    cur.execute("SELECT COALESCE(SUM(total_harga), 0) FROM transaksi WHERE status_transaksi = 'Berhasil'")
    total_pendapatan = cur.fetchone()[0]
    cur.close()
    conn.close()

    print("\n=== LAPORAN RIWAYAT TRANSAKSI PENJUALAN ===")
    if not rows:
        print("[!] Belum ada riwayat transaksi.")
        return

    headers = ["ID", "Kode Trx", "Pembeli", "Produk", "Qty", "Total (Rp)", "Metode", "Rekening Tujuan", "Waktu", "Status"]
    print(tabulate(rows, headers=headers, tablefmt="grid"))
    print(f"\nTotal Pendapatan (Status Berhasil): Rp {total_pendapatan:,}")

def menu_admin():
    while True:
        print("\n==========================================")
        print("                MENU ADMIN                ")
        print("==========================================")
        print("1. Kelola Data Produk Agroindustri")
        print("2. Cek Peringatan Dini Stok & Kedaluwarsa")
        print("3. Konfirmasi Transaksi Masuk")
        print("4. Laporan Riwayat Transaksi")
        print("0. Logout")
        pilihan = input("Pilih menu (0-4): ").strip()

        if pilihan == "1":
            kelola_produk()
        elif pilihan == "2":
            cek_peringatan_dini()
        elif pilihan == "3":
            konfirmasi_transaksi()
        elif pilihan == "4":
            laporan_transaksi()
        elif pilihan == "0":
            print("[v] Logout berhasil.")
            break
        else:
            print("[!] Pilihan tidak valid.")
