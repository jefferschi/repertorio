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
repertorios/   repertórios e a ordem/tom de cada música no show
templates/     HTML (Django templates + HTMX)
assets/css/    entrada do Tailwind
static/        CSS gerado e bibliotecas JS (htmx, Alpine)
tests/         testes (pytest)
```

## Comandos úteis

```bash
uv run pytest              # testes
uv run ruff check .        # lint
uv run ruff format .       # formatação
scripts/css.sh             # gera o CSS do Tailwind (baixa o binário na 1ª vez)
scripts/css.sh --watch     # regera o CSS enquanto você edita templates
```

O CSS gerado (`static/css/app.css`) fica no Git, então o deploy não precisa de Node nem do Tailwind.

## Plano

- [x] **Fase 1 — Base:** projeto, PostgreSQL, login, modelos, admin, grupos, testes, CI
- [ ] **Fase 2 — Músicas:** lista com busca, edição com importação de cifra, transposição
- [ ] **Fase 3 — Repertórios:** montar, reordenar, tom do show
- [ ] **Fase 4 — Modo palco:** tela cheia, rolagem automática, navegação, pedal Bluetooth
- [ ] **Fase 5 — Offline e deploy:** PWA, "baixar para offline", deploy no Railway
