# Trabalho 6 — Comparação de Tecnologias de Invocação de Serviços Remotos

**Disciplina:** Computação Distribuída

| Nome | Matrícula |
|---|---|
| Marcelo Souto Cruz | 2224167 |

## Objetivo e serviço

Comparar quatro interfaces do mesmo serviço de gerenciamento de catálogo musical. O serviço oferece criação, consulta por ID, listagem, atualização integral e exclusão de usuários, músicas e playlists. Permite adicionar ou remover uma música de uma playlist e executar as cinco consultas acadêmicas listadas na metodologia.

| Entidade | Atributos | Restrições |
|---|---|---|
| Usuário | `id`, `name`, `age` | Nome preenchido e idade inteira a partir de zero |
| Música | `id`, `name`, `artist` | Nome e artista preenchidos |
| Playlist | `id`, `name`, `owner_id`, `music_ids` | Um proprietário existente e uma ou mais músicas existentes, sem repetições |

Cada usuário pode possuir zero ou mais playlists. Cada música pode integrar zero ou mais playlists. Os IDs são inteiros positivos gerados por entidade. A faixa numérica pública segue o limite superior de `Int` no GraphQL e de `int32` no contrato gRPC. A sequência preserva a ordem de inclusão das músicas. Excluir um usuário remove as playlists que ele possui. Excluir uma música remove suas associações somente quando todas as playlists afetadas conservam ao menos uma faixa. A validação acontece antes de modificar as associações.

## Arquitetura

```mermaid
flowchart LR
    REST --> S[Serviços de catálogo]
    SOAP --> S
    GraphQL --> S
    gRPC --> S
    S --> D[Modelos e exceções Pydantic]
    S --> R[Repositórios]
    R --> M[Memória do processo]
```

As interfaces convertem mensagens e traduzem exceções em status HTTP, SOAP Faults, erros GraphQL ou status gRPC. Os repositórios geram IDs em sequência e entregam cópias dos registros. O estado interno de uma playlist usa uma tupla para preservar a validação das associações. Um bloqueio reentrante protege operações que atravessam repositórios. Cada processo recebe um catálogo independente preenchido pelo mesmo gerador determinístico.

## Origem e características

| Tecnologia | Origem e formato | Vantagens | Custos e desvantagens |
|---|---|---|---|
| SOAP | SOAP 1.1 foi publicado como nota do W3C em 2000. A família define mensagens XML com envelope, corpo e Fault. Esta implementação expõe SOAP 1.1 e WSDL pelo Spyne. | O WSDL descreve operações e tipos para ferramentas como Zeep. | Parsing, validação e envelope XML acrescentam trabalho e bytes. A interoperabilidade depende da versão e do binding. |
| REST | Roy Fielding formalizou o estilo na tese de 2000. A interface implementada endereça recursos por URI, usa métodos HTTP e produz JSON. | Métodos e status têm semântica familiar. FastAPI gera OpenAPI para inspeção e integração. | Respostas de recurso têm formato fixo. Combinar várias visões pode exigir chamadas adicionais. |
| GraphQL | Criado no Facebook em 2012 e publicado como código aberto em 2015. O esquema tipado organiza consultas e mutações. | O consumidor seleciona os campos necessários. As consultas relacionais do catálogo retornam listas tipadas com uma chamada ao serviço por resolver. | A execução inclui análise e validação da consulta e resolução dos campos. O custo depende da seleção solicitada. |
| gRPC | O projeto do Google evoluiu da experiência com a infraestrutura interna Stubby. A implementação usa HTTP/2, operações unárias e mensagens Protocol Buffers. | O contrato gera stubs tipados. O formato binário é adequado à troca de mensagens estruturadas. | A inspeção manual do payload requer ferramentas e o cliente precisa de suporte ao protocolo e ao contrato. |

SOAP e gRPC expõem operações nomeadas. REST usa recursos e métodos HTTP. GraphQL oferece um esquema navegável e permite selecionar os atributos da resposta. As quatro interfaces preservam os mesmos dados de negócio na carga principal.

