import sqlite3
import os

DB_NAME = "callcenter.db"
SCHEMA_FILE = "schema.sql"

def init_db():
    if os.path.exists(DB_NAME):
        print(f"O banco de dados '{DB_NAME}' já existe. Nada a fazer.")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        with open(SCHEMA_FILE, 'r', encoding='utf-8') as f:
            schema_sql = f.read()

        print("Criando tabelas...")
        cursor.executescript(schema_sql)

        conn.commit()
        print(f"Banco de dados '{DB_NAME}' inicializado com sucesso!")

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print("Tabelas criadas:", [t[0] for t in tables])

    except sqlite3.Error as e:
        print(f"Erro ao inicializar banco de dados: {e}")

    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    init_db()
