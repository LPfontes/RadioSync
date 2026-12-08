# Comparação monolito × versão atual

Resultados em [`docs/trade-off-monolito.md`](../../docs/trade-off-monolito.md).

```bash
# monolito: compilar a partir da branch e subir na rede da stack isolada
git worktree add /tmp/mono origin/monolito && docker build -t cmp-mono /tmp/mono
tests/stack-isolada/up.sh
docker run -d --name cmp-mono --network iso_default -e JWT_SECRET="$(openssl rand -hex 32)" cmp-mono

# música de teste (4 min de ruído rosa, 192 kb/s; não vai para o git)
docker run --rm --entrypoint ffmpeg -v "$PWD/tests/load":/o cmp-mono \
  -f lavfi -i "anoisesrc=d=240:c=pink" -ac 2 -b:a 192k /o/musica4min.mp3

# carga (com um sistema parado enquanto mede o outro)
export COMPOSE_NETWORK=iso_default
BASE_URL=http://cmp-mono:8080 tests/load/run.sh load-01 -e MONOLITO=1
BASE_URL=http://cmp-mono:8080 tests/load/run.sh load-03 -e MONOLITO=1 -e ARQUIVO=musica4min.mp3
tests/load/run.sh load-03 -e ARQUIVO=musica4min.mp3 -e UPLOAD_BASE_URL=http://media:8084

# lote e falha: ver o cabeçalho de medir.py
```
