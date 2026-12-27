import json
import logging
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path

from github_client import GitHubClient
from controle import ler_marca_dagua, aplicar_ddl_controle

logger = logging.getLogger(__name__)

PASTA_BRUTA = Path(__file__).resolve().parent.parent / 'data' / 'raw'

REPOSITORIOS = [
    'pandas-dev/pandas',
    'apache/airflow',
    'dbt-labs/dbt-core',
    'duckdb/duckdb',
]

def salvar_bruto(nome, dados):
    PASTA_BRUTA.mkdir(parents=True, exist_ok=True)

    carimbo = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    caminho = PASTA_BRUTA / f'{nome}_{carimbo}.json'

    with open(caminho, 'w', encoding='utf-8') as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)

    logger.info('Salvos %s registros em %s', len(dados), caminho.name)
    return caminho

def extrair_repositorio(cliente, nome_completo):
    return cliente.get(f'/repos/{nome_completo}').json()

def extrair_issues(cliente, nome_completo, desde=None, maximo=1000):
    params = {'state': 'all', 'sort': 'updated', 'direction': 'desc'}
    if desde is not None:
        params['since'] = desde.isoformat()
    gerador = cliente.get_paginado(f'/repos/{nome_completo}/issues', params)
    return list(islice(gerador, maximo))

def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
    )

    aplicar_ddl_controle()

    cliente = GitHubClient()

    metadados = []
    for nome in REPOSITORIOS:
        logger.info('Extraindo metadados de %s', nome)
        dados = extrair_repositorio(cliente, nome)

        if dados['full_name'] != nome:
            logger.warning(
                'O repositorio %s respondeu como %s. Usando o nome canonico.', nome, dados['full_name'],
            )
        metadados.append(dados)
    salvar_bruto('repositorios', metadados)

    for dados in metadados:
        nome = dados['full_name']
        desde = ler_marca_dagua(nome)

        if desde is None:
            logger.info('Extraindo issues de %s (carga completa)', nome)
        else:
            logger.info('Extraindo issues de %s desde %s', nome, desde)
        issues = extrair_issues(cliente, nome, desde=desde)
        
        salvar_bruto(f'issues_{nome.replace('/', '__')}', issues)

if __name__ == '__main__':
    main()
