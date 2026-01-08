import sqlite3
import os

DB_NAME = "callcenter.db"

def migrate():
    if not os.path.exists(DB_NAME):
        print(f"Banco de dados '{DB_NAME}' não encontrado.")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    columns_to_add = [
        ("total_recebidas", "INTEGER NOT NULL DEFAULT 0"),
        ("total_perdidas", "INTEGER NOT NULL DEFAULT 0"),
        ("total_recuperadas", "INTEGER NOT NULL DEFAULT 0")
    ]

    for col_name, col_type in columns_to_add:
        try:
            print(f"Adicionando coluna {col_name}...")
            cursor.execute(f"ALTER TABLE registros_chamadas ADD COLUMN {col_name} {col_type}")
            print(f"Coluna {col_name} adicionada com sucesso.")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print(f"Coluna {col_name} já existe.")
            else:
                print(f"Erro ao adicionar coluna {col_name}: {e}")

    conn.commit()
    conn.close()
    print("Migração concluída.")

if __name__ == "__main__":
    migrate()
