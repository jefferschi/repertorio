# Repertório

Aplicação para a banda registrar músicas (cifra e letra em ChordPro) e montar repertórios de shows,
com modo palco que funciona offline em tablets e celulares Android.

**Stack:** Python 3.12 · Django 5.2 · PostgreSQL · HTMX · Alpine.js · Tailwind CSS · PWA

## Rodando no seu computador

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e Docker (para o PostgreSQL).

```bash
git clone https://github.com/jefferschi/repertorio.git
cd repertorio
cp .env.example .env              # configuração de desenvolvimento
docker compose up -d              # sobe o PostgreSQL
uv sync                           # instala as dependências
uv run python manage.py migrate   # cria as tabelas e os grupos Editor/Músico
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Acesse http://localhost:8000. Para testar no tablet ou celular na mesma rede Wi-Fi, rode
`uv run python manage.py runserver 0.0.0.0:8000`, adicione o IP do computador em
`DJANGO_ALLOWED_HOSTS` no `.env` e abra `http://IP-DO-COMPUTADOR:8000` no aparelho.

## Usuários e permissões

Não há cadastro aberto: os usuários são criados no painel admin (`/admin`).

| Grupo | Pode | Observação |
|---|---|---|
| **Editor** | criar, editar e apagar músicas e repertórios | marque também "Membro da equipe" para acessar o admin |
| **Músico** | visualizar e usar o modo palco | |

Os grupos são criados automaticamente no `migrate`. Para recriá-los: `uv run python manage.py configurar_grupos`.

## Estrutura

```
config/        configurações, URLs e página inicial
contas/        login, logout, grupos e permissões
musicas/       músicas, tags e tons
repertorios/   repertórios e a ordem/tom de cada música no show (regras em servicos.py)
palco/         modo palco e a API JSON do repertório (config/api.py, Django Ninja)
templates/     HTML (Django templates + HTMX)
assets/css/    entrada do Tailwind
static/        CSS gerado, bibliotecas JS (htmx, Alpine, ChordSheetJS) e js/ do app
tests/         testes (pytest)
```

## Comandos úteis

```bash
uv run pytest              # testes Python
node --test "tests/js/*.test.js"   # testes do módulo de cifras (JavaScript)
uv run ruff check .        # lint
uv run ruff format .       # formatação
scripts/css.sh             # gera o CSS do Tailwind (baixa o binário na 1ª vez)
scripts/css.sh --watch     # regera o CSS enquanto você edita templates
```

O CSS gerado (`static/css/app.css`) fica no Git, então o deploy não precisa de Node nem do Tailwind.

## Cifras

As músicas são guardadas em [ChordPro](https://www.chordpro.org/), com os acordes entre colchetes
no meio da letra: `[G]Quando a manhã [D]chega devagar`. Na tela de edição, basta colar a cifra no
formato "acorde em cima da letra" (como nos sites de cifra): ela é convertida automaticamente.
Na conversão:

- `[Intro]`, `[Refrão]` etc. viram títulos de seção (`{comment: Refrão}`);
- uma linha `Tom: G` preenche o campo de tom;
- linhas de tablatura (`e|---3---|`) viram blocos de tab.

A exibição e a transposição são feitas no navegador (`static/js/cifra.js`, usando a
[ChordSheetJS](https://github.com/martijnversluis/ChordSheetJS)), para funcionarem offline no futuro
modo palco. A notação dos acordes é mantida como foi escrita (`D4`, `A7M`, `C7+`).

## Modo palco

Na tela do repertório, toque em **▶ Modo palco**. Cada música aparece no tom do show, uma por vez,
com tela cheia, rolagem automática e a tela sempre ligada (esta última só funciona em HTTPS ou
em `localhost`).

| Ação | Toque | Teclado ou pedal Bluetooth |
|---|---|---|
| Próxima / anterior | botões ‹ ›, deslizar para os lados, lista ☰ | → / ← |
| Descer a tela (no fim da música, vai para a próxima) | rolar | PageDown, ↓ ou espaço |
| Subir a tela (no começo, volta para a anterior) | rolar | PageUp ou ↑ |

A maioria dos pedais Bluetooth funciona como teclado e envia PageDown/PageUp ou as setas.

A página do palco busca os dados em `GET /api/repertorios/<id>` (documentação em `/api/docs`,
com login).

## Plano

- [x] **Fase 1 — Base:** projeto, PostgreSQL, login, modelos, admin, grupos, testes, CI
- [x] **Fase 2 — Músicas:** lista com busca, edição com importação de cifra, transposição
- [x] **Fase 3 — Repertórios:** montar, reordenar, tom do show
- [x] **Fase 4 — Modo palco:** tela cheia, rolagem automática, navegação, pedal Bluetooth
- [ ] **Fase 5 — Offline e deploy:** PWA, "baixar para offline", deploy no Railway
