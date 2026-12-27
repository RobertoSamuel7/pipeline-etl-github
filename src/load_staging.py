import json
import logging
from pathlib import Path

from sqlalchemy import text
from db import engine
from extract import PASTA_BRUTA
from controle import gravar_marca_dagua

logger = logging.getLogger(__name__)

PASTA_SQL = Path(__file__).resolve().parent.parent / 'sql'

INSERIR_REPOSITORIO = text("""
    INSERT INTO staging.repositorios (id, nome_completo, arquivo_origem, conteudo)
    VALUES(:id, :nome_completo, :arquivo_origem, CAST(:conteudo AS JSONB))
    ON CONFLICT (id) DO UPDATE
    SET nome_completo  = EXCLUDED.nome_completo,
        arquivo_origem = EXCLUDED.arquivo_origem,
        carregado_em   = NOW(),
        conteudo       = EXCLUDED.conteudo""")

INSERIR_ISSUE = text("""
    INSERT INTO staging.issues (id, repositorio, arquivo_origem, conteudo)
    VALUES(:id, :repositorio, :arquivo_origem, CAST(:conteudo AS JSONB))
    ON CONFLICT (id) DO UPDATE
    SET repositorio    = EXCLUDED.repositorio,
        arquivo_origem = EXCLUDED.arquivo_origem,
        carregado_em   = NOW(),
        conteudo       = EXCLUDED.conteudo
        """)


def aplicar_ddl():
    caminho = PASTA_SQL / '001_staging.sql'
    comandos = caminho.read_text(encoding='utf-8')

    with engine.begin() as conexao:
        conexao.execute(text(comandos))

    logger.info('Estrutura de staging aplicada.')

def arquivo_mais_recente(padrao):
    arquivos = sorted(PASTA_BRUTA.glob(padrao))
    return arquivos[-1] if arquivos else None

def ler_json(caminho):
    with open(caminho, encoding='utf-8') as arquivo:
        return json.load(arquivo)

def carregar_repositorios():
    caminho = arquivo_mais_recente('repositorios_*.json')
    if caminho is None:
        logger.warning("Nenhum arquivo de repositorios encontrado.")
        return

    registros = ler_json(caminho)

    linhas = [
        {
        'id': item['id'],
        'nome_completo': item['full_name'],
        'arquivo_origem': caminho.name,
        'conteudo': json.dumps(item, ensure_ascii=False),
        }
        for item in registros
    ]

    with engine.begin() as conexao:
        conexao.execute(INSERIR_REPOSITORIO, linhas)

    logger.info('Carregadas %s repositorios de % s', len(linhas), caminho.name)

def carregar_issues():
    caminho_repos = arquivo_mais_recente('repositorios_*.json')
    if caminho_repos is None:
        logger.warning('Carregue os repositorios antes das issues.')
        return
    
    nomes = [item['full_name'] for item in ler_json(caminho_repos)]



    for nome in nomes:
        slug = nome.replace('/', '__')
        caminho = arquivo_mais_recente(f'issues_{slug}_*.json')

        if caminho is None:
            logger.warning('Nenhum arquivo de issues para %s.', nome)
            continue

        registros = ler_json(caminho)

        linhas = [
            {
                'id': item['id'],
                'repositorio': nome,
                'arquivo_origem': caminho.name,
                'conteudo': json.dumps(item, ensure_ascii=False),
            }
            for item in registros
        ]
        if not linhas:
            logger.info('Nenhuma issue nova em %s', nome)
            continue

        with engine.begin() as conexao:
            conexao.execute(INSERIR_ISSUE, linhas)

        logger.info('Carregadas %s issues de %s', len(linhas), nome)

def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
    )

    aplicar_ddl()
    carregar_repositorios()
    carregar_issues()
    gravar_marca_dagua()

if __name__ == '__main__':
    main()