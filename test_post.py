import requests
import time
import subprocess
import sys

def test_lancamento_post():
    print("--- Teste de POST /lancamento (Upsert Logic) ---")
    
    # Iniciar app
    process = subprocess.Popen([sys.executable, 'app.py'], 
                               stdout=subprocess.PIPE, 
                               stderr=subprocess.PIPE)
    time.sleep(3)
    
    base_url = "http://127.0.0.1:5000"
    
    try:
        # 1. Inserir Novo Registro
        payload_novo = {
            'data': '2026-02-01',
            'setor_id': '1',
            'desistentes_consultas': '10',
            'importadas_retorno': '50',
            'retornadas': '25'
        }
        
        print("\n1. Enviando novo registro (POST)...")
        resp = requests.post(f"{base_url}/lancamento", data=payload_novo, allow_redirects=False)
        
        if resp.status_code == 302:
            print("✅ Redirecionamento correto (Status 302)")
            print(f"   Destino: {resp.headers['Location']}")
        else:
            print(f"❌ Erro: Status {resp.status_code}")
            print(resp.text)
            
        # 2. Atualizar Registro Existente (Mesma chave)
        payload_atualizacao = {
            'data': '2026-02-01',
            'setor_id': '1',
            'desistentes_consultas': '20', # Valor alterado
            'importadas_retorno': '50',
            'retornadas': '25'
        }
        
        print("\n2. Atualizando registro existente (POST)...")
        resp = requests.post(f"{base_url}/lancamento", data=payload_atualizacao, allow_redirects=False)
        
        if resp.status_code == 302:
            print("✅ Redirecionamento correto (Status 302)")
        else:
            print(f"❌ Erro na atualização: {resp.status_code}")

        # 3. Validar Persistência (GET)
        print("\n3. Verificando dados no banco (GET)...")
        resp = requests.get(f"{base_url}/registros")
        registros = resp.json()['dados']
        
        registro_teste = next((r for r in registros if r['data'] == '2026-02-01'), None)
        
        if registro_teste:
            print(f"   Registro encontrado: ID={registro_teste['id']}")
            print(f"   Desist. Consultas: {registro_teste['desistentes_consultas']} (Esperado: 20)")
            
            if registro_teste['desistentes_consultas'] == 20:
                print("✅ Atualização persistida com sucesso!")
            else:
                print("❌ Falha: Valor não atualizado.")
        else:
            print("❌ Falha: Registro não encontrado.")

    except Exception as e:
        print(f"❌ Erro crítico: {e}")
    finally:
        process.terminate()

if __name__ == "__main__":
    test_lancamento_post()
