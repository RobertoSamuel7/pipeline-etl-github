import time
import logging
from venv import logger

import requests

from config import GITHUB_API_URL, HEADERS

LIMITE_MINIMO = 50
MAX_TENTATIVAS = 3

class GitHubClient:
    def __init__(self):
        self.sessao = requests.Session()
        self.sessao.headers.update(HEADERS)

    def _checar_limite(self, resposta):
        restante = resposta.headers.get('X-RateLimit-Remaining')
        reset = resposta.headers.get('X-RateLimit-Reset')

        if restante is None or reset is None:
            return

        restante = int(restante)
        if restante > LIMITE_MINIMO:
            return

        espera = max(int(reset) - int(time.time()), 0) + 5
        logger.warning(
            'Limite quase no fim (%s restantes). Aguarndando %s segundos.',
            restante,
            espera,
        )
        time.sleep(espera)

    def get(self, endpoint, params=None):
        url = endpoint if endpoint.startswith('http') else f'{GITHUB_API_URL}{endpoint}'

        for tentativa in range(1, MAX_TENTATIVAS + 1):
            try:
                resposta = self.sessao.get(url, params=params, timeout=30)
            except requests.RequestException as erro:
                if tentativa == MAX_TENTATIVAS:
                    raise
                espera = 2 ** tentativa
                logger.warning('Falha de rede (%s). Nova tentativa em %ss.', erro, espera)
                time.sleep(espera)
                continue

            if resposta.status_code == 403 and 'rate limit' in resposta.text.lower():
                self._checar_limite(resposta)
                continue

            resposta.raise_for_status()
            self._checar_limite(resposta)
            return resposta

        raise RuntimeError(f'Falha ao acessar {url} apos {MAX_TENTATIVAS} tentativas.')

    def get_paginado(self, endpoint, params=None):
        params = dict(params or {})
        params.setdefault('per_page', 100)

        url = endpoint
        while url:
            resposta = self.get(url, params=params)
            yield from resposta.json()

            url = resposta.links.get('next', {}).get('url')
            params = None