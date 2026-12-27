CREATE SCHEMA IF NOT EXISTS staging;

CREATE TABLE IF NOT EXISTS staging.repositorios (
    id              BIGINT,
    nome_completo   TEXT,
    arquivo_origem  TEXT        NOT NULL,
    carregado_em    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    conteudo        JSONB       NOT NULL
);

CREATE TABLE IF NOT EXISTS staging.issues (
    id              BIGINT,
    repositorio     TEXT,
    arquivo_origem  TEXT            NOT NULL,
    carregado_em    TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    conteudo        JSONB           NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_staging_repositorios_id
    ON staging.repositorios (id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_staging_issues_id
    ON staging.issues (id);

