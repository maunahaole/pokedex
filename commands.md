# Pokedex commands — the second stop

[README.md](README.md) is where you start: the A/B/C startup scenarios, shutting down, the `dpm` alias, the doors into Django and psql. This file is the layer underneath — exact flags, what each subcommand does, backup and restore, and the symptom → fix table for when something breaks. Sections here follow the README's order.

Every command runs **on your Mac, from `pokedex/`** unless a prompt says otherwise. Verified 2026-08-18 against the live stack: Django 6.1, postgres:16, Compose v2, macOS.

**Mental model:** edit code on your Mac; run commands inside the container — that's where Django's packages and the `db` hostname live.

Short forms below assume the aliases from the README's [`dpm` section](README.md#the-dpm-alias--run-managepy-in-the-container):

```bash
alias dpm='docker compose exec web python manage.py'
alias dpmt='docker compose exec -T web python manage.py'                # -T = no TTY, for file redirects
alias dsh='docker compose exec web bash'                                # container shell — leave: exit / Ctrl-D
alias dpsql='docker compose exec db psql -U cp_user -d pokedex_db'      # psql — leave: \q / Ctrl-D
```

Inside container bash, `dpm` also works — a Dockerfile-baked twin that expands to just `python manage.py` (README, [alias section](README.md#dpm-works-inside-the-container-too)).

## Containers

*Which one to run and when is the README's job ([Which startup am I?](README.md#which-startup-am-i), [Shutting down](README.md#shutting-down)). This is the flag reference.*

| Command | What it does |
| --- | --- |
| `docker compose up -d` | Start the stack, terminal stays free |
| `docker compose up -d --build` | Same, but rebuild the image first (after Dockerfile/requirements.txt changes) |
| `docker compose stop` | Pause containers — everything kept |
| `docker compose down` | Remove containers + network — **data survives** in the `pgdata` volume |
| `docker compose down -v` | Also delete volumes — **wipes the database** |
| `docker compose ps` | What's running, ports, health (`-a` includes stopped) |
| `docker compose logs --tail 20 web` | Last 20 lines of Django's output — first stop when the site is down |
| `docker compose logs -f web` | Follow live (`Ctrl+C` = stop reading, containers keep running) |
| `docker compose restart web` | Bounce just Django (after fixing `.env`, for example) |

> [!WARNING]
> `Ctrl+C` after a foreground `docker compose up` (no `-d`) stops the whole stack. The same keystroke while watching `logs -f` only detaches you.

## manage.py subcommands

*The prefix story — `dpm` on your Mac, bare `python manage.py` inside container bash, which prompt accepts what — is README's [Three doors into Django](README.md#three-doors-into-django). This is what the subcommands do.*

| Command | What it does |
| --- | --- |
| `dpm check` | Validate project config without touching the DB |
| `dpm makemigrations` | Write migration files from `models.py` changes (may ask y/N — `y` on a rename preserves the column's data) |
| `dpm migrate` | Apply pending migrations to Postgres — safe to re-run, applied ones are skipped |
| `dpm showmigrations` | Checklist: `[X]` applied, `[ ]` pending |
| `dpm sqlmigrate pokemon_app 0003` | Print a migration's SQL without running it (space between app and number, not a dot) |
| `dpm shell` | Python REPL with models pre-imported — the ORM sandbox (exit: `exit()` or `Ctrl-D`) |
| `dpm createsuperuser` | Admin login for a fresh database — prompts you; password is invisible as you type |
| `dpm test` | Run `pokemon_app/tests.py` against a throwaway `test_pokedex_db` — your rows are never touched |
| `dpm flush` | Delete ALL rows, keep schema — see [Clear the DB](#clear-the-db-and-reload-from-fixture) |
| `dpm loaddata pokemon_data` | Fixture JSON → DB rows (name only — no path, no `.json`) |
| `dpm dumpdata ...` | DB rows → JSON — needs `-T`, see [Data backup](#data-backup-fixtures--pg_dump) |

Creating an object in the shell — `save()` is where the `INSERT` happens, and `full_clean()` is what runs your validators (a bare `save()` skips them — README, Door 1):

```python
pikachu = Pokemon(pokemon_type="Electric", name="Pikachu", level=5)  # in memory
pikachu.full_clean()                                                 # validators run here
pikachu.save()                                                       # INSERT happens here
```

## psql extras

*Both doors, the password difference, and the in-session commands (`\dt`, `\d`, `\q`) are README's [Two doors into psql](README.md#two-doors-into-psql). One trick lives here:*

**One-liner queries without entering psql** — `-c` runs a single statement and returns to your prompt. The alias takes appended flags like any command, so this is just:

```bash
dpsql -c "SELECT id, name FROM pokemon_app_pokemon;"
```

## Data backup (fixtures + pg_dump)

| Command | What it does |
| --- | --- |
| `dpmt dumpdata pokemon_app.Pokemon --indent 2 > pokemon_app/fixtures/pokemon_data.json` | DB rows → JSON file in your repo |
| `dpm loaddata pokemon_data` | JSON file → DB rows |
| `docker compose exec -T db pg_dump -U cp_user pokedex_db > backup.sql` | Whole database → SQL text file **on your Mac, in your cwd** — schema + every table, Django's included |
| `docker compose exec -T db psql -U cp_user -d <empty_db> < backup.sql` | Replay a backup into a fresh database (errors if the tables already exist) |

Two backup tools, two altitudes: `dumpdata` is **Django-level** — chosen models as JSON, portable, reloadable anytime. `pg_dump` is **Postgres-level** — the entire database as replayable SQL (`CREATE TABLE` + `COPY` rows), users/sessions/migration ledger and all. Note the underscore: `pg_dump`, not `pgdump`.

Every redirect here uses the no-TTY form (`dpmt` / `exec -T`) — that's the **`-T` rule**: `-T` whenever a file is on either end, no `-T` when your keyboard is. Full table: README, [When `dpm` won't work](README.md#when-dpm-wont-work-file-redirects).

Run a saved ORM script through the shell:

```bash
dpmt shell < ./pokemon_app/ex_serializers/serialize_func.py
```

## Clear the DB and reload from fixture

```bash
cat pokemon_app/fixtures/pokemon_data.json   # 0. confirm what the reload will restore
dpm flush                                    # 1. delete ALL rows, keep schema — type the full word: yes
dpm loaddata pokemon_data                    # 2. fixture → rows ("Installed N object(s)")
dpsql -c "SELECT id, name FROM pokemon_app_pokemon;"   # 3. verify
```

`flush` empties every table — sessions and admin users too, not just pokémon (you'll need `dpm createsuperuser` again). To clear only pokémon: `Pokemon.objects.all().delete()` in the shell. Restored rows keep their original `id` — the fixture stores the `pk`.

## When it breaks — symptom → fix

| You see | Cause → fix |
| --- | --- |
| `failed to resolve host 'db': Name or service not known` | Containers on different networks — usually a `docker compose start` after one was recreated → `docker compose down && docker compose up -d`. Full story: README, [scenario C warning](README.md#c-stopped--resume) |
| `FATAL: password authentication failed for user "cp_user"` | The volume was initialized under an older `.env` password — Postgres ignores the env var after first boot → `ALTER USER` in psql, or `down -v` and rebuild. Full story: README, [scenario B warning](README.md#b-containers-gone-data-kept) |
| `KeyError: 'POSTGRES_DB'` or `ModuleNotFoundError: No module named 'django'` | Ran `manage.py` on your Mac → use `dpm` (or the full `docker compose exec web` prefix) |
| `FATAL: role "-d" does not exist` | `$POSTGRES_USER` empty on your Mac → type `cp_user` / `pokedex_db` literally |
| `no configuration file provided` | You're not in `pokedex/` — Compose reads `docker-compose.yml` from the current directory |
| `no such service: web` | `dpm` in a project whose compose file has no `web` service — right alias, wrong folder |
| `IndentationError: unexpected indent` at `>>>` | Pasted line has a leading space → no spaces before code |
| `NameError: name 'makemigrations' is not defined` | You're at `>>>` (Python), not a shell → `exit()`, then run it from a shell prompt |
| `syntax error near unexpected token 'exit'`, or bash hangs at `>` | Typed Python's `exit()` at a bash prompt — parens start a *function definition* → plain `exit`, or `Ctrl-D` (works at every prompt) |
| `bash: makemigrations: command not found` | Inside container bash you still need the program: `python manage.py makemigrations` — only the exec prefix goes away |
| `zsh: command not found: dpm` (on your Mac) | New alias, old shell → `source ~/.zshrc` |
| `bash: dpm: command not found` (inside the container) | Running image predates the Dockerfile's alias line → `docker compose up -d --build` |
| `zsh: parse error near '(.default)...'` | Copied the shell prompt too → copy from the command onward |
| `cannot attach stdin to a TTY-enabled container` | Redirecting a file **in** → use `dpmt` (or add `-T`) |
| `command not found: " docker"` (note the space) | Non-breaking space from a paste → retype the line |
| Your file's *source* prints, then `(END)` | A bare `< file` with no command — zsh's `READNULLCMD` paged it. Press `q`; the command was split across lines |
| A `>` redirect emptied your file | `>` truncates **before** the command runs, even if it fails |
| `That port is already in use` | Server already runs via the container's CMD → don't start `runserver` yourself; visit http://localhost:8000 |
| Database empty after `down`/`up` | Volume missing/wiped → check `volumes: pgdata` in compose; re-run `dpm migrate` + `dpm loaddata pokemon_data` |
| `ERR_CONNECTION_REFUSED` / "site can't be reached" | Django crashed — **not** the browser. See below. |
| `SyntaxError: ... Perhaps you forgot a comma?` | Missing `,` after the argument **above** the one you just added — a comment between them doesn't separate them |

### "The browser crashed" — it didn't

The browser worked fine and correctly reported that nobody answered. What died was Django:

1. You saved a broken `models.py`
2. `runserver`'s file watcher restarted the server
3. Django imports `models.py` → `SyntaxError` → the process exits
4. Nothing listens on port 8000; your request gets refused

> [!IMPORTANT]
> `docker compose ps` will still say `web  Up`. `runserver` is **two** processes — a parent that watches files and a child that serves requests. A `SyntaxError` kills the child; the parent keeps watching. **"Container is Up" and "the app works" are different claims** — only the logs answer the second.

```bash
docker compose logs web --tail 20     # the traceback names the file and line
```

Fix the line, save, and the surviving parent respawns the child automatically — no restart needed. Confirm with `docker compose logs web --tail 5`; you want `Starting development server at http://0.0.0.0:8000/`.

## One-glance version

```bash
# TERMINAL (on your Mac, in pokedex/) — which startup scenario you're in: README
docker compose up -d                  # start
dpm makemigrations                    # models.py → migration files
dpm migrate                           # migration files → Postgres
dpm shell                             # create/query objects (exit: exit() / Ctrl-D)
dsh                                   # bash inside the container (exit: exit / Ctrl-D)
dpsql                                 # inspect tables as SQL (exit: \q / Ctrl-D)
docker compose logs web --tail 20     # why the site is down
docker compose stop                   # done for the day
```

## Not yet covered — future me

- QuerySet filtering: `.get()`, `.exclude()`, field lookups (`level__gte=10`) — README shows one `.filter()`, the rest is untouched
- Views + URLs: `views.py` is empty and only `/admin/` is routed — no API surface yet
- `squashmigrations` (the team-safe way to collapse migration files)
