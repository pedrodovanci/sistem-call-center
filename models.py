from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Inicializar o objeto db (será vinculado ao app depois)
db = SQLAlchemy()

class Setor(db.Model):
    __tablename__ = 'setores'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.Text, nullable=False, unique=True)
    ativo = db.Column(db.Integer, nullable=False, default=1)
    
    # Relacionamentos
    atendentes = db.relationship('Atendente', backref='setor', lazy=True)
    registros = db.relationship('RegistroChamadas', backref='setor', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'ativo': bool(self.ativo)
        }

class Atendente(db.Model):
    __tablename__ = 'atendentes'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.Text, nullable=False)
    setor_id = db.Column(db.Integer, db.ForeignKey('setores.id'), nullable=False)
    ativo = db.Column(db.Integer, nullable=False, default=1)
    
    # Relacionamentos
    registros = db.relationship('RegistroChamadas', backref='atendente', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'setor_id': self.setor_id,
            'ativo': bool(self.ativo)
        }

class RegistroChamadas(db.Model):
    __tablename__ = 'registros_chamadas'
    __table_args__ = (
        db.UniqueConstraint('data', 'setor_id', 'atendente_id', name='uq_registro_data_setor_atendente'),
    )
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # CONTEXTO
    data = db.Column(db.Text, nullable=False) # Armazenado como YYYY-MM-DD
    setor_id = db.Column(db.Integer, db.ForeignKey('setores.id'), nullable=False)
    atendente_id = db.Column(db.Integer, db.ForeignKey('atendentes.id'), nullable=True)
    
    # CAMPOS MANUAIS
    desistentes_consultas = db.Column(db.Integer, nullable=False, default=0)
    desistentes_exames = db.Column(db.Integer, nullable=False, default=0)
    
    atendidas_consultas = db.Column(db.Integer, nullable=False, default=0)
    atendidas_exames = db.Column(db.Integer, nullable=False, default=0)
    
    # OBS: 'recebidas' e 'atendidas' (genéricos) tornam-se obsoletos ou calculados
    # Mantemos colunas antigas no banco se já existirem, mas o código usará a lógica nova.
    # Para limpeza, removemos as definições de coluna que não serão mais input manual direto se quisermos forçar o cálculo.
    # Mas como o banco já tem a coluna 'recebidas' e 'atendidas', vou deixá-las mapeadas mas sem uso ativo no input manual,
    # OU melhor: removê-las do mapeamento para evitar confusão e usar @property.
    
    # Campos manuais restantes
    contato_automatico = db.Column(db.Integer, nullable=False, default=0)
    importadas_retorno = db.Column(db.Integer, nullable=False, default=0)
    retornadas = db.Column(db.Integer, nullable=False, default=0)
    retornadas_com_contato_previo = db.Column(db.Integer, nullable=False, default=0)
    sem_retorno = db.Column(db.Integer, nullable=False, default=0)
    retorno_sem_exito = db.Column(db.Integer, nullable=False, default=0)
    
    perdidas = db.Column(db.Integer, nullable=False, default=0)
    recuperadas = db.Column(db.Integer, nullable=False, default=0)
    
    # AUDITORIA
    criado_em = db.Column(db.Text, default=lambda: datetime.utcnow().isoformat())
    atualizado_em = db.Column(db.Text, default=lambda: datetime.utcnow().isoformat(), onupdate=lambda: datetime.utcnow().isoformat())

    # --- PROPRIEDADES CALCULADAS (Backend Logic) ---

    @property
    def total_desistencias(self):
        """Soma total de desistências (consultas + exames)"""
        return self.desistentes_consultas + self.desistentes_exames

    @property
    def total_atendidas(self):
        """Soma total de atendidas (consultas + exames)"""
        return self.atendidas_consultas + self.atendidas_exames

    @property
    def total_recebidas(self):
        """
        Total de chamadas recebidas.
        Definição Nova: Total Atendidas + Total Desistentes
        """
        return self.total_atendidas + self.total_desistencias

    @property
    def total_retornadas_sucesso(self):
        """Total de chamadas retornadas com sucesso"""
        return self.retornadas + self.retornadas_com_contato_previo

    def to_dict(self):
        """Retorna o objeto serializado com os campos calculados"""
        return {
            'id': self.id,
            'data': self.data,
            'setor_id': self.setor_id,
            'setor_nome': self.setor.nome if self.setor else None,
            'atendente_id': self.atendente_id,
            'atendente_nome': self.atendente.nome if self.atendente else None,
            
            # Dados Brutos
            'desistentes_consultas': self.desistentes_consultas,
            'desistentes_exames': self.desistentes_exames,
            
            'atendidas_consultas': self.atendidas_consultas,
            'atendidas_exames': self.atendidas_exames,

            # Campos manuais restantes
            'contato_automatico': self.contato_automatico,
            'importadas_retorno': self.importadas_retorno,
            'retornadas': self.retornadas,
            'retornadas_com_contato_previo': self.retornadas_com_contato_previo,
            'sem_retorno': self.sem_retorno,
            'retorno_sem_exito': self.retorno_sem_exito,
            'perdidas': self.perdidas,
            'recuperadas': self.recuperadas,
            
            # Dados Calculados (Properties)
            'total_desistencias': self.total_desistencias,
            'total_atendidas': self.total_atendidas,
            'total_recebidas': self.total_recebidas,
            'total_retornadas_sucesso': self.total_retornadas_sucesso,
            
            # Mantendo compatibilidade de nomes antigos (opcional, mas útil para o front antigo)
            'recebidas': self.total_recebidas,
            'atendidas': self.total_atendidas
        }
