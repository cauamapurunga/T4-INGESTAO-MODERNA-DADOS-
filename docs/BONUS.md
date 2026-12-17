# Bônus do trabalho

Os cinco itens abaixo somam 17 pontos na rubrica e estão sujeitos ao teto de 15. O repositório inclui os artefatos e seus testes locais. A execução do teste isolado, a criação do job e a importação do dashboard no workspace produzem evidências distintas.

| Item | Entrega | Evidência de encerramento |
| --- | --- | --- |
| Silver de filmes (+4) | `src/silver.py` e notebook `05_silver_movies` | Notebook `06_validacao_bonus` verifica a versão mais recente, elenco, gêneros, contrato e reexecução |
| Orquestração (+4) | Bundle `databricks.yml` e `resources/ingestion.job.yml` | Job visível em Lakeflow Jobs, com as três tarefas, política de retry, agenda pausada e notificação |
| Observabilidade (+3) | `dashboards/Observabilidade-Mflix.lvdash.json` e três consultas SQL versionadas | Dashboard importado em um SQL warehouse do workspace, com as consultas renderizadas |
| Testes (+3) | `tests/`, incluindo normalização, hash, watermark e contrato | Saída de `python -m pytest -q` e execução das verificações Spark no notebook isolado |
| Data contract (+3) | `contracts/bronze.json`, `src/contracts.py` e notebook `03` | Conferência de configuração e watermark automática, antes da escrita, com lote inválido encaminhado à quarentena |

## Executar a verificação isolada

No Git folder atualizado, selecione compute Serverless e execute `notebooks/06_validacao_bonus`. O notebook usa dados sintéticos e cria um schema exclusivo `mflix.validacao_bonus_...`. Ele grava a própria Bronze de teste, publica a Silver duas vezes, compara o SHA-256 com o valor calculado em Python e executa as consultas do dashboard sobre um log sintético. O resultado esperado é `PASSOU`. O notebook conserva as tabelas de evidência no schema de teste.

## Publicar a Silver de filmes

O notebook `05_silver_movies` lê apenas a Bronze. A publicação padrão tem como destino `mflix.silver`; os parâmetros `source_bronze` e `silver_schema` permitem validar outro destino. Use o notebook isolado para testes. A execução no schema oficial depende da autorização para publicar a Silver.

| Objeto | Grão |
| --- | --- |
| `movies_versions` | Um par `(_source_id, _record_hash)`. O `MERGE` só insere versões inéditas |
| `movies` | Um filme por `_source_id`. A versão é escolhida pela data da ingestão e, em empate, pelo hash |
| `movie_cast` | Um membro de elenco por filme e nome |
| `movie_genres` | Um gênero por filme e gênero |

Campos `imdb` e `tomatoes` são achatados. Números BSON e strings numéricas válidas são convertidos para inteiro ou decimal binário. Campos ausentes ficam nulos e arrays ausentes ficam vazios. Valores incompatíveis são registrados em `quality_issues`; o JSON canônico permanece na Bronze. A fonte de normalização é a versão mais recente **registrada na Bronze**, de acordo com a data de ingestão Delta.

## Criar e validar o job

O bundle usa a conexão autenticada da Databricks CLI. Informe o e-mail de notificação com a variável `failure_email`.

```powershell
databricks bundle validate -t dev --profile trabalho-final --var "failure_email=SEU_EMAIL"
databricks bundle deploy -t dev --profile trabalho-final --var "failure_email=SEU_EMAIL"
```

O deploy cria a configuração do job com o agendamento diário pausado. A sequência é Bronze → verificação da Bronze → Silver. O job limita a concorrência a uma execução e a ingestão tem até dois retries adicionais com intervalo de 60 s. Cada tarefa tem timeout, e a falha do job notifica o e-mail configurado. A configuração e o secret do ambiente precisam estar disponíveis antes da primeira execução. O notebook de secrets fica fora do job.

Alternativamente, no workspace, crie um Lakeflow Job Serverless com as mesmas tarefas, dependências e configurações do YAML, apontando para os notebooks no Git folder atualizado. Mantenha a agenda pausada. O job principal grava na Bronze e na Silver, por isso a validação sintética é feita separadamente pelo notebook `06`.

## Importar o dashboard

No Databricks, abra **Dashboards → Import dashboard from file**, selecione `dashboards/Observabilidade-Mflix.lvdash.json` e escolha um warehouse SQL do workspace. O painel consulta `mflix.control.control_ingestion_log` usando a identidade do usuário conectado. Ele mostra volume diário, documentos lidos e gravados, duração média, taxa de falha e última execução e métricas de qualidade por coleção. A taxa usa execuções com status `FAILED` sobre todas as linhas do controle. A coluna de lotes medidos sinaliza históricos anteriores à persistência das métricas.

[Job e tarefas](https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-types) · [Importação de dashboard](https://docs.databricks.com/aws/en/dashboards/automate/import-export)
