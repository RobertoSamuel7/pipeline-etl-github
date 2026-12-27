from sqlalchemy import create_engine, text

from config import DATABASE_URL

def testar():
    engine = create_engine(DATABASE_URL)

    with engine.connect() as conexao:
        versao = conexao.execute(text('SELECT version()')).scalar()

        print(f'Conectado ao banco.')
        print(versao)

if __name__ == '__main__':
    testar()