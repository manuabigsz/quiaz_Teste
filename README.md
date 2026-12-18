# Quiz geek da ilha

Quiz estilo Kahoot com 40 perguntas difíceis de cultura geek: filmes, séries, games, anime, HQs e RPG. Cada pessoa joga no próprio navegador e o resultado entra num ranking compartilhado.

## Rodar local

```bash
python server.py        # ou: go run .
```

O terminal mostra o endereço pra mandar pra galera (ex.: `http://10.x.x.x:8080`). Outra porta: `python server.py 9000` ou `go run . -addr :9000` (os dois também leem a variável `PORT`).

## Publicar no Render

1. Suba este repositório no GitHub.
2. No Render: **New > Blueprint**, escolha o repositório. O `render.yaml` já configura um web service Python no plano free.
3. Mande o link `https://<nome>.onrender.com` pra galera.

No plano free o serviço dorme depois de 15 minutos sem acesso (o primeiro acesso depois disso demora cerca de um minuto) e o `ranking.json` some quando ele reinicia. Para uma tarde de jogo, tudo certo.

## Ranking

- Salvo em `ranking.json`; cada nome joga uma vez.
- Zerar (na máquina do servidor): `curl -X DELETE http://localhost:8080/api/scores`.

## Arquivos

- `index.html`: o jogo (perguntas embutidas; abre até sem servidor, só que sem ranking)
- `server.py`: servidor em Python, só biblioteca padrão
- `main.go`: o mesmo servidor em Go
