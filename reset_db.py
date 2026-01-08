from app import create_app
from models import db

app = create_app()

with app.app_context():
    print("Iniciando limpeza do banco de dados...")
    # Dropping all tables and recreating them is the cleanest way to remove all data and reset IDs
    db.drop_all()
    db.create_all()
    print("Banco de dados limpo com sucesso! Todos os dados foram apagados.")
    print("Agora você pode começar a incluir os dados reais.")
