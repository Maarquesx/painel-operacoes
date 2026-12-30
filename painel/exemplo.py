"""Dados inventados, com prazos calculados a partir de hoje para o painel sempre fazer sentido."""

from datetime import timedelta

from .banco import criar
from .regras import ABERTA, CONCLUIDA, EM_ANDAMENTO

PENDENTES = [
    ("Trocar lâmpadas da recepção", "Manutenção", 2, -4, ABERTA),
    ("Repor cadeiras da sala de reunião", "Materiais", 1, -1, EM_ANDAMENTO),
    ("Revisar ar-condicionado do auditório", "Manutenção", 3, 0, ABERTA),
    ("Liberar acesso do novo colaborador", "Tecnologia", 3, 1, EM_ANDAMENTO),
    ("Comprar papel para impressora", "Materiais", 1, 2, ABERTA),
    ("Reservar hotel para treinamento", "Viagens", 2, 4, ABERTA),
    ("Instalar monitor na sala 12", "Tecnologia", 1, 5, ABERTA),
    ("Pintar corredor do segundo andar", "Manutenção", 1, 9, ABERTA),
    ("Renovar licença do editor de imagens", "Tecnologia", 2, 12, ABERTA),
    ("Consertar porta do depósito", "Manutenção", 2, 6, EM_ANDAMENTO),
]

# (título, área, impacto, dias desde a conclusão, folga em relação ao prazo)
CONCLUIDAS = [
    ("Trocar fechadura da entrada", "Manutenção", 3, 2, 1),
    ("Comprar crachás", "Materiais", 2, 3, 2),
    ("Configurar roteador reserva", "Tecnologia", 3, 5, 0),
    ("Emitir passagens da equipe", "Viagens", 2, 8, 3),
    ("Repor material de limpeza", "Materiais", 1, 11, -2),
    ("Atualizar telefones", "Tecnologia", 1, 15, 4),
    ("Vistoriar extintores", "Manutenção", 3, 19, 1),
    ("Reservar sala externa", "Viagens", 1, 24, 2),
]


def popular(banco, hoje):
    if banco.execute("SELECT 1 FROM solicitacoes LIMIT 1").fetchone():
        return
    for titulo, area, impacto, dias, situacao in PENDENTES:
        criar(banco, titulo, area, impacto, hoje + timedelta(days=dias), situacao)
    for titulo, area, impacto, atras, folga in CONCLUIDAS:
        fim = hoje - timedelta(days=atras)
        criar(banco, titulo, area, impacto, fim + timedelta(days=folga), CONCLUIDA, fim)
