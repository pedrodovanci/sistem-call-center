import requests
import time
import subprocess
import sys
import json

def verify_new_fields():
    print("--- Verificando Novos Campos no POST /lancamento ---")
    
    # Iniciar app
    process = subprocess.Popen([sys.executable, 'app.py'], 
                               stdout=subprocess.PIPE, 
                               stderr=subprocess.PIPE)
    time.sleep(5) # Dar um tempo para o app subir
    
    base_url = "http://127.0.0.1:5000"
    
    try:
        # Check Health
        try:
            requests.get(f"{base_url}/health")
        except:
            print("❌ App não respondeu ao health check. Verifique logs.")
            stdout, stderr = process.communicate()
            print("STDOUT:", stdout.decode())
            print("STDERR:", stderr.decode())
            return

        # 1. Enviar payload completo
        payload = {
            'data': '2026-03-01',
            'setor_id': '1',
            'desistentes_consultas': '10',
            'desistentes_exames': '5',
            'total_recebidas': '100',
            'contato_automatico': '80',
            'importadas_retorno': '50',
            'retornadas': '20',
            'retornadas_com_contato_previo': '10',
            'sem_retorno': '5',
            'retorno_sem_exito': '15',
            'total_perdidas': '20',
            'total_recuperadas': '30'
        }
        
        print("\n1. Enviando registro completo (POST)...")
        resp = requests.post(f"{base_url}/lancamento", data=payload, allow_redirects=False)
        
        if resp.status_code == 302:
            print("✅ Redirecionamento correto (Status 302)")
        else:
            print(f"❌ Erro: Status {resp.status_code}")
            print(resp.text)
            return

        # 2. Verificar dados (GET)
        print("\n2. Verificando dados persistidos (GET)...")
        resp = requests.get(f"{base_url}/registros")
        
        if resp.status_code != 200:
            print(f"❌ Erro ao buscar registros: {resp.status_code}")
            return
            
        registros = resp.json()['dados']
        registro_teste = next((r for r in registros if r['data'] == '2026-03-01'), None)
        
        if registro_teste:
            print("✅ Registro encontrado!")
            
            # Verificar Campos Manuais
            campos_para_verificar = [
                ('desistentes_consultas', 10),
                ('desistentes_exames', 5),
                ('total_recebidas', 100),
                ('contato_automatico', 80),
                ('importadas_retorno', 50),
                ('retornadas', 20),
                ('retornadas_com_contato_previo', 10),
                ('sem_retorno', 5),
                ('retorno_sem_exito', 15),
                ('total_perdidas', 20),
                ('total_recuperadas', 30)
            ]
            
            todos_ok = True
            for campo, valor_esperado in campos_para_verificar:
                valor_real = registro_teste.get(campo)
                if valor_real == valor_esperado:
                    print(f"   ✅ {campo}: {valor_real} (OK)")
                else:
                    print(f"   ❌ {campo}: {valor_real} (Esperado: {valor_esperado})")
                    todos_ok = False
            
            # Verificar Campo Calculado
            total_desistencias = registro_teste['calculado']['total_desistencias']
            if total_desistencias == 15: # 10 + 5
                print(f"   ✅ total_desistencias (Calculado): {total_desistencias} (OK)")
            else:
                print(f"   ❌ total_desistencias (Calculado): {total_desistencias} (Esperado: 15)")
                todos_ok = False
                
            if todos_ok:
                print("\n✅ SUCESSO: Todos os campos validados corretamente!")
            else:
                print("\n❌ FALHA: Alguns campos não conferem.")
                
        else:
            print("❌ Falha: Registro não encontrado após inserção.")

    except Exception as e:
        print(f"❌ Erro crítico: {e}")
    finally:
        process.terminate()

if __name__ == "__main__":
    verify_new_fields()
