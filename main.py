from pembeli import menu_pembeli
from admin import login_admin

def main():
    while True:
        print("\n====================================================")
        print("  SISTEM STOK & PENJUALAN AGROINDUSTRI (KELOMPOK 6) ")
        print("====================================================")
        print("1. Masuk sebagai Pembeli (Akses Langsung)")
        print("2. Login Admin")
        print("0. Keluar")
        pilihan = input("Pilih menu (0-2): ").strip()

        if pilihan == "1":
            menu_pembeli()
        elif pilihan == "2":
            login_admin()
        elif pilihan == "0":
            print("\nTerima kasih telah menggunakan aplikasi Agroindustri.")
            break
        else:
            print("[!] Pilihan tidak valid, silakan masukkan angka 0, 1, atau 2.")

if __name__ == "__main__":
    main()
