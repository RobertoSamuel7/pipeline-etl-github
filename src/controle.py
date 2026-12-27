import logging
from pathlib import Path

from sqlalchemy import text
from db import engine

logger = logging.getLogger(__name__)

PASTA_SQL = Path(__file__).resolve().parent.parent / 'sql'

MARGEM_MINUTOS = 10

def aplicar_ddl_controle():
    comandos = (PASTA_SQL / '000_controle.sql').read_text(encoding='utf-8')

    with engine.begin() as conexao:
        conexao.execute(text(comandos))

def ler_marca_dagua(repositorio):
    consulta = text("""
        SELECT ATUALIZADO_EM - MAKE_INTERVAL(mins => :margem)
        FROM controle.marca_dagua
        WHERE repositorio = :repositorio""")

    with engine.connect() as conexao:
        return conexao.execute(
            consulta,
            {'repositorio': repositorio, 'margem': MARGEM_MINUTOS},
        ).scalar()

def gravar_marca_dagua():
    comando = text("""
        INSERT INTO controle.marca_dagua (repositorio, atualizado_em)
        SELECT repositorio, MAX((conteudo ->> 'updated_at')::TIMESTAMPTZ)
        FROM staging.issues
        GROUP BY 1
        ON CONFLICT (repositorio) DO UPDATE
        SET atualizado_em = EXCLUDED.atualizado_em, registrado_em = NOW()""")

    with engine.begin() as conexao:
        conexao.execute(comando)

    logger.info("Marcas d'agua atualizadas")