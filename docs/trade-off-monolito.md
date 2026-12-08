# Trade-off: monolito × versão distribuída

Comparação medida em 08/12/2026 entre a branch [`monolito`](https://github.com/LPfontes/RadioSync/tree/monolito) (o sistema original, um processo só) e a versão distribuída da Entrega 3.

## Resumo

- **Para os ouvintes, com a carga testada, não há diferença relevante.** A latência de propagação e o desvio de sincronização são de poucos milissegundos nos dois.
- **A versão distribuída ganha** no tempo de resposta do envio de músicas, em não perder trabalho quando um processo morre e em permitir mais de uma réplica.
- **O monolito ganha** em consumo de recursos, simplicidade e, na configuração padrão, no tempo para um lote de músicas ficar pronto.

## Resultados

Cada cenário de carga rodou duas vezes em cada sistema (os dois valores aparecem separados por `/`).

### Ouvintes

| Medida (p95) | Monolito | Distribuída |
|---|---|---|
| LOAD-01: propagação com 500 ouvintes | 8 / 10 ms | 10 / 11 ms |
| LOAD-05: desvio de sincronização | 2,0 / 2,5 ms | 1,5 / 1,5 ms |
| LOAD-03: propagação com 200 ouvintes, antes dos envios | 6 / 5 ms | 7 / 7 ms |
| LOAD-03: propagação durante 20 envios | 8 / 5 ms | 7 / 7 ms |
| Erros no WebSocket | 0% | 0% |

### Envio de músicas (20 envios simultâneos de 4 minutos cada)

| Medida | Monolito | Distribuída |
|---|---|---|
| Resposta ao envio, p95 (LOAD-03) | 5,43 / 5,49 s | 218 / 163 ms |
| 20 faixas prontas, 1 worker (padrão) | 5,7 / 5,8 s | 31,8 / 29,3 s |
| 20 faixas prontas, 4 workers | não se aplica | 12,5 / 9,3 s |

O monolito converte dentro da requisição e usa todos os núcleos da máquina (pico perto de 1000% de CPU, ou 10 núcleos). A versão distribuída responde logo e converte depois; cada worker é limitado a 1,5 CPU e 2 conversões simultâneas (`docker-compose.yml`). Por isso a música demora mais para aparecer, e em troca a conversão não toma a máquina inteira (pico de 153% a 190% de CPU somando todos os contêineres).

### Falhas e réplicas

| Situação | Monolito | Distribuída |
|---|---|---|
| Processo que converte é morto durante o envio | O cliente recebe erro de conexão e a faixa é perdida. A estação sobrevive. (1 execução) | O envio já tinha sido aceito; a faixa fica pronta em 21,3 s (4 execuções) |
| Quem cai junto nessa falha | API e WebSocket, porque são o mesmo processo | Só o worker; os ouvintes estão em outro serviço |
| Duas réplicas do servidor | Estação criada numa dá `404` na outra | Estado compartilhado no Redis; ver LOAD-02 e RES-01 em [resultados](resultados-testes.md) |

### Custo

| Medida | Monolito | Distribuída |
|---|---|---|
| Contêineres | 2 (servidor e provedor de token do YouTube) | 14 |
| Memória em repouso | ~12 MiB o servidor (~100 MiB com o provedor) | ~700 MiB |
| Memória máxima, LOAD-01 | 25 / 28 MiB | 679 / 714 MiB |
| Memória máxima, LOAD-03 | 576 / 583 MiB | 1028 / 891 MiB |
| CPU mediana, LOAD-01 | 3% / 3% | 8% / 8% |
| Imagens | 1 (436 MB) | 5 (53 a 443 MB cada) |

Os valores da versão distribuída incluem banco, fila, armazenamento, gateway e observabilidade. Nos cenários de carga, o provedor de token do YouTube não estava junto do monolito.

## O que se ganha e o que se paga

| Decisão | Ganho | Preço |
|---|---|---|
| Fila e worker separados (ADR-0002) | Resposta em milissegundos; nova tentativa após falha | RabbitMQ para operar; música demora mais a ficar pronta com 1 worker |
| Redis para estado e Pub/Sub (ADR-0001) | Várias réplicas de WebSocket | Mais um salto e mais um componente |
| Postgres e MinIO (ADR-0006) | Dados fora do disco de um único processo | Dois serviços com estado a mais |
| Gateway (ADR-0005) | Limite de taxa e autenticação na borda | Mais um salto; envios em rajada de um mesmo IP são recusados |
| Observabilidade (ADR-0009) | Métricas e traces | Memória e contêineres extras |

## Quando escolher cada um

Para uma rádio pequena, com poucas centenas de ouvintes numa máquina só e envios ocasionais, **o monolito basta** e é mais barato de operar. A versão distribuída se justifica quando é preciso responder rápido a envios, não perder trabalho em falhas, atualizar ou escalar partes separadamente ou passar de uma máquina.

## Limites desta comparação

- Uma máquina só (10 núcleos), com k6 e sistemas disputando os mesmos recursos; poucas execuções, sem estudo de variância.
- A carga não saturou nenhum dos dois, então ela **não mostra** qual aguenta mais ouvintes.
- Com 10 núcleos, a conversão não atrasou o WebSocket do monolito. O efeito esperado em máquina pequena não foi testado.
- O áudio de teste é sintético (ruído rosa, 192 kb/s).
- A branch `monolito` é anterior às correções de segurança (sem autenticação de admin, CORS aberto e sem limite de taxa), então não é uma comparação de funcionalidades iguais.
- Na versão distribuída, os envios do LOAD-03 e do lote foram direto à Media API, sem o limite de taxa do gateway.
- Memória e CPU vêm de amostras de `docker stats` a cada poucos segundos.

Como reproduzir: [`tests/comparacao/`](../tests/comparacao/README.md).
