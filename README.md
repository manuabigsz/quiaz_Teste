# Quiz da ilha

Cinco quizzes estilo Kahoot, servidos pelo mesmo servidor, cada um com seu ranking:

- **Quiz geek** (`/`): 40 perguntas difíceis de filmes, séries, games, anime, HQs e RPG.
- **Quiz de conhecimentos gerais** (`/geral/`): 40 perguntas de IA, atualidades, mundo e conhecimentos gerais.
- **Quiz de games, Marvel e animes** (`/jogos/`): 40 perguntas de LoL, Minecraft, Terraria e outros jogos, Marvel e animes famosos.
- **Quiz de sobrevivência** (`/sobrevivencia/`): 40 perguntas de primeiros socorros, natureza, desastres e emergências.
- **Quiz da fazenda** (`/fazenda/`): 40 perguntas de marrecos e outros bichos, lavoura, solo e agro brasileiro.

Cada pessoa joga no próprio navegador e o resultado entra no ranking. Cada pergunta tem peso 1, 2 ou 3, e as difíceis valem mais.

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

- Quiz geek: salvo em `ranking.json`. Conhecimentos gerais: `ranking-geral.json`. Games: `ranking-jogos.json`. Sobrevivência: `ranking-sobrevivencia.json`. Fazenda: `ranking-fazenda.json`. Cada nome joga uma vez em cada quiz.
- Zerar (na máquina do servidor): `curl -X DELETE http://localhost:8080/api/scores` (geek) ou `curl -X DELETE http://localhost:8080/geral/api/scores` (gerais) ou `curl -X DELETE http://localhost:8080/jogos/api/scores` (games) ou `curl -X DELETE http://localhost:8080/sobrevivencia/api/scores` (sobrevivência) ou `curl -X DELETE http://localhost:8080/fazenda/api/scores` (fazenda).

## Arquivos

- `index.html`: o quiz geek (perguntas embutidas; abre até sem servidor, só que sem ranking)
- `geral.html`: o quiz de conhecimentos gerais, mesmo jogo com outras perguntas
- `jogos.html`: o quiz de games, Marvel e animes
- `sobrevivencia.html`: o quiz de sobrevivência
- `fazenda.html`: o quiz da fazenda
- `server.py`: servidor em Python, só biblioteca padrão
- `main.go`: o mesmo servidor em Go
- `Dockerfile`: para publicar no Railway, Northflank e afins