## Execução no Windows

Em um clone novo, execute a partir da raiz do repositório no PowerShell com o Python 3.11 instalado.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python scripts/compile_proto.py
python -m pytest -v
```

Inicie a interface desejada em um terminal com o ambiente virtual ativo. Para executar mais de uma, use terminais separados. As interfaces escutam em `127.0.0.1`.

| Interface | Comando | Porta padrão | Contrato e prontidão |
|---|---|---:|---|
| REST | `python -m src.server rest` | 8001 | `/docs`, `/openapi.json`, `GET /health` |
| SOAP | `python -m src.server soap` | 8002 | `/?wsdl`, operação `Health` |
| GraphQL | `python -m src.server graphql` | 8003 | `/graphql` com GraphiQL e consulta `{ health }` |
| gRPC | `python -m src.server grpc` | 50051 | [catalog.proto](src/interfaces/grpc/catalog.proto), RPC `Health` |

### Benchmark opcional

Encerre os servidores iniciados manualmente antes de executar o runner. Use um nome de lote novo para preservar os resultados publicados. Os comandos abaixo executam o smoke test, executam a campanha completa opcional de 48 medições e geram os artefatos da nova campanha.

```powershell
python -m benchmark.runner --smoke --batch smoke-local
python -m benchmark.runner --batch campanha-local --resume
python -m benchmark.analyze --batch campanha-local
```

## Exemplos de utilização das tecnologias

Cada exemplo lista as músicas da playlist 1 e imprime o ID, o nome e o artista das faixas. Execute-o a partir da raiz do repositório, com o servidor correspondente ativo.

### REST com HTTPX

```python
import httpx

response = httpx.get("http://127.0.0.1:8001/playlists/1/music", timeout=10)
response.raise_for_status()
print([(music["id"], music["name"], music["artist"]) for music in response.json()])
```

### SOAP com Zeep

```python
from zeep import Client

client = Client("http://127.0.0.1:8002/?wsdl")
music_list = client.service.ListPlaylistMusic(entity_id=1)
print([(music.id, music.name, music.artist) for music in music_list])
```

### GraphQL com HTTPX

```python
import httpx

query = """
query ($playlistId: Int!) {
  list_playlist_music(entity_id: $playlistId) { id name artist }
}
"""
response = httpx.post(
    "http://127.0.0.1:8003/graphql",
    json={"query": query, "variables": {"playlistId": 1}},
    timeout=10,
)
response.raise_for_status()
payload = response.json()
if payload.get("errors"):
    raise RuntimeError(payload["errors"])
music_list = payload["data"]["list_playlist_music"]
print([(music["id"], music["name"], music["artist"]) for music in music_list])
```

### gRPC com grpcio

```python
import grpc

from src.interfaces.grpc import catalog_pb2, catalog_pb2_grpc

with grpc.insecure_channel("127.0.0.1:50051") as channel:
    stub = catalog_pb2_grpc.MusicCatalogStub(channel)
    response = stub.ListPlaylistMusic(catalog_pb2.Id(entity_id=1), timeout=10)
    print([(music.id, music.name, music.artist) for music in response.items])
```

## Validação funcional

A suíte automatizada teve 16 testes aprovados e zero reprovados. Os testes cobriram as quatro interfaces, a equivalência funcional das respostas e das operações, as regras de negócio e a integridade dos relacionamentos entre usuários, músicas e playlists.

## Ambiente experimental

O smoke test rodou em Windows 11, build 26300, com CPU AMD64 Family 25 Model 33, 12 processadores lógicos, 15,93 GiB de RAM, Python 3.11.9 e Locust 2.48.0. O inventário de versões efetivamente executadas, os parâmetros e o horário UTC de conclusão são registrados em cada execução. [Metadados do smoke test](results/raw/smoke/rest_smoke_2u_r1.json).

Os servidores usam um processo por tecnologia. REST e GraphQL rodam sob Uvicorn. REST usa rotas síncronas delegadas ao pool de threads do AnyIO, com limite de 32. GraphQL usa a execução assíncrona do Strawberry, com resolvers síncronos que executam no event loop. SOAP usa Spyne com validação lxml e um adaptador WSGI concorrente com 32 threads sob Uvicorn. O servidor gRPC usa um pool de 32 threads. Os clientes são HTTPX nas duas interfaces JSON, Zeep/Requests em SOAP e grpcio integrado ao gevent no gRPC. Há um cliente por usuário simulado, com timeout configurado em 30 segundos. Servidor e gerador de carga executam em processos separados na mesma máquina.

## Metodologia

O runner verifica a porta, inicia o servidor, preenche um catálogo novo e aguarda a operação de saúde. O dataset possui 1.000 usuários, 5.000 músicas e 2.000 playlists com 5 a 20 músicas distintas cada. A seed é 42. Cada usuário simulado sorteia IDs válidos a partir de uma sequência pseudoaleatória por usuário e repetição. Cada bloco de cinco chamadas contém uma ocorrência de cada consulta, com ordem embaralhada:

1. Listar todos os usuários.
2. Listar todas as músicas.
3. Listar as playlists de um usuário.
4. Listar as músicas de uma playlist.
5. Listar as playlists que contêm uma música.

As consultas GraphQL da campanha incluem todos os atributos de negócio retornados pelas demais interfaces. Cada usuário aguarda 200 ms entre chamadas. A taxa de criação é 20 usuários por segundo. Assim que os clientes terminam de se inicializar, o aquecimento dura 15 s. A janela seguinte dura 60 s. As chamadas iniciadas nessa janela são registradas ao terminar, inclusive durante o encerramento controlado. As chamadas iniciadas no aquecimento ficam fora das tabelas. O runner executa um cenário por vez e encerra o servidor que iniciou. O modo `--resume` reaproveita execuções completas quando os parâmetros registrados coincidem.

| Cenário | Usuários | Aquecimento | Medição | Repetições por tecnologia |
|---|---:|---:|---:|---:|
| Baixa | 10 | 15 s | 60 s | 3 |
| Moderada | 50 | 15 s | 60 s | 3 |
| Alta | 100 | 15 s | 60 s | 3 |
| Estresse | 200 | 15 s | 60 s | 3 |

O CSV bruto registra operação, latência em milissegundos, bytes de payload, sucesso e detalhe da falha. A latência mede a chamada do ponto de vista do cliente e inclui transporte, processamento e decodificação. A vazão total divide o número de chamadas pela duração da janela. A vazão útil aplica a mesma fórmula às chamadas bem-sucedidas. A análise calcula total, sucessos, falhas, taxa de erros, latências média, mínima, máxima e mediana, p95, p99 e desvio padrão populacional por execução. A consolidação usa média e desvio padrão amostral entre repetições. As médias de p95 e p99 descrevem os percentis de cada execução. O tamanho médio considera as respostas bem-sucedidas. Para REST, GraphQL e SOAP, mede-se o corpo recebido, incluindo o envelope próprio da interface. Para gRPC, mede-se a mensagem Protobuf serializada. Cabeçalhos, enquadramento do transporte e bytes de rede ficam fora dessa métrica.

Filtros disponíveis incluem `--technology grpc`, `--scenario baixa`, `--duration 60`, `--repetitions 3` e `--warmup 15`. Use `--batch` para identificar um novo lote de parâmetros.

## Resultados

### Validação do pipeline

O smoke test usou dois usuários, 3 s de aquecimento e uma janela de 6 s por interface. Cada interface executou as cinco operações. As 157 requisições registradas foram bem-sucedidas.

| Interface | Requisições | Falhas | Req/s | Latência média (ms) | p95 (ms) | p99 (ms) | Payload médio (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| REST | 50 | 0 | 8,33 | 28,48 | 89,09 | 113,15 | 56.321 |
| SOAP | 20 | 0 | 3,33 | 338,48 | 1.143,41 | 1.413,77 | 154.554 |
| GraphQL | 36 | 0 | 6,00 | 109,29 | 346,75 | 352,56 | 59.445 |
| gRPC | 51 | 0 | 8,50 | 23,45 | 84,37 | 120,68 | 28.199 |

[Dados brutos](results/raw/smoke) · [Tabela por execução](results/tables/smoke/execucoes.csv) · [Tabela consolidada](results/tables/smoke/consolidado.csv)

[Gráficos do smoke test](results/charts/smoke)

Antes da campanha, foi executada uma verificação separada do cliente gRPC com 200 usuários, 3 s de aquecimento e 8 s de medição. Foram registradas 560 chamadas sem falha, com pico de 200 chamadas em voo. [Metadados da verificação do gRPC](results/raw/preflight-grpc/grpc_estresse_200u_r1.json).

### Campanha principal

As 48 execuções válidas produziram **133.841 requisições**, com **130.631 sucessos** e **3.210 falhas** (2,40% do total). A campanha levou **1 h 20 min 18 s** entre a primeira inicialização registrada e o fim da última execução. Esse intervalo inclui aquecimentos, inicializações e retomada. As janelas medidas somam 48 minutos. Os 48 pares CSV/JSON passaram por validação de configuração, integridade, duplicidade e ausência de sobreposição.

Cada linha da tabela consolida três repetições. A coluna de vazão indica média e desvio padrão amostral. A latência média, a mediana, o p95, o p99, a taxa de erros e o payload são médias dos respectivos valores por execução. Em particular, p95 e p99 são médias de percentis por execução. O payload usa apenas respostas bem-sucedidas.

| Usuários | Interface | Requisições | Req/s ± DP | Sucessos/s | Latência média (ms) | Mediana (ms) | p95 (ms) | p99 (ms) | Erros (%) | Payload (bytes) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | REST | 6.412 | 35,62 ± 1,57 | 35,62 | 73,92 | 63,73 | 172,16 | 240,10 | 0,00 | 59.933 |
| 10 | SOAP | 1.375 | 7,64 ± 1,05 | 7,64 | 933,72 | 803,89 | 2.188,40 | 2.921,10 | 0,00 | 130.313 |
| 10 | GraphQL | 4.767 | 26,48 ± 6,24 | 26,48 | 189,88 | 162,02 | 479,28 | 584,55 | 0,00 | 60.298 |
| 10 | gRPC | 7.766 | 43,14 ± 1,95 | 43,14 | 25,48 | 14,49 | 74,58 | 112,56 | 0,00 | 30.853 |
| 50 | REST | 12.745 | 70,81 ± 4,29 | 70,81 | 501,84 | 502,43 | 848,70 | 1.087,86 | 0,00 | 60.472 |
| 50 | SOAP | 1.508 | 8,38 ± 0,32 | 8,34 | 4.424,28 | 4.327,63 | 8.027,33 | 8.765,43 | 0,40 | 125.292 |
| 50 | GraphQL | 4.951 | 27,51 ± 10,46 | 27,51 | 1.794,94 | 1.789,58 | 2.549,46 | 2.756,95 | 0,00 | 60.979 |
| 50 | gRPC | 14.812 | 82,29 ± 23,28 | 82,29 | 431,55 | 419,68 | 731,30 | 886,44 | 0,00 | 30.903 |
| 100 | REST | 14.630 | 81,28 ± 20,15 | 81,28 | 1.077,80 | 1.056,19 | 1.490,03 | 1.770,59 | 0,00 | 59.736 |
| 100 | SOAP | 1.760 | 9,78 ± 0,81 | 9,67 | 7.143,60 | 6.369,12 | 16.978,48 | 25.902,65 | 1,03 | 125.877 |
| 100 | GraphQL | 4.710 | 26,17 ± 7,58 | 25,92 | 3.592,36 | 3.051,64 | 4.164,17 | 21.336,59 | 1,12 | 60.249 |
| 100 | gRPC | 16.956 | 94,20 ± 19,56 | 94,20 | 891,69 | 905,64 | 1.271,38 | 1.529,44 | 0,00 | 30.888 |
| 200 | REST | 13.700 | 76,11 ± 9,33 | 76,11 | 2.447,27 | 2.434,99 | 2.998,40 | 3.188,18 | 0,00 | 60.261 |
| 200 | SOAP | 2.264 | 12,58 ± 1,33 | 10,19 | 12.274,83 | 7.222,24 | 32.430,79 | 34.291,68 | 20,48 | 124.354 |
| 200 | GraphQL | 8.278 | 45,99 ± 1,18 | 30,93 | 3.593,23 | 2.180,92 | 14.828,82 | 30.037,09 | 32,97 | 60.843 |
| 200 | gRPC | 17.207 | 95,59 ± 20,43 | 95,59 | 1.951,37 | 1.966,44 | 2.667,70 | 3.023,97 | 0,00 | 30.948 |

[Dados brutos](results/raw/principal) · [Métricas por execução](results/tables/principal/execucoes.csv) · [Consolidação](results/tables/principal/consolidado.csv) · [Falhas por operação e repetição](results/tables/principal/falhas.csv)

![Requisições por segundo](results/charts/principal/rps.png)
![Latência média em milissegundos](results/charts/principal/mean_ms.png)
![Média do p95 por execução](results/charts/principal/p95_ms.png)
![Média do p99 por execução](results/charts/principal/p99_ms.png)
![Taxa de erros](results/charts/principal/error_pct.png)
![Tamanho médio do payload das respostas bem-sucedidas](results/charts/principal/mean_payload_bytes.png)
![Vazão conforme o aumento da carga](results/charts/principal/escalabilidade.png)
![Vazão observada em cada repetição](results/charts/principal/variabilidade.png)

## Análise crítica

**Vazão, latência e escalabilidade.** O gRPC teve a maior vazão média, a menor latência média e os menores p95 e p99 médios nos quatro níveis testados. A vazão subiu de 43,14 para 95,59 req/s. O ganho entre 100 e 200 usuários foi de aproximadamente 1,5%, enquanto a latência média mais que dobrou nesse intervalo. O REST atingiu seu pico em 100 usuários, com 81,28 req/s, e caiu para 76,11 req/s em 200, quando a latência média chegou a 2,45 s. As duas implementações completaram todas as chamadas medidas com sucesso.

**Comportamento sob falhas.** Com 200 usuários, o GraphQL registrou 45,99 tentativas/s e 30,93 sucessos/s. O SOAP registrou 12,58 tentativas/s e 10,19 sucessos/s. As maiores taxas médias por execução foram 32,97% no GraphQL e 20,48% no SOAP. O GraphQL acumulou 2.755 falhas em toda a campanha, das quais 2.441 foram recusas de conexão e 314 foram timeouts. O SOAP acumulou 455 falhas, com 211 timeouts, 153 recusas e 91 conexões reiniciadas ou abortadas. As mensagens mostram os sintomas observados nos clientes. Os registros disponíveis não estabelecem a causa de cada recusa.

**Tamanho do payload.** O gRPC apresentou o menor tamanho médio nos quatro níveis, entre 30.853 e 30.948 bytes por resposta bem-sucedida. Na consulta que lista todas as 5.000 músicas, com 10 usuários, cada resposta bem-sucedida teve 136.606 bytes em gRPC, 260.627 em REST, 260.651 em GraphQL e 540.919 em SOAP. Essa comparação fixa a operação e a quantidade de dados de negócio. O formato binário do Protobuf e a estrutura XML do SOAP ajudam a explicar a diferença de tamanho observada.

**Estabilidade entre repetições.** A mediana do coeficiente de variação da vazão útil nos quatro níveis foi de 9,16% para REST, 10,58% para SOAP, 21,07% para gRPC e 29,56% para GraphQL. Pelo critério adotado, REST foi o mais estável no conjunto e teve o menor coeficiente em 10 e 200 usuários. SOAP teve a menor dispersão em 50 e 100, mas alcançou 38,60% em 200. Com três repetições por combinação, esses valores descrevem a dispersão observada na campanha.

### Infraestrutura e limitações

A primeira passagem registrou 27 recusas ao reabrir uma porta e um timeout na leitura inicial do WSDL do SOAP com 200 usuários. Essas 28 tentativas terminaram antes da medição. A retomada reaproveitou as 20 execuções válidas e coletou apenas as 28 pendentes. O runner passou a aguardar a liberação da porta e verificar os processos filhos iniciados no Windows. O gerador de carga passou a sincronizar o início das chamadas com o término da inicialização de todos os clientes. Todas as execuções válidas, inclusive as nove anteriores a essa sincronização, tiveram 15 s de aquecimento após a inicialização dos clientes e uma janela de 60 s. O procedimento de inicialização pode ter contribuído para diferenças entre repetições. [Registro das tentativas](results/raw/principal/errors.log) · [Logs arquivados](results/raw/principal/invalidated).

O servidor e o gerador de carga dividiram CPU e memória e usaram loopback. Os lotes foram executados por tecnologia, em ordem fixa e com retomada posterior das pendências. Variações temporais do ambiente podem ter influenciado a dispersão. A carga é de malha fechada e contém operações de tamanhos diferentes. O conjunto de operações observado pode variar nos limites da janela e entre as respostas bem-sucedidas. A cobertura de campos foi a mesma nas quatro interfaces. O tamanho médio por execução também depende dessa composição.

A serialização e a decodificação de XML, a execução de resolvers do GraphQL no event loop, os pools de threads, o bloqueio do catálogo e a integração gRPC com HTTP/2 e Protobuf são fatores técnicos que podem explicar diferenças de desempenho. O experimento não isolou o custo de cada componente. Os valores representam o comportamento conjunto dos servidores, clientes, bibliotecas e hardware avaliados.

## Conclusão

As quatro interfaces cumpriram a mesma especificação funcional. Neste ambiente, o gRPC apresentou a maior vazão total e os menores valores médios de latência e payload nas quatro cargas. O REST apresentou a menor dispersão relativa típica de vazão útil entre as repetições. O ganho pequeno de vazão do gRPC entre 100 e 200 usuários, acompanhado pelo aumento da latência, e a queda de vazão do REST em 200 usuários são indícios de saturação nos níveis avaliados. As implementações SOAP e GraphQL acumularam falhas sob carga, com maior concentração em 200 usuários. A comparação é descritiva e não estabelece significância estatística ou limites exatos de saturação.

## Referências

- W3C. *Simple Object Access Protocol (SOAP) 1.1*, 2000. [Nota SOAP 1.1](https://www.w3.org/TR/2000/NOTE-SOAP-20000508/).
- W3C. *SOAP Version 1.2 Part 1: Messaging Framework*, segunda edição. [Recomendação SOAP 1.2](https://www.w3.org/TR/soap12-part1/).
- Fielding, Roy T. *Architectural Styles and the Design of Network-based Software Architectures*, 2000. [Capítulo 5](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm).
- GraphQL Foundation. *GraphQL Specification* e guia oficial. [Especificação](https://spec.graphql.org/September2025/) · [Guia GraphQL](https://graphql.org/learn/).
- Ryan, Louis. *gRPC Motivation and Design Principles*, 2015. [Histórico e princípios](https://grpc.io/blog/principles/) · [Introdução ao gRPC](https://grpc.io/docs/what-is-grpc/introduction/).
- Documentação das bibliotecas. [FastAPI](https://fastapi.tiangolo.com/) · [Uvicorn](https://www.uvicorn.org/) · [Spyne](https://spyne.io/docs/latest/) · [lxml](https://lxml.de/) · [Zeep](https://docs.python-zeep.org/) · [Strawberry](https://strawberry.rocks/docs/) · [gRPC Python](https://grpc.io/docs/languages/python/) · [Pydantic](https://docs.pydantic.dev/) · [Pytest](https://docs.pytest.org/) · [HTTPX](https://www.python-httpx.org/) · [Locust](https://docs.locust.io/en/stable/testing-other-systems.html) · [Pandas](https://pandas.pydata.org/docs/) · [Matplotlib](https://matplotlib.org/stable/).
