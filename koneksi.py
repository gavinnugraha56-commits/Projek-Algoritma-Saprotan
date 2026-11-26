import psycopg2

def get_koneksi():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="db_Saprotan",
            user="postgres",
            password="Gavin_aj23",
            port="5432"
        )
        return conn
    except Exception as e:
        print(f"\n[!] Gagal terhubung ke database PostgreSQL: {e}")
        return None