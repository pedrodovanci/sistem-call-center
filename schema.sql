-- =========================
-- TABELA: setores
-- =========================
CREATE TABLE IF NOT EXISTS setores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    ativo INTEGER NOT NULL DEFAULT 1 -- 1: Ativo, 0: Inativo
);

-- =========================
-- TABELA: atendentes
-- =========================
CREATE TABLE IF NOT EXISTS atendentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    setor_id INTEGER NOT NULL,
    ativo INTEGER NOT NULL DEFAULT 1, -- 1: Ativo, 0: Inativo
    CONSTRAINT fk_atendente_setor
        FOREIGN KEY (setor_id)
        REFERENCES setores(id)
        ON DELETE CASCADE
);

-- =========================
-- TABELA: registros_chamadas
-- =========================
CREATE TABLE IF NOT EXISTS registros_chamadas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- CONTEXTO
    data TEXT NOT NULL, -- Formato YYYY-MM-DD
    setor_id INTEGER NOT NULL,
    atendente_id INTEGER,

    -- CAMPOS MANUAIS
    desistentes_consultas INTEGER NOT NULL DEFAULT 0,
    desistentes_exames INTEGER NOT NULL DEFAULT 0,
    
    atendidas_consultas INTEGER NOT NULL DEFAULT 0,
    atendidas_exames INTEGER NOT NULL DEFAULT 0,
    
    recebidas INTEGER NOT NULL DEFAULT 0,
    atendidas INTEGER NOT NULL DEFAULT 0,
    contato_automatico INTEGER NOT NULL DEFAULT 0,
    importadas_retorno INTEGER NOT NULL DEFAULT 0,
    retornadas INTEGER NOT NULL DEFAULT 0,
    retornadas_com_contato_previo INTEGER NOT NULL DEFAULT 0,
    sem_retorno INTEGER NOT NULL DEFAULT 0,
    retorno_sem_exito INTEGER NOT NULL DEFAULT 0,
    
    perdidas INTEGER NOT NULL DEFAULT 0,
    recuperadas INTEGER NOT NULL DEFAULT 0,
    
    -- AUDITORIA
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- RELACIONAMENTOS
    CONSTRAINT fk_registro_setor
        FOREIGN KEY (setor_id)
        REFERENCES setores(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_registro_atendente
        FOREIGN KEY (atendente_id)
        REFERENCES atendentes(id)
        ON DELETE SET NULL,

    -- REGRA CRÍTICA DE UNICIDADE
    CONSTRAINT uq_registro_data_setor_atendente
        UNIQUE (data, setor_id, atendente_id)
);
