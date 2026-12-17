# Auditoria e matriz de requisitos

**Data da auditoria** 17/12/2026 · **Base publicada** `c423c70` · **Branch local** `feat/finalizacao-trabalho-ingestao`

O Git folder do Databricks estava na `main`, também em `c423c70`, com duas alterações locais: `03_ingestao_bronze.ipynb` modificado e `04_validacao_qualidade.ipynb` adicionado. As duas versões foram exportadas sem outputs e preservadas em cópia local. A branch incorpora as células de ingestão e validação. As células antigas de demonstração e limpeza ficaram somente na cópia de preservação.

## O que foi confirmado no Databricks

Consultas somente leitura em notebook separado do Git folder, no Databricks Free Edition com Spark 4.2.0. As consultas do MongoDB retornaram contagens e, para a comparação de `comments`, projetaram `_id` e `date`. O notebook imprimiu somente métricas agregadas.

| Coleção | Modo | MongoDB | Linhas Bronze | IDs distintos na Bronze |
| --- | --- | ---: | ---: | ---: |
| `movies` | `full` | 23.539 | 23.539 | 23.539 |
| `comments` | `incremental` por `date` | 50.329 | 50.326 | 50.326 |
| `users` | `full` | 185 | 185 | 185 |
| `theaters` | `full` | 1.564 | 1.564 | 1.564 |
| `sessions` | `full` | 1 | 1 | 1 |
| `embedded_movies` | `full` | 1.500 | 1.500 | 1.500 |
| **Total** | | **77.118** | **77.115** | **77.115** |

As seis tabelas são Delta, particionadas por `_ingestion_date`, com as cinco colunas de R4. No momento da consulta, cada uma tinha tantos pares distintos de ID e hash quanto linhas. A tabela de controle tinha 10 registros `SUCCESS`, as cinco novas colunas de qualidade e zero linhas com `qtd_preparada` preenchida. A qualidade incorporada ao notebook `03` segue pendente de execução ponta a ponta.

### Incidente em `comments`

- O histórico de controle confirmou as três evidências obrigatórias: carga inicial das seis coleções (77.115 linhas), incremental sem novidades (0 lidas, 0 gravadas) e incremental com dados novos (3 lidas, 3 gravadas).
- O marcador dos três registros de teste retornou zero ocorrências na origem e na Bronze. O histórico Delta registrou uma exclusão anterior de três linhas.
- A watermark de `comments` continua em `2026-12-17T03:27:32.652+00:00`, gravada na execução com os três registros de teste. Os três IDs que só existiam na origem estavam depois dessa fronteira e eram elegíveis pelo filtro atual. Zero IDs existiam só na Bronze. Esse é um retrato do momento da leitura do banco compartilhado.
- Uma recuperação retroativa tem justificativa quando houver IDs elegíveis ausentes com datas anteriores ou iguais à fronteira. O diagnóstico atual permite preservar a watermark. Antes de eventual migração, testar fronteiras, reexecução e dados atrasados em um schema isolado.

## Rubrica obrigatória

