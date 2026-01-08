import requests
import time
import subprocess
import sys
from datetime import datetime, timedelta

def test_dashboard():
    print("--- Teste de Dashboard (Agregação e Comparativo) ---")
    
    # Iniciar app
    process = subprocess.Popen([sys.executable, 'app.py'], 
                               stdout=subprocess.PIPE, 
                               stderr=subprocess.PIPE)
    time.sleep(3)
    base_url = "http://127.0.0.1:5000"
    
    try:
        # Definir datas
        hoje = datetime.utcnow()
        mes_atual_inicio = hoje.replace(day=1).strftime('%Y-%m-%d')
        hoje_str = hoje.strftime('%Y-%m-%d')
        
        # 1. Inserir Dados para o Mês ATUAL (Simular movimento)
        print("\n1. Populando Mês Atual...")
        requests.post(f"{base_url}/lancamento", data={
            'data': hoje_str,
            'setor_id': '1',
            'desistentes_consultas': '10',
            'importadas_retorno': '100',
            'retornadas': '80', # 80% sucesso
            'sem_retorno': '10',
            'retorno_sem_exito': '10'
        })
        
        # 2. Inserir Dados para o Mês ANTERIOR (Simular histórico)
        if hoje.month == 1:
            mes_ant_data = hoje.replace(year=hoje.year-1, month=12, day=15).strftime('%Y-%m-%d')
        else:
            mes_ant_data = hoje.replace(month=hoje.month-1, day=15).strftime('%Y-%m-%d')
            
        print(f"2. Populando Mês Anterior ({mes_ant_data})...")
        requests.post(f"{base_url}/lancamento", data={
            'data': mes_ant_data,
            'setor_id': '1',
            'desistentes_consultas': '20', # Dobro de desistência
            'importadas_retorno': '100',
            'retornadas': '40', # Metade do sucesso
            'sem_retorno': '60',
            'retorno_sem_exito': '0'
        })

        # 3. Consultar Dashboard
        print("\n3. Consultando API Dashboard...")
        # Sem query string usa o default (Mês Atual vs Mês Anterior)
        resp = requests.get(f"{base_url}/dashboard")
        
        if resp.status_code == 200:
            data = resp.json()
            cards = data['cards']
            variacao = data['relatorio_mensal']['variacao_percentual']
            
            print(f"✅ Dashboard Retornado com Sucesso!")
            print(f"   Período: {data['periodo']['inicio']} a {data['periodo']['fim']}")
            
            print("\n   [CARDS ATUAIS]")
            print(f"   Recebidas (Demand): {cards['recebidas']} (Esperado: 10 + 100 = 110)")
            print(f"   Retornadas: {cards['retornadas']} (Esperado: 80)")
            print(f"   Perdidas: {cards['perdidas']} (Esperado: 10+10=20)")
            print(f"   Taxa Recuperação: {cards['taxa_recuperacao']}% (Esperado: 80.0%)")
            
            print("\n   [VARIAÇÃO MENSAL]")
            print(f"   Retornadas: {variacao['retornadas']}% (Mês atual 80 vs Anterior 40 -> +100%)")
            print(f"   Desistentes: {variacao['desistentes']}% (Mês atual 10 vs Anterior 20 -> -50%)")
            
            # Validações Básicas
            if cards['retornadas'] == 80 and variacao['retornadas'] == 100.0:
                print("\n✅ Lógica de Cálculo e Comparação VALIDADA!")
            else:
                print("\n❌ Lógica parece incorreta. Verifique os logs.")
                
        else:
            print(f"❌ Erro na API: {resp.status_code} - {resp.text}")

    except Exception as e:
        print(f"❌ Erro: {e}")
    finally:
        process.terminate()

if __name__ == "__main__":
    test_dashboard()
