CREATE SCHEMA IF NOT EXISTS marts;

CREATE TABLE IF NOT EXISTS marts.dim_repositorio (
    sk_repositorio SERIAL PRIMARY KEY,
    id_repositorio BIGINT NOT NULL UNIQUE,
    nome_completo TEXT NOT NULL,
    organizacao TEXT,
    nome TEXT,
    linguagem TEXT,
    estrelas INTEGER,
    forks INTEGER,
    criado_em DATE
);

CREATE TABLE IF NOT EXISTS marts.dim_usuario (
    sk_usuario SERIAL PRIMARY KEY,
    id_usuario BIGINT NOT NULL UNIQUE,
    login TEXT NOT NULL,
    tipo TEXT 
);

ALTER TABLE marts.dim_usuario
    ADD COLUMN IF NOT EXISTS eh_bot BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS marts.dim_tempo (
    data DATE PRIMARY KEY,
    ano INTEGER NOT NULL,
    trimestre INTEGER NOT NULL,
    mes INTEGER NOT NULL,
    nome_mes TEXT NOT NULL,
    dia INTEGER NOT NULL,
    dia_semana INTEGER NOT NULL,
    nome_dia TEXT NOT NULL,
    fim_de_semana BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS marts.fato_tickets (
    sk_ticket SERIAL PRIMARY KEY,
    id_ticket BIGINT NOT NULL,
    sk_repositorio INTEGER NOT NULL REFERENCES marts.dim_repositorio(sk_repositorio),
    sk_autor INTEGER REFERENCES marts.dim_usuario(sk_usuario),
    tipo TEXT NOT NULL,
    estado TEXT NOT NULL,
    numero INTEGER,
    titulo TEXT,
    criado_em TIMESTAMPTZ NOT NULL,
    fechado_em TIMESTAMPTZ,
    dias_para_fechar NUMERIC(10,2),
    qtd_comentarios INTEGER,
    qtd_etiquetas INTEGER
);

CREATE INDEX IF NOT EXISTS ix_fato_repositorio ON marts.fato_tickets(sk_repositorio);
CREATE INDEX IF NOT EXISTS ix_fato_tipo ON marts.fato_tickets(tipo, estado);
CREATE INDEX IF NOT EXISTS ix_fato_criado ON marts.fato_tickets(criado_em);

CREATE UNIQUE INDEX IF NOT EXISTS uq_fato_tickets_id
    ON marts.fato_tickets (id_ticket);