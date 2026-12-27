CREATE SCHEMA IF NOT EXISTS controle;

CREATE TABLE IF NOT EXISTS controle.marca_dagua (
    repositorio TEXT PRIMARY KEY,
    atualizado_em TIMESTAMPTZ NOT NULL,
    registrado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);