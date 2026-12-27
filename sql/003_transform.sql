

INSERT INTO marts.dim_tempo (
    data, ano, trimestre, mes, nome_mes, dia, dia_semana, nome_dia, fim_de_semana
)

SELECT d::DATE,
       EXTRACT(YEAR FROM d)::INT,
       EXTRACT(QUARTER FROM d)::INT,
       EXTRACT(MONTH FROM d)::INT,
       TRIM(TO_CHAR(d, 'TMMonth')),
       EXTRACT(DAY     FROM d)::INT,
       EXTRACT(ISODOW  FROM d)::INT,
       TRIM(TO_CHAR(d, 'TMDay')),
       EXTRACT(ISODOW FROM d) IN (6, 7)
FROM generate_series('2010-01-01'::DATE, '2027-12-31'::DATE, '1 day') AS D
ON CONFLICT (data) DO NOTHING;


INSERT INTO marts.dim_repositorio (
    id_repositorio, nome_completo, organizacao, nome, linguagem, estrelas, forks, criado_em
)

SELECT (conteudo ->> 'id')::BIGINT,
       conteudo ->> 'full_name',
       conteudo -> 'owner' ->> 'login',
       conteudo ->> 'name',
       conteudo ->> 'language',
       (conteudo ->> 'stargazers_count')::INT,
       (conteudo ->> 'forks_count')::INT,
       (conteudo ->> 'created_at')::DATE
FROM staging.repositorios
ON CONFLICT (id_repositorio) DO UPDATE
SET nome_completo = EXCLUDED.nome_completo,
    organizacao   = EXCLUDED.organizacao,
    nome          = EXCLUDED.nome,
    linguagem     = EXCLUDED.linguagem,
    estrelas      = EXCLUDED.estrelas,
    forks         = EXCLUDED.forks,
    criado_em     = EXCLUDED.criado_em;


INSERT INTO marts.dim_usuario (id_usuario, login, tipo, eh_bot)
SELECT u.id_usuario,
       u.login,
       u.tipo,
       u.tipo = 'Bot'
         OR u.login LIKE '%[bot]'
         OR u.login IN ('meeseeksmachine', 'codecov-commenter', 'github-actions')
FROM (
    SELECT (conteudo -> 'user' ->> 'id')::BIGINT AS id_usuario,
           MIN(conteudo -> 'user' ->> 'login')   AS login,
           MIN(conteudo -> 'user' ->> 'type')    AS tipo
    FROM staging.issues
    WHERE conteudo -> 'user' ->> 'id' IS NOT NULL
    GROUP BY 1
) AS u
ON CONFLICT (id_usuario) DO UPDATE
SET login  = EXCLUDED.login,
    tipo   = EXCLUDED.tipo,
    eh_bot = EXCLUDED.eh_bot;


INSERT INTO marts.fato_tickets (
    id_ticket, sk_repositorio, sk_autor, tipo, estado, numero, titulo, criado_em, fechado_em, dias_para_fechar, qtd_comentarios, qtd_etiquetas
)
SELECT (i.conteudo ->> 'id')::BIGINT,
        R.sk_repositorio,
        U.sk_usuario,
        CASE 
            WHEN jsonb_exists(i.conteudo, 'pull_request') THEN 'pull_request'
            ELSE 'issue'
        END,
        i.conteudo ->> 'state',
        (i.conteudo ->> 'number')::INT,
        I.conteudo ->> 'title',
        (i.conteudo ->> 'created_at')::TIMESTAMPTZ,
        (I.conteudo ->> 'closed_at')::TIMESTAMPTZ,
        CASE 
            WHEN i.conteudo ->> 'closed_at' IS NULL THEN NULL
            ELSE ROUND(
                EXTRACT(EPOCH FROM (
                    (I.conteudo ->> 'closed_at')::TIMESTAMPTZ - (i.conteudo ->> 'created_at')::TIMESTAMPTZ
                )) / 86400.0
            , 2)
        END,
        (i.conteudo ->> 'comments')::INT,
        jsonb_array_length(COALESCE(I.conteudo -> 'labels', '[]'::JSONB))
FROM staging.issues i
JOIN marts.dim_repositorio r 
    ON r.nome_completo = i.repositorio
LEFT JOIN marts.dim_usuario u
  ON u.id_usuario = (i.conteudo -> 'user' ->> 'id')::BIGINT
ON CONFLICT (id_ticket) DO UPDATE
SET sk_repositorio   = EXCLUDED.sk_repositorio,
    sk_autor         = EXCLUDED.sk_autor,
    tipo             = EXCLUDED.tipo,
    estado           = EXCLUDED.estado,
    numero           = EXCLUDED.numero,
    titulo           = EXCLUDED.titulo,
    criado_em        = EXCLUDED.criado_em,
    fechado_em       = EXCLUDED.fechado_em,
    dias_para_fechar = EXCLUDED.dias_para_fechar,
    qtd_comentarios  = EXCLUDED.qtd_comentarios,
    qtd_etiquetas    = EXCLUDED.qtd_etiquetas;