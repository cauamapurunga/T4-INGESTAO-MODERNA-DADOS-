# Evidências de execução

As tabelas abaixo foram exportadas de uma consulta somente leitura em `mflix.control.control_ingestion_log`. Os PNGs são visualizações das linhas retornadas pela consulta; os CSVs contêm os valores correspondentes em formato legível por máquina.

| Cenário | Resultado | Arquivos |
| --- | --- | --- |
| Carga inicial das seis coleções | 77.115 documentos lidos e gravados. São cinco cargas full e a leitura inicial de `comments`, que usa modo incremental com watermark vazia. | [PNG](execucao_01_full_load.png) · [CSV](execucao_01_full_load.csv) |
| Incremental sem novidades | `comments` com 0 lidos, 0 gravados e watermark inalterada. | [PNG](execucao_02_incremental_sem_novidades.png) · [CSV](execucao_02_incremental_sem_novidades.csv) |
| Incremental com dados novos | `comments` com 3 lidos, 3 gravados e watermark avançada. | [PNG](execucao_03_incremental_com_dados.png) · [CSV](execucao_03_incremental_com_dados.csv) |

```sql
SELECT collection, load_type, watermark_inicial, watermark_final,
       qtd_lida_origem, qtd_gravada_destino, status, start_time
FROM mflix.control.control_ingestion_log
WHERE status = 'SUCCESS'
ORDER BY start_time;
```

As três linhas de demonstração incremental foram posteriormente removidas da origem e da Bronze. A evidência representa o evento registrado no log. O diagnóstico posterior encontrou três outros IDs somente na origem, posteriores à watermark verificada naquele momento.

## Quarentena e reconciliação da revisão atual

Teste separado executado em Databricks Serverless no schema `mflix.validacao_t4_7b68ce5e91`, com origem sintética.

| Verificação | Resultado observado |
| --- | --- |
| Carga inicial | 1 documento lido e gravado |
| Reexecução | 0 documentos lidos e gravados; Bronze manteve 1 linha |
| Lote inválido | 1 ocorrência `ID_INVALIDO` na quarentena; execução `FAILED` |
| Watermark no erro | Valor inicial igual ao final |
| Reconciliação acumulada | Métricas preenchidas nas 2 execuções bem-sucedidas |

A validação isolada cobre os novos caminhos de qualidade. As três evidências com Atlas são anteriores à revisão atual.
