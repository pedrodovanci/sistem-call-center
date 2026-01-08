from app import create_app
from models import db, RegistroChamadas, Setor, Atendente

app = create_app()

with app.app_context():
    print("--- Setores ---")
    setores = Setor.query.all()
    for s in setores:
        print(f"ID: {s.id}, Nome: {s.nome}")

    print("\n--- Registros de Chamadas ---")
    registros = RegistroChamadas.query.all()
    for r in registros:
        print(f"ID: {r.id}, Data: {r.data}, Setor ID: {r.setor_id}, Atendente ID: {r.atendente_id}")
        print(f"   Consultas: {r.atendidas_consultas} (A) / {r.desistentes_consultas} (D)")
