# Arquitetura — Ingestão sample_mflix

```mermaid
flowchart TD
    CFG["YAML + JSON de configuração"] --> EXT["PyMongo<br/>Notebook 03"]
    MDB[("Atlas<br/>sample_mflix")] --> EXT
    EXT --> FILE[("Volume Landing<br/>JSONL por coleção e tentativa")]
    FILE --> CHECK{"Validação do lote"}
    CHECK -->|Válido| MERGE["MERGE por ID e SHA-256<br/>Inserção de pares inéditos"]
    MERGE --> DELTA[("Bronze Delta<br/>Partição por data UTC")]
    CHECK -->|Inválido| Q[("Quarentena<br/>Motivo e referência ao JSONL")]
    DELTA --> RECON["Reconciliação por lote e acumulada"]
    MDB -->|Projeção de IDs| RECON
    Q --> LOG[("Controle Delta<br/>Métricas, erros e watermarks")]
    RECON --> LOG
    LOG -->|Fronteira de SUCCESS| EXT
    LOG --> OBS["Consultas SQL e evidências"]
```

| Camada | Local | Garantia |
| --- | --- | --- |
| Origem | MongoDB Atlas `sample_mflix` | Uma conexão reutilizada, cursor paginado e filtro incremental no Atlas |
| Landing | `/Volumes/mflix/landing/arquivos` | JSONL por coleção e execução. Tentativas têm caminhos próprios; apenas um arquivo concluído é consumido |
| Bronze | `mflix.bronze.<coleção>` | Delta append-only por par ID e hash, com JSON canônico e linhagem técnica |
| Controle | `mflix.control.control_ingestion_log` | Uma linha por tentativa de execução da coleção, ligada ao arquivo lido e às métricas |
| Quarentena | `mflix.control.ingestion_quarantine` | Motivo, quantidade, execução e referência ao Landing, com retenção do arquivo original |

## Falhas e reexecução

Um lote inválido falha antes da escrita na Bronze. Depois de um `MERGE`, a reconciliação procura chaves e hashes ausentes do destino. Se essa etapa falhar, a Bronze pode já ter recebido dados, mas o controle registra `FAILED` com a watermark anterior. Reexecutar a mesma extração insere apenas pares inéditos. A reconciliação acumulada distingue chaves presentes em apenas um lado e versões históricas do mesmo ID.

## Tratamento de schema

As colunas técnicas são estáveis e o documento de origem inteiro fica em `raw_json`. Essa política preserva novos campos e tipos sem migração da Bronze. Uma camada Silver pode interpretar e converter os campos necessários ao consumo, com regras explícitas para tipos divergentes. Silver, dashboard e orquestração agendada ainda são bônus pendentes.

Os resultados históricos e a execução isolada estão em [Evidências](evidencias/README.md).
