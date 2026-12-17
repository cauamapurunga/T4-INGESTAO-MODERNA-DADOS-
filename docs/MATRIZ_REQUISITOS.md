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
| R1 · Pipeline genérica · 15 | Configuração YAML e JSON, módulos e notebooks genéricos, entradas em `jobs/`. | Executar a revisão na configuração definitiva. | Cargas históricas para as seis coleções, configuração validada e teste em Serverless. | Implementado. Execução integrada com Atlas pendente. |
| R2 · Eficiência · 15 | Lotes de 1.000, leitura linha a linha, conexão reutilizada, retry com backoff, filtro incremental e projeção de ID na reconciliação. | Validar desempenho no volume real da revisão atual. | Testes locais do extrator e justificativas no README. | Implementado e documentado. |
| R3 · Incremental e idempotência · 15 | Watermark de SUCCESS, `date > watermark`, MERGE append-only por ID e hash. | Cobrir empate, evento atrasado e falha após o MERGE. | Três cenários no histórico e reexecução sintética com 0 lidos e 0 gravados. | Validado nos cenários demonstrados. |
| R4 · Rastreabilidade · 10 | Cinco colunas Bronze, timestamp UTC, UUID e arquivo Landing no log. | Conferir linhagem da revisão nas seis coleções em conjunto. | Colunas confirmadas no Databricks e caminho completo exercitado no teste isolado. | Verificado em catálogo e em teste isolado. |
| R5 · Controle · 10 | Log Delta por coleção com métricas, parâmetros, status e resultados de validação. | Verificar evolução aditiva no catálogo principal e o caso de interrupção após o MERGE. | Dez SUCCESS históricos, dois SUCCESS e um FAILED com watermark preservada no schema isolado. | Validado para SUCCESS e FAILED. |
| R6 · Bronze fiel · 15 | Extended JSON canônico, SHA-256, Delta append-only e partição por data. | Confirmar política de acesso aos campos sensíveis no destino. | Seis tabelas e partições verificadas; teste de tipos BSON e schema variável. | Implementado e documentado. |
| R7 · Schema drift e inválidos · 10 | `raw_json` preserva o documento. Lotes inválidos mantêm o JSONL e registram motivo, quantidade, execução e caminho na quarentena. | Confirmar a implantação da revisão no catálogo principal. | Nove testes unitários de validação e um `ID_INVALIDO` confirmado em Serverless isolado. | Validado em isolamento. |
| R8 · Reconciliação e qualidade · 5 | Contagens, nulos e duplicidades por lote, anti-join por ID e hash e reconciliação acumulada persistida por execução. | Confirmar preenchimento no catálogo principal. | Dois SUCCESS com métricas persistidas no teste isolado; diagnóstico histórico comparou IDs de comments. | Validado em isolamento. |
| Documentação · 5 | README, arquitetura, evidências, roteiro e registro inicial de contribuições. | Confirmar grupo, turma e matrículas; finalizar o PR e a apresentação. | Três saídas reais do controle e evidência complementar isolada. | Documentação técnica pronta; dados de entrega pendentes. |

## Bônus escolhidos

| Bônus | Estado verificado | Evidência necessária para fechar |
| --- | --- | --- |
| Lakeflow Jobs · +4 | A lista consultada mostrou o job anterior `pipeline_movies`. Falta um job próprio do trabalho. | Fluxo com dependências e agendamento pausado, retry, timeout e notificação. Evidência de execução em destino isolado. |
| Silver de `movies` · +4 | `mflix.silver` vazio na consulta. | Modelo com filme, elenco e gêneros em tabelas distintas, seleção determinística de versão, conversão de wrappers BSON e testes de integridade. |
| Observabilidade · +3 | Nenhum dashboard apareceu na lista consultada. | SQL versionado, dashboard conectado ao controle e prova de funcionamento. |
| Testes automatizados · +3 | Três testes locais de extração passam. | Ampliar cobertura de hash, watermark, qualidade, schema drift, falhas, Silver e contrato. |
| Data Contract · +3 | Sem contrato formal versionado. | Contrato técnico da Bronze e contrato de transformação da Silver com validação automática. |

Os itens escolhidos somam 17 pontos possíveis, sujeitos ao teto de 15 do professor.

## Fechamento da entrega

1. Validar a revisão no catálogo principal após sincronizar a branch. A validação Serverless com origem sintética confirmou quarentena, reconciliação e watermark preservada em falha.
2. Confirmar grupo, turma, matrículas e contribuições. Usar as três saídas em [docs/evidencias](evidencias/README.md) no corpo do PR e realizar a apresentação.
3. Confirmar com o responsável a revogação ou rotação de valores ativos encontrados no histórico herdado. A revisão removeu os valores do conteúdo atual, preservando o histórico.

A Bronze preserva o documento inteiro conforme o enunciado. Os dados brutos continuam com acesso restrito; a saída pública contém exclusivamente contagens e metadados da execução.

## Fontes

- [Enunciado e rubrica](https://github.com/leivio/T4-INGESTAO-MODERNA-DADOS-/blob/main/trabalho_final_ingestao_moderna.md)
- [Instruções de entrega](https://github.com/leivio/T4-INGESTAO-MODERNA-DADOS-/blob/main/SEND_WORK.md)