| Critério | Arquivo e estado atual | Alteração ou validação necessária | Teste e evidência | Status |
| --- | --- | --- | --- | --- |
| R1 · Pipeline genérica · 15 | `02`, `03`, `04`, `config/`, `src/config.py`, `src/extractor.py`. As seis coleções usam o mesmo fluxo. JSON versionado e configuração geral em YAML na branch. | Separar carga e controle em módulos reutilizáveis e validar configuração e imports no Git folder Serverless. Adicionar as duas entradas `jobs/` do guia. | Configuração validada localmente para as seis coleções. Seis cargas registradas no Databricks. | Núcleo confirmado. Integração modular pendente. |
| R2 · Eficiência · 15 | `src/extractor.py`, `03`. Cursor em lotes de 1.000, fluxo de documentos sem materialização integral, reuso de cliente e filtro na origem. Retry com backoff implementado na branch. | Verificar em Serverless, documentar quatro técnicas no README e usar projeção em consultas auxiliares. | Três testes locais com mocks cobrem recuperação após falha parcial, limite de tentativas, falha de permissão e lote vazio. Diagnóstico executado com projeção de `_id` e `date`. | Quatro técnicas no código. Validação integrada e documentação pendentes. |
| R3 · Incremental e idempotência · 15 | `03`. Cursor por `comments.date > watermark` e `MERGE` de inserção por `_source_id` e `_record_hash`. | Definir tratamento de timestamp igual e chegada tardia. Testar compatibilidade com o histórico, falhas antes e depois do `MERGE` e migração isolada. Preservar o cenário de 0 documentos lidos sem novidades. | Três cenários históricos conferidos. Teste antigo de idempotência com dez documentos relatado na passagem de contexto. Reexecutar com dados sintéticos e guardar evidência. | Núcleo confirmado. Casos de fronteira e nova evidência pendentes. |
| R4 · Rastreabilidade · 10 | `03` e tabelas `mflix.bronze.*`. As cinco colunas foram confirmadas. A branch fixa o timestamp UTC uma vez por lote e vincula o arquivo de Landing no log. | Validar schema aditivo e junção pelo UUID entre arquivo, Bronze e controle em ambiente isolado. | Consulta real confirmou as colunas e partições. Alteração da branch passou por verificação sintática local. | Colunas comprovadas. Ajuste local pendente de teste integrado. |
| R5 · Controle · 10 | `03`, `mflix.control.control_ingestion_log`. Log Delta com histórico e migração aditiva. | Cobrir `FAILED` e `PARTIAL`, falha de reconciliação e falha do log após `MERGE`. Garantir recuperação idempotente e watermark exclusiva de `SUCCESS`. | Consulta real confirmou 10 linhas `SUCCESS` e as cinco novas métricas no schema, ainda sem preenchimento. | Parcial. |
| R6 · Bronze fiel · 15 | `03`, `src/extractor.py`. Extended JSON canônico, SHA-256 e `MERGE` append-only. | Documentar preservação de BSON e política de acesso aos campos sensíveis. Resolver a orientação divergente nos exemplos do professor antes de alterar a projeção da Bronze. | Delta e partições confirmados nas seis tabelas. Teste local confirmou wrappers `$oid` e `$numberInt`. | Estratégia e catálogo confirmados. Política e evidências complementares pendentes. |
| R7 · Schema drift e inválidos · 10 | `03`. `raw_json` preserva documentos heterogêneos. A leitura usa `FAILFAST`; a quarentena ainda falta. | Implementar rescue restrito com chave da execução, motivo, origem e conteúdo necessário à recuperação. Cobrir JSON malformado, ID, hash e watermark inválidos. | Saída histórica no Databricks confirma quatro documentos sintéticos com schema variável. Teste da quarentena pendente. | Parcial. |
| R8 · Reconciliação e qualidade · 5 | `03` valida o lote e usa `LEFT ANTI JOIN` com ID e hash. `04` compara contagens acumuladas e exibe resultado. | Persistir resultado acumulado por execução. Medir IDs só na origem, IDs históricos só na Bronze, versões legítimas e pares duplicados. Documentar os limiares e testar que reprovação impede avanço. | Diagnóstico real comparou IDs de `comments`. O controle ainda não contém métricas por lote preenchidas. | Parcial. |
| Documentação · 5 | `docs/ARQUITETURA.md` ainda é o modelo original. Esta matriz registra a auditoria. | Produzir `README.md`, diagrama real, decisões técnicas, evidências nos caminhos do `SEND_WORK.md`, `CONTRIBUICOES.md` e roteiro de 15 minutos. | Conferir a árvore final e usar prints originais ou saídas sanitizadas do controle. | Pendente. |

## Bônus escolhidos

| Bônus | Estado verificado | Evidência necessária para fechar |
| --- | --- | --- |
| Lakeflow Jobs · +4 | A lista consultada mostrou o job anterior `pipeline_movies`. Falta um job próprio do trabalho. | Fluxo com dependências e agendamento pausado, retry, timeout e notificação. Evidência de execução em destino isolado. |
| Silver de `movies` · +4 | `mflix.silver` vazio na consulta. | Modelo com filme, elenco e gêneros em tabelas distintas, seleção determinística de versão, conversão de wrappers BSON e testes de integridade. |
| Observabilidade · +3 | Nenhum dashboard apareceu na lista consultada. | SQL versionado, dashboard conectado ao controle e prova de funcionamento. |
| Testes automatizados · +3 | Três testes locais de extração passam. | Ampliar cobertura de hash, watermark, qualidade, schema drift, falhas, Silver e contrato. |
| Data Contract · +3 | Sem contrato formal versionado. | Contrato técnico da Bronze e contrato de transformação da Silver com validação automática. |

Os itens escolhidos somam 17 pontos possíveis, sujeitos ao teto de 15 do professor.

## Ordem de conclusão

1. Completar os testes da branch sem usar a fonte compartilhada para gerar dados. Priorizar quarentena, reconciliação acumulada e falhas do incremental.
2. Validar o pipeline modular e os cenários completos em um schema isolado. Preservar a Bronze e a watermark oficiais durante essa etapa.
3. Entregar Silver, job separado inicialmente pausado, observabilidade e contratos. Revisar suporte no Free Edition antes da publicação.
4. Fechar documentação, evidências e apresentação. Completar `CONTRIBUICOES.md` com grupo, turma, matrículas e contribuições reais. Preparar o texto do PR com as três execuções.
5. Revisar a segurança antes da publicação. O commit herdado `44b92eb` continha valores com aparência de credencial em `code-samples/create-secret.py` e `code-samples/create_catalog.sql`. Os valores foram removidos do conteúdo atual da branch. O histórico continua intacto e a validade dos valores é desconhecida. Solicitar ao responsável pela origem a rotação ou revogação de valores ativos.

O enunciado pede fidelidade da Bronze, enquanto `docs/SAMPLE_MFLIX.md` traz orientações de exclusão para alguns campos. A branch mantém a política de fidelidade da implementação existente. A saída pública deve conter somente métricas e evidências agregadas. Confirmar o tratamento desses campos com o professor caso a divergência afete a avaliação.

## Fontes

- [Enunciado e rubrica](https://github.com/leivio/T4-INGESTAO-MODERNA-DADOS-/blob/main/trabalho_final_ingestao_moderna.md)
- [Instruções de entrega](https://github.com/leivio/T4-INGESTAO-MODERNA-DADOS-/blob/main/SEND_WORK.md)
