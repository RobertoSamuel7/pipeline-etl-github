import requests

from config import GITHUB_API_URL, HEADERS

def testar_conexao():
    url = f'{GITHUB_API_URL}/user'
    resposta = requests.get(url, headers=HEADERS, timeout=30)

    resposta.raise_for_status()

    dados = resposta.json()
    print(f'Conectado como: {dados['login']}')
    print(f'Repositorios publicos: {dados['public_repos']}')

    limite = resposta.headers.get('X-RateLimit-Limit')
    restante = resposta.headers.get('X-RateLimit-Remaining')
    print(f'Limite de requisicoes: {restante} de {limite} restantes')

if __name__ == '__main__':
    testar_conexao()