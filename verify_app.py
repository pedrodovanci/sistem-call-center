import requests
import time
import subprocess
import sys

def test_app():
    print("--- Iniciando Teste de Integração (App Flask + SQLite) ---")
    
    # Iniciar a aplicação em background
    process = subprocess.Popen([sys.executable, 'app.py'], 
                               stdout=subprocess.PIPE, 
                               stderr=subprocess.PIPE)
    
    print("Aguardando inicialização do servidor...")
    time.sleep(3) # Esperar o Flask subir
    
    base_url = "http://127.0.0.1:5000"
    
    try:
        # 1. Teste Health Check
        print(f"\n1. Testando {base_url}/health...")
        resp = requests.get(f"{base_url}/health")
        if resp.status_code == 200:
            print(f"✅ Sucesso: {resp.json()}")
        else:
            print(f"❌ Falha: {resp.status_code}")

        # 2. Teste Registros (Cálculos)
        print(f"\n2. Testando {base_url}/registros...")
        resp = requests.get(f"{base_url}/registros")
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"✅ Registros encontrados: {data['total_registros']}")
            
            if data['total_registros'] > 0:
                primeiro = data['dados'][0]
                print("\n🔍 Validação de Dados Calculados (Primeiro Registro):")
                print(f"   Setor: {primeiro['setor_nome']}")
                print(f"   Dados Brutos: Desist. Consultas={primeiro['desistentes_consultas']}, Desist. Exames={primeiro['desistentes_exames']}")
                print(f"   Cálculo 'total_desistencias': {primeiro['calculado']['total_desistencias']} (Esperado: {primeiro['desistentes_consultas'] + primeiro['desistentes_exames']})")
                
                # Validação simples
                esperado = primeiro['desistentes_consultas'] + primeiro['desistentes_exames']
                if primeiro['calculado']['total_desistencias'] == esperado:
                    print("   ✅ Cálculo CORRETO")
                else:
                    print("   ❌ Cálculo INCORRETO")
        else:
            print(f"❌ Falha ao buscar registros: {resp.text}")

    except Exception as e:
        print(f"❌ Erro durante o teste: {e}")
    finally:
        print("\nEncerrando servidor de teste...")
        process.terminate()

if __name__ == "__main__":
    test_app()
