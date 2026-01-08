from flask import Flask, jsonify, request, render_template, redirect, url_for, flash, send_file
from sqlalchemy.exc import IntegrityError
from datetime import datetime
import calendar
from dateutil.relativedelta import relativedelta
from config import Config
from models import db, RegistroChamadas, Setor, Atendente

# Bibliotecas para Relatório PDF
import io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Inicializar Banco de Dados
    db.init_app(app)

    # Rota de Health Check
    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({'status': 'ok', 'database': 'connected'}), 200

    # Rota Raiz (Redirecionamento)
    @app.route('/', methods=['GET'])
    def index():
        return redirect(url_for('dashboard'))

    # Rota de Teste: Listar Registros (Validar Cálculos)
    @app.route('/registros', methods=['GET'])
    def get_registros():
        try:
            # Buscar todos os registros com join em setor e atendente
            registros = RegistroChamadas.query.all()
            
            # Serializar usando o método to_dict que contém a lógica calculada
            dados = [r.to_dict() for r in registros]
            
            return jsonify({
                'total_registros': len(dados),
                'dados': dados
            }), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # Rota de Calendário (Navegação Visual)
    @app.route('/calendario', methods=['GET'])
    def calendario():
        try:
            # 1. Obter Ano e Mês da URL ou usar Atual
            now = datetime.now()
            year = request.args.get('year', type=int, default=now.year)
            month = request.args.get('month', type=int, default=now.month)
            
            # Navegação segura de meses (Normalização Robusta)
            # Permite lidar com month=0, month=13, month=-1 etc.
            if month < 1 or month > 12:
                month_idx = month - 1
                year_delta = month_idx // 12
                month = (month_idx % 12) + 1
                year += year_delta
                
            # 2. Gerar Matriz do Calendário
            # calendar.monthcalendar retorna lista de semanas, cada semana é lista de dias (0 se fora do mês)
            cal_matrix = calendar.monthcalendar(year, month)
            
            # 3. Identificar Dias com Lançamento
            _, last_day = calendar.monthrange(year, month)
            start_date = f"{year}-{month:02d}-01"
            end_date = f"{year}-{month:02d}-{last_day}"
            
            # Buscamos apenas as datas para otimizar
            registros = RegistroChamadas.query.with_entities(RegistroChamadas.data).filter(
                RegistroChamadas.data >= start_date,
                RegistroChamadas.data <= end_date
            ).all()
            
            # Set de dias preenchidos para busca rápida O(1)
            # formato esperado do banco: YYYY-MM-DD
            dias_preenchidos = {int(r.data.split('-')[2]) for r in registros}
            
            # Nomes dos meses em PT-BR simples
            meses = {
                1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
                5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
                9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
            }

            return render_template(
                'calendario.html',
                year=year,
                month=month,
                month_name=meses.get(month, ''),
                cal_matrix=cal_matrix,
                dias_preenchidos=dias_preenchidos,
                today=now.date()
            )
            
        except Exception as e:
            return f"Erro ao carregar calendário: {str(e)}", 500

    # Rota de Lançamento (GET: Exibir Tela, POST: Salvar Dados)
    @app.route('/lancamento', methods=['GET', 'POST'])
    def lancamento():
        # --- MÉTODOS DE APOIO ---
        def get_int_field(field_name):
            """Helper seguro para obter inteiros >= 0 do form"""
            try:
                val = request.form.get(field_name)
                if val is None or val.strip() == '':
                    return 0
                int_val = int(val)
                if int_val < 0:
                    raise ValueError("Valor não pode ser negativo")
                return int_val
            except ValueError:
                return 0 # Default seguro em caso de erro de conversão

        # Identificar Setor Padrão (Call Center)
        setor_padrao = Setor.query.filter_by(nome='Call Center').first()
        if not setor_padrao:
            # Fallback se não existir (embora deva existir pelo script anterior)
            setor_padrao = Setor.query.first()
        
        setor_id_int = setor_padrao.id if setor_padrao else 0

        if request.method == 'POST':
            # 1. Captura e Validação Básica
            data_form = request.form.get('data')
            # setor_id_form agora é fixo
            
            # TODO: Futuramente capturar atendente_id aqui também
            atendente_id_form = None 

            if not data_form:
                return jsonify({'error': 'Data é obrigatória'}), 400

            # 2. Busca por registro existente (UPSERT Logic)
            registro = RegistroChamadas.query.filter_by(
                data=data_form,
                setor_id=setor_id_int,
                atendente_id=atendente_id_form
            ).first()

            if not registro:
                # Criar novo se não existir
                registro = RegistroChamadas(
                    data=data_form,
                    setor_id=setor_id_int,
                    atendente_id=atendente_id_form
                )
                db.session.add(registro)

            # 3. Atualização dos Campos Manuais (Valores Seguros)
            registro.desistentes_consultas = get_int_field('desistentes_consultas')
            registro.desistentes_exames = get_int_field('desistentes_exames')
            
            registro.atendidas_consultas = get_int_field('atendidas_consultas')
            registro.atendidas_exames = get_int_field('atendidas_exames')

            # registro.recebidas = ... (REMOVIDO)
            # registro.atendidas = ... (REMOVIDO)

            registro.contato_automatico = get_int_field('contato_automatico')
            registro.importadas_retorno = get_int_field('importadas_retorno')
            registro.retornadas = get_int_field('retornadas')
            registro.retornadas_com_contato_previo = get_int_field('retornadas_com_contato_previo')
            registro.sem_retorno = get_int_field('sem_retorno')
            registro.retorno_sem_exito = get_int_field('retorno_sem_exito')
            
            registro.perdidas = get_int_field('perdidas')
            registro.recuperadas = get_int_field('recuperadas')
            
            # Atualizar Timestamp de Auditoria
            registro.atualizado_em = datetime.utcnow().isoformat()

            # 4. Persistência com Tratamento de Erro
            try:
                db.session.commit()
                # Redireciona mantendo o contexto para feedback visual
                return redirect(url_for('lancamento', data=data_form))
            except IntegrityError:
                db.session.rollback()
                return jsonify({'error': 'Erro de integridade no banco de dados. Tente novamente.'}), 400
            except Exception as e:
                db.session.rollback()
                return jsonify({'error': f'Erro inesperado ao salvar: {str(e)}'}), 500

        # --- LÓGICA GET (Renderização) ---
        data_br = request.args.get('data')
        data = None

        if data_br:
            try:
                # Se vier em DD/MM/YYYY
                if '/' in data_br:
                    data = datetime.strptime(data_br, '%d/%m/%Y').strftime('%Y-%m-%d')
                else:
                    # Se já vier em YYYY-MM-DD
                    data = data_br
            except ValueError:
                data = None
        # setor_id não vem mais da URL
        
        # Não precisamos mais listar setores para o dropdown
        # setores = Setor.query.filter_by(ativo=1).all()

        registro = None
        modo = 'novo'

        if data:
            registro = RegistroChamadas.query.filter_by(
                data=data,
                setor_id=setor_id_int
            ).first()

            if registro:
                modo = 'edicao'

        return render_template(
            'lancamento.html',
            data=data,
            # setores=setores, # removido
            # setor_id=setor_id, # removido
            registro=registro,
            modo=modo
        )

    # Rota de Dashboard (Agregação e Comparativo)
    @app.route('/dashboard', methods=['GET'])
    def dashboard():
        try:
            # --- 1. Filtros de Data (Ano/Mês) ---
            hoje = datetime.now()
            
            # Captura args ou usa padrão atual
            try:
                ano = int(request.args.get('ano', hoje.year))
                mes = int(request.args.get('mes', hoje.month))
                dia_arg = request.args.get('dia')
                dia = int(dia_arg) if dia_arg and dia_arg.isdigit() else 0
            except ValueError:
                ano = hoje.year
                mes = hoje.month
                dia = 0

            # Calcular dias no mês selecionado para o dropdown
            _, last_day_of_month = calendar.monthrange(ano, mes)
            
            # Validar dia se fornecido
            if dia < 0 or dia > last_day_of_month:
                dia = 0

            # Definir Start/End e Comparativo
            if dia > 0:
                # Visão Diária: Compara com o dia anterior (D-1)
                start_date = datetime(ano, mes, dia)
                end_date = start_date # Mesmo dia
                
                prev_start = start_date - relativedelta(days=1)
                prev_end = prev_start
            else:
                # Visão Mensal: Compara com o mês anterior (M-1)
                start_date = datetime(ano, mes, 1)
                end_date = start_date + relativedelta(day=31)
                
                prev_start = start_date - relativedelta(months=1)
                prev_end = prev_start + relativedelta(day=31)
            
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            prev_start_str = prev_start.strftime('%Y-%m-%d')
            prev_end_str = prev_end.strftime('%Y-%m-%d')

            # --- 2. Função de Agregação ---
            def aggregate_period(start, end):
                registros = RegistroChamadas.query.filter(
                    RegistroChamadas.data >= start,
                    RegistroChamadas.data <= end
                ).all()
                
                agg = {
                    'recebidas': 0,
                    'atendidas': 0,
                    'retornadas': 0,
                    'perdidas': 0,
                    'desistentes': 0,
                    # Novos campos operacionais
                    'contato_automatico': 0,
                    'importadas_retorno': 0,
                    'retornadas_com_contato_previo': 0,
                    'sem_retorno': 0,
                    'retorno_sem_exito': 0,
                    'recuperadas': 0
                }
                
                for r in registros:
                    agg['recebidas'] += r.total_recebidas
                    agg['atendidas'] += r.total_atendidas
                    agg['retornadas'] += r.retornadas
                    agg['perdidas'] += r.perdidas
                    agg['desistentes'] += r.total_desistencias
                    
                    # Soma operacionais
                    agg['contato_automatico'] += r.contato_automatico
                    agg['importadas_retorno'] += r.importadas_retorno
                    agg['retornadas_com_contato_previo'] += r.retornadas_com_contato_previo
                    agg['sem_retorno'] += r.sem_retorno
                    agg['retorno_sem_exito'] += r.retorno_sem_exito
                    agg['recuperadas'] += r.recuperadas
                
                return agg

            curr_data = aggregate_period(start_date_str, end_date_str)
            prev_data = aggregate_period(prev_start_str, prev_end_str)

            # --- 3. Cálculos de Variação ---
            def calc_var(curr, prev):
                if prev == 0:
                    return 0.0 if curr == 0 else 100.0
                return round(((curr - prev) / prev) * 100, 1) # 1 casa decimal

            dashboard_data = {
                'recebidas': curr_data['recebidas'],
                'atendidas': curr_data['atendidas'],
                'retornadas': curr_data['retornadas'],
                'perdidas': curr_data['perdidas'],
                'desistentes': curr_data['desistentes'],
                
                'prev_recebidas': prev_data['recebidas'],
                'prev_atendidas': prev_data['atendidas'],
                'prev_retornadas': prev_data['retornadas'],
                'prev_perdidas': prev_data['perdidas'],
                
                'delta_recebidas': curr_data['recebidas'] - prev_data['recebidas'],
                'delta_atendidas': curr_data['atendidas'] - prev_data['atendidas'],
                'delta_retornadas': curr_data['retornadas'] - prev_data['retornadas'],
                'delta_perdidas': curr_data['perdidas'] - prev_data['perdidas'],
                
                'variacao_recebidas': calc_var(curr_data['recebidas'], prev_data['recebidas']),
                'variacao_atendidas': calc_var(curr_data['atendidas'], prev_data['atendidas']),
                'variacao_retornadas': calc_var(curr_data['retornadas'], prev_data['retornadas']),
                'variacao_perdidas': calc_var(curr_data['perdidas'], prev_data['perdidas']),
                'variacao_desistentes': calc_var(curr_data['desistentes'], prev_data['desistentes']),

                # Lista Comparativa Operacional (para iteração no template)
                'comparativo': [
                    {
                        "label": "Conseguiram contato automático",
                        "atual": curr_data['contato_automatico'],
                        "anterior": prev_data['contato_automatico'],
                        "delta": curr_data['contato_automatico'] - prev_data['contato_automatico']
                    },
                    {
                        "label": "Importadas p/ retorno",
                        "atual": curr_data['importadas_retorno'],
                        "anterior": prev_data['importadas_retorno'],
                        "delta": curr_data['importadas_retorno'] - prev_data['importadas_retorno']
                    },
                    {
                        "label": "Retornadas",
                        "atual": curr_data['retornadas'],
                        "anterior": prev_data['retornadas'],
                        "delta": curr_data['retornadas'] - prev_data['retornadas']
                    },
                    {
                        "label": "Retornadas (já c/ contato)",
                        "atual": curr_data['retornadas_com_contato_previo'],
                        "anterior": prev_data['retornadas_com_contato_previo'],
                        "delta": curr_data['retornadas_com_contato_previo'] - prev_data['retornadas_com_contato_previo']
                    },
                    {
                        "label": "Ligações sem retorno",
                        "atual": curr_data['sem_retorno'],
                        "anterior": prev_data['sem_retorno'],
                        "delta": curr_data['sem_retorno'] - prev_data['sem_retorno']
                    },
                    {
                        "label": "Ligações c/ retorno sem êxito",
                        "atual": curr_data['retorno_sem_exito'],
                        "anterior": prev_data['retorno_sem_exito'],
                        "delta": curr_data['retorno_sem_exito'] - prev_data['retorno_sem_exito']
                    },
                    {
                        "label": "Total ligações recuperadas",
                        "atual": curr_data['recuperadas'],
                        "anterior": prev_data['recuperadas'],
                        "delta": curr_data['recuperadas'] - prev_data['recuperadas']
                    }
                ]
            }

            # Dados para os Gráficos
            grafico_barras = {
                "atendidas": curr_data['atendidas'],
                "desistentes": curr_data['desistentes']
            }

            grafico_pizza = {
                "labels": ["Atendidas", "Retornadas", "Perdidas", "Desistentes"],
                "data": [
                    curr_data['atendidas'],
                    curr_data['retornadas'],
                    curr_data['perdidas'],
                    curr_data['desistentes']
                ]
            }

            # --- 4. Gráfico Evolução Anual (Recebidas) ---
            # Agrupa por mês para o ano selecionado (independente do filtro de mês/dia)
            evolucao_dados = [0] * 12
            registros_ano = RegistroChamadas.query.filter(
                db.extract('year', RegistroChamadas.data) == ano
            ).all()

            for r in registros_ano:
                # r.data é string, converte para data
                dt = datetime.strptime(r.data, '%Y-%m-%d')
                mes_idx = dt.month - 1  # 0 a 11
                evolucao_dados[mes_idx] += r.total_recebidas
            
            grafico_evolucao = {
                "labels": ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'],
                "data": evolucao_dados
            }
            
            # Listas para filtros
            anos_disponiveis = list(range(2024, hoje.year + 2))
            meses_disponiveis = {
                1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
                5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
                9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
            }

            return render_template(
                'dashboard.html',
                dashboard=dashboard_data,
                grafico_barras=grafico_barras,
                grafico_pizza=grafico_pizza,
                grafico_evolucao=grafico_evolucao,
                ano=ano,
                mes=mes,
                dia=dia,
                mes_nome=meses_disponiveis.get(mes, 'Mês'),
                anos_disponiveis=anos_disponiveis,
                meses_disponiveis=meses_disponiveis,
                dias_disponiveis=range(1, last_day_of_month + 1)
            )

        except Exception as e:
            return f"Erro ao carregar dashboard: {str(e)}", 500

    # Rota de Exportação de PDF
    @app.route('/dashboard/relatorio-pdf', methods=['GET'])
    def relatorio_pdf():
        try:
            # 1. Obter Parâmetros
            hoje = datetime.now()
            ano = request.args.get('ano', type=int, default=hoje.year)
            mes = request.args.get('mes', type=int, default=hoje.month)
            
            # Nomes dos meses
            meses_nomes = {
                1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
                5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
                9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
            }
            mes_nome = meses_nomes.get(mes, 'Mês')

            # 2. Definir Datas (Mesma lógica do Dashboard)
            start_date = datetime(ano, mes, 1)
            last_day = calendar.monthrange(ano, mes)[1]
            end_date = start_date + relativedelta(day=last_day)
            
            prev_start = start_date - relativedelta(months=1)
            # Ajuste fino para prev_end
            prev_last_day = calendar.monthrange(prev_start.year, prev_start.month)[1]
            prev_end = prev_start + relativedelta(day=prev_last_day)

            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            prev_start_str = prev_start.strftime('%Y-%m-%d')
            prev_end_str = prev_end.strftime('%Y-%m-%d')

            # 3. Função de Agregação (Cópia para garantir consistência)
            def aggregate_period(start, end):
                registros = RegistroChamadas.query.filter(
                    RegistroChamadas.data >= start,
                    RegistroChamadas.data <= end
                ).all()
                
                agg = {
                    'recebidas': 0, 'atendidas': 0, 'retornadas': 0, 'perdidas': 0, 'desistentes': 0,
                    'contato_automatico': 0, 'importadas_retorno': 0, 'retornadas_com_contato_previo': 0,
                    'sem_retorno': 0, 'retorno_sem_exito': 0, 'recuperadas': 0
                }
                
                for r in registros:
                    agg['recebidas'] += r.total_recebidas
                    agg['atendidas'] += r.total_atendidas
                    agg['retornadas'] += r.retornadas
                    agg['perdidas'] += r.perdidas
                    agg['desistentes'] += r.total_desistencias
                    
                    agg['contato_automatico'] += r.contato_automatico
                    agg['importadas_retorno'] += r.importadas_retorno
                    agg['retornadas_com_contato_previo'] += r.retornadas_com_contato_previo
                    agg['sem_retorno'] += r.sem_retorno
                    agg['retorno_sem_exito'] += r.retorno_sem_exito
                    agg['recuperadas'] += r.recuperadas
                return agg

            curr_data = aggregate_period(start_date_str, end_date_str)
            prev_data = aggregate_period(prev_start_str, prev_end_str)

            # 4. Preparar PDF
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            elements = []
            styles = getSampleStyleSheet()
            
            # Estilos Personalizados
            title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=1, spaceAfter=20)
            subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], alignment=1, fontSize=12, spaceAfter=40)
            normal_style = styles['Normal']
            heading_style = styles['Heading2']

            # --- PÁGINA 1: CAPA ---
            elements.append(Spacer(1, 2*inch))
            elements.append(Paragraph("Relatório de Performance - Call Center", title_style))
            elements.append(Paragraph(f"Período: {mes_nome} / {ano}", subtitle_style))
            elements.append(Paragraph(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}", subtitle_style))
            elements.append(PageBreak())

            # --- PÁGINA 2: RESUMO EXECUTIVO ---
            elements.append(Paragraph("Resumo Executivo", heading_style))
            elements.append(Spacer(1, 12))
            
            # Cálculo de variações para o texto
            def calc_pct(curr, prev):
                if prev == 0: return 0 if curr == 0 else 100
                return round(((curr - prev) / prev) * 100, 1)

            var_atendidas = calc_pct(curr_data['atendidas'], prev_data['atendidas'])
            texto_var = "aumento" if var_atendidas > 0 else "queda"
            
            resumo_texto = f"""
            No mês de {mes_nome} de {ano}, o call center recebeu <b>{curr_data['recebidas']}</b> ligações, 
            das quais <b>{curr_data['atendidas']}</b> foram atendidas. 
            Houve <b>{curr_data['desistentes']}</b> desistências e <b>{curr_data['perdidas']}</b> ligações perdidas. 
            
            """
            elements.append(Paragraph(resumo_texto.replace('\n', ' '), normal_style))
            elements.append(Spacer(1, 24))

            # --- PÁGINA 3: INDICADORES PRINCIPAIS (Tabela) ---
            elements.append(Paragraph("Indicadores Principais", heading_style))
            elements.append(Spacer(1, 12))
            
            data_tabela = [
                ['Indicador', 'Atual', 'Anterior', 'Variação'],
                ['Recebidas', curr_data['recebidas'], prev_data['recebidas'], f"{calc_pct(curr_data['recebidas'], prev_data['recebidas'])}%"],
                ['Atendidas', curr_data['atendidas'], prev_data['atendidas'], f"{calc_pct(curr_data['atendidas'], prev_data['atendidas'])}%"],
                ['Retornadas', curr_data['retornadas'], prev_data['retornadas'], f"{calc_pct(curr_data['retornadas'], prev_data['retornadas'])}%"],
                ['Perdidas', curr_data['perdidas'], prev_data['perdidas'], f"{calc_pct(curr_data['perdidas'], prev_data['perdidas'])}%"],
                ['Desistentes', curr_data['desistentes'], prev_data['desistentes'], f"{calc_pct(curr_data['desistentes'], prev_data['desistentes'])}%"],
            ]
            
            t = Table(data_tabela, colWidths=[200, 100, 100, 100])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(t)
            elements.append(PageBreak())

            # --- PÁGINA 4: GRÁFICOS ---
            elements.append(Paragraph("Análise Gráfica", heading_style))
            elements.append(Spacer(1, 12))

            # Gráfico 1: Barras (Atendidas x Desistentes)
            plt.figure(figsize=(6, 4))
            plt.bar(['Atendidas', 'Desistentes'], [curr_data['atendidas'], curr_data['desistentes']], color=['#4CAF50', '#F44336'])
            plt.title('Atendidas vs Desistentes')
            img_buffer1 = io.BytesIO()
            plt.savefig(img_buffer1, format='png')
            plt.close()
            img_buffer1.seek(0)
            elements.append(RLImage(img_buffer1, width=400, height=250))
            elements.append(Spacer(1, 20))

            # Gráfico 2: Pizza
            plt.figure(figsize=(6, 4))
            labels = ['Atendidas', 'Retornadas', 'Perdidas', 'Desistentes']
            sizes = [curr_data['atendidas'], curr_data['retornadas'], curr_data['perdidas'], curr_data['desistentes']]
            # Evitar erro se tudo for zero
            if sum(sizes) == 0: sizes = [1, 1, 1, 1] 
            plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140)
            plt.title('Distribuição de Ligações')
            img_buffer2 = io.BytesIO()
            plt.savefig(img_buffer2, format='png')
            plt.close()
            img_buffer2.seek(0)
            elements.append(RLImage(img_buffer2, width=400, height=250))
            elements.append(Spacer(1, 20))

            # Gráfico 3: Evolução (Linha)
            evolucao_dados = [0] * 12
            registros_ano = RegistroChamadas.query.filter(
                db.extract('year', RegistroChamadas.data) == ano
            ).all()
            for r in registros_ano:
                dt = datetime.strptime(r.data, '%Y-%m-%d')
                mes_idx = dt.month - 1
                evolucao_dados[mes_idx] += r.total_recebidas
            
            plt.figure(figsize=(6, 4))
            meses_abbr = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
            plt.plot(meses_abbr, evolucao_dados, marker='o', linestyle='-', color='b')
            plt.title(f'Evolução de Recebidas - {ano}')
            plt.grid(True)
            img_buffer3 = io.BytesIO()
            plt.savefig(img_buffer3, format='png')
            plt.close()
            img_buffer3.seek(0)
            elements.append(RLImage(img_buffer3, width=400, height=250))
            elements.append(PageBreak())

            # --- PÁGINA 5: EFICIÊNCIA OPERACIONAL ---
            elements.append(Paragraph("Eficiência Operacional", heading_style))
            elements.append(Spacer(1, 12))
            
            data_op = [
                ['Métrica', 'Valor'],
                ['Contato Automático', curr_data['contato_automatico']],
                ['Importadas p/ Retorno', curr_data['importadas_retorno']],
                ['Retornadas', curr_data['retornadas']],
                ['Retornadas (Contato Prévio)', curr_data['retornadas_com_contato_previo']],
                ['Sem Retorno', curr_data['sem_retorno']],
                ['Retorno Sem Êxito', curr_data['retorno_sem_exito']],
                ['Recuperadas', curr_data['recuperadas']],
            ]
            
            t2 = Table(data_op, colWidths=[300, 150])
            t2.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(t2)

            # Construir PDF
            doc.build(elements)
            buffer.seek(0)
            
            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"Relatorio_CallCenter_{mes_nome}_{ano}.pdf",
                mimetype='application/pdf'
            )

        except Exception as e:
            return f"Erro ao gerar PDF: {str(e)}", 500

    return app

if __name__ == '__main__':
    app = create_app()
    print("Iniciando servidor Flask na porta 5000...")
    app.run(host='0.0.0.0', port=5000)
