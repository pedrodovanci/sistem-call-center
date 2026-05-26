# Sistema Call Center

Aplicação desktop (Windows) empacotada como `.exe` e também executável como aplicação web local (Flask), usada para registrar os indicadores diários do Call Center, visualizar o Dashboard e exportar relatório em PDF.

## Estrutura do processo (fluxo de uso)

1. Abrir o sistema
   - Executável: `dist/SistemaCallCenter/SistemaCallCenter.exe`
   - Desenvolvimento: executar `app.py` (Flask) e abrir no navegador.

2. Registrar lançamentos do dia
   - Acessar o Calendário e selecionar o dia desejado.
   - Na tela de Lançamento, preencher os campos e salvar.
   - O sistema faz UPSERT por `data + setor + atendente` (atualmente setor fixo “Call Center” e atendente nulo).

3. Acompanhar indicadores no Dashboard
   - Acessar o Dashboard e filtrar por Ano/Mês/Dia.
   - A visão diária compara com D-1; a visão mensal compara com M-1.
   - Os totais “Recebidas” e “Atendidas” são calculados no backend (não são digitados manualmente).

4. Exportar PDF
   - No Dashboard, usar “Exportar PDF” para gerar um relatório do mês selecionado (com tabelas e gráficos).

5. Realizar backup do banco
   - Executar `backup_callcenter.bat`, que gera um `.sql` em `backups/` via `sqlite3 .dump`.

## Telas e rotas principais

- Dashboard: `/dashboard`
- Exportação de PDF: `/dashboard/relatorio-pdf?ano=YYYY&mes=MM`
- Calendário: `/calendario`
- Lançamento (CRUD por data): `/lancamento` (GET/POST)
- Health check: `/health`

## Regras de cálculo (principais)

No modelo `RegistroChamadas`, alguns campos são propriedades calculadas:

- Total desistências = `desistentes_consultas + desistentes_exames`
- Total atendidas = `atendidas_consultas + atendidas_exames`
- Total recebidas = `total_atendidas + total_desistencias`
- Total retornadas sucesso = `retornadas + retornadas_com_contato_previo`

## Banco de dados

- Banco local: `callcenter.db` (SQLite)
- ORM: SQLAlchemy / Flask-SQLAlchemy
- Esquema base: `schema.sql`
- Tabelas principais:
  - `setores`
  - `atendentes`
  - `registros_chamadas` (unicidade: `data, setor_id, atendente_id`)

## Scripts de manutenção

- Inicializar banco via schema (se não existir): `init_db.py`
- Resetar banco via ORM (apaga tudo e recria tabelas): `reset_db.py`
- Migração pontual (ALTER TABLE): `migrate_db.py`

## Build/Distribuição (Windows)

- O executável é gerado via PyInstaller com `SistemaCallCenter.spec`
- Saídas:
  - `build/` (artefatos intermediários)
  - `dist/SistemaCallCenter/` (entregável com `.exe` e dependências)

## Observações operacionais

- Porta padrão quando roda via script: `http://localhost:5001` (configurada em `app.py`)
- Logs: `sistema.log` (arquivo na pasta do sistema)
- O Dashboard usa Chart.js via CDN; para exibir gráficos, é necessário acesso à internet no ambiente de execução.
