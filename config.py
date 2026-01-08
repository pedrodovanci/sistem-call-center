import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # Conexão com o banco SQLite existente
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'callcenter.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Configurações de Debug e Teste
    DEBUG = True
    TESTING = False
