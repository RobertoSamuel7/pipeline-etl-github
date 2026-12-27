import logging
from pathlib import Path
from sqlalchemy import text
from db import engine

logger = logging.getLogger(__name__)

PASTA_SQL = Path(__file__).resolve().parent.parent / 'sql'

ARQUIVOS = ['002_marts.sql', '003_transform.sql']

def executar(nome_arquivo):
    caminho = PASTA_SQL / nome_arquivo
    comandos = caminho.read_text(encoding='utf-8')

    with engine.begin() as conexao:
        conexao.execute(text(comandos))

    logger.info('Executado: %s', nome_arquivo)

def validar():
    with engine.connect() as conexao:
        em_staging = conexao.execute(
            text('SELECT COUNT(*) FROM STAGING.ISSUES')
        ).scalar()
        no_fato = conexao.execute(
            text('SELECT COUNT(*) FROM MARTS.FATO_TICKETS')
        ).scalar()
    if em_staging != no_fato:
        raise ValueError(
            f'Reconciliacao falhou: {em_staging} linhas em staging, '
            f'{no_fato} no fato. {em_staging - no_fato} perdidas na transformacao.'
        )
    logger.info('Reconciliacao ok: %s linhas em staging e no fato.', em_staging)

def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
    )

    for arquivo in ARQUIVOS:
        executar(arquivo)

    validar()

if __name__ == '__main__':
    main()