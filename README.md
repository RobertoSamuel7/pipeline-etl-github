# Pipeline de ETL: análise de projetos open source

Pipeline de dados que extrai informações da API do GitHub, trata e modela em um banco PostgreSQL, permitindo analisar a saúde e o ritmo de contribuição de projetos do ecossistema de engenharia de dados.

Projeto construído com foco em **engenharia de dados**, não apenas em extração. A ênfase está nos problemas que aparecem depois que o `requests.get` funciona: paginação, limite de requisição, falha de rede, idempotência, carga incremental e validação de qualidade.

## Arquitetura

```mermaid
flowchart LR
    A[API do GitHub] --> B[data/raw<br/>JSON bruto]
    B --> C[schema staging<br/>JSONB + linhagem]
    C --> D[schema marts<br/>modelo estrela]
    D --> E[consultas<br/>analíticas]
```

O pipeline é dividido em camadas, cada uma com uma responsabilidade:

| Camada | Onde vive | O que guarda |
|---|---|---|
| Bruta | `data/raw/*.json` | Resposta da API exatamente como veio, com carimbo de tempo |
| Staging | schema `staging` | JSONB com colunas de linhagem (arquivo de origem, data de carga) |
| Marts | schema `marts` | Modelo dimensional em estrela, pronto para consumo |
| Controle | schema `controle` | Marca d'água da carga incremental |

A camada bruta é imutável. Qualquer correção na transformação é reprocessada a partir dela, sem precisar consultar a API de novo.

## Stack

- **Python** — requests, SQLAlchemy, psycopg2, python-dotenv
- **PostgreSQL 16** — rodando em container Docker
- **Docker Compose** — para subir o banco de forma reproduzível

## Modelo de dados

Esquema estrela com três dimensões e uma tabela fato:

- `dim_repositorio` — projeto, organização, linguagem, estrelas, forks
- `dim_usuario` — autor, com marcação de robô
- `dim_tempo` — calendário completo
- `fato_tickets` — uma linha por issue ou pull request, com tempo até o fechamento, contagem de comentários e etiquetas

As chaves substitutas (`sk_`) são estáveis entre execuções, e as chaves estrangeiras são reais, garantidas pelo banco.

## Como executar

Pré-requisitos: Python 3.11+, Docker e um token de acesso pessoal do GitHub (sem nenhum escopo marcado, apenas para elevar o limite de requisições).

```bash
# 1. Ambiente virtual e dependências
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# 2. Configuração
copy .env.example .env        # e preencha os valores

# 3. Subir o banco
docker compose up -d

# 4. Rodar o pipeline
cd src
python extract.py
python load_staging.py
python transform.py
```

## Decisões de engenharia

**Camada bruta imutável.** O JSON é gravado em disco antes de qualquer tratamento. Erro na transformação se corrige reprocessando arquivo, não refazendo extração.

**Paginação por cabeçalho `Link`.** A API informa a próxima página em cabeçalho HTTP. A travessia é feita com gerador, então o consumo pode parar antes do fim sem baixar páginas desnecessárias.

**Controle de limite de requisição.** A cada resposta, o cliente lê quanto resta do teto horário. Abaixo de um limiar, ele calcula o tempo até a reposição e aguarda.

**Nova tentativa com espera exponencial.** Falha de rede é esperada, não excepcional. Três tentativas com espera crescente, para não martelar um servidor já instável.

**ELT, não ETL.** A transformação acontece em SQL dentro do Postgres, não em pandas. O dado já está no banco, e o banco é melhor em junção e agregação.

**Idempotência por `UPSERT`.** Nenhum `TRUNCATE`. Rodar duas vezes produz o mesmo resultado que rodar uma, e as chaves substitutas permanecem estáveis.

**Carga incremental com marca d'água.** Uma tabela de controle guarda o `updated_at` mais recente já carregado por repositório. A execução seguinte pede à API apenas o que mudou depois disso, com margem de segurança de 10 minutos para absorver defasagem de relógio e registro atrasado. A sobreposição é segura justamente por causa da idempotência.

**Reconciliação automática.** Ao fim da transformação, o pipeline compara a contagem de linhas entre staging e fato. Divergência derruba a execução com erro explícito, em vez de entregar número errado em silêncio.

**Nome nunca é chave de junção.** Um dos repositórios monitorados foi renomeado no GitHub, e a junção por nome passou a descartar mil linhas sem gerar erro. A correção foi passar a usar o nome canônico devolvido pela API e registrar a divergência no log.

## Armadilhas tratadas

**Pull requests disfarçados de issues.** O endpoint `/issues` do GitHub devolve pull requests junto com issues, porque internamente um PR é uma issue com código anexado. Em um dos repositórios, 90% do que parecia issue era PR. Os dois têm ciclo de vida completamente diferente: a mediana de tempo até o fechamento é de cerca de 25 dias para issues e de meio dia para pull requests. Misturá-los produziria uma métrica sem significado. O modelo os separa pela coluna `tipo`, derivada da presença da chave `pull_request` no JSON.

**Robôs classificados como usuários.** O campo `type` da API nem sempre marca bots como `Bot`. Uma conta de automação respondia sozinha por 11% dos registros, classificada como `User`. A dimensão de usuário guarda tanto o valor original quanto uma marcação própria (`eh_bot`), derivada de três regras combinadas.

**Média versus mediana.** Em distribuições de tempo, algumas issues abertas há anos distorcem a média. No conjunto analisado, a média de dias até o fechamento era sete vezes maior que a mediana. As consultas analíticas usam mediana.

## Limitações conhecidas

- A detecção de robôs é heurística e cobre apenas casos conhecidos. Contas de automação não listadas e que o GitHub classifica como `User` passam despercebidas.
- A extração traz os registros mais recentemente atualizados, limitada a um teto por repositório. Não é uma carga histórica completa.
- Os pull requests vêm do endpoint de issues, portanto não trazem informações específicas de código, como commits ou linhas alteradas.

## Próximas etapas

- Orquestração e agendamento das execuções
- Testes automatizados da camada de transformação
- Dashboard sobre o modelo dimensional