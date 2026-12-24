
from sqlalchemy import text
from database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version();"))
        version = result.fetchone()

        print("KONEKSI BERHASIL!")
        print("Versi PostgreSQL:")
        print(version[0])

except Exception as e:
    print("KONEKSI GAGAL!")
    print("Pesan error:", e)