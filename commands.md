# Pokedex Commands — Docker + psql + Django ORM quick reference

Every command runs **on your Mac, from `pokedex/`** (where `docker-compose.yml` lives).
Verified 2026-08-16 against the live stack: Django 6.1, postgres:16, Compose v2, macOS.
Concepts: `3_back_end/1_fundamentals/2_b_django_orm_curriculum.md` §6–8.

**Mental model:** edit code on your Mac; run commands inside the container (`docker compose exec ...`) — that's where Django's packages and the `db` hostname live.

## Containers

| Command | What it does |
| --- | --- |
| `docker compose up -d` | Start the stack, terminal stays free |
| `docker compose up -d --build` | Same, but rebuild the image first (after Dockerfile/requirements.txt changes) |
| `docker compose stop` | Pause containers — everything kept |
| `docker compose down` | Remove containers + network — **data survives** in the `pgdata` volume |
| `docker compose down -v` | Also delete volumes — **wipes the database** |
| `docker compose ps` | What's running, ports, health |
| `docker compose logs -f web` | Follow Django's output (`Ctrl+C` = stop reading, containers keep running) |

> [!WARNING]
> `Ctrl+C` after a foreground `docker compose up` (no `-d`) stops the whole stack. The same keystroke while watching `logs -f` only detaches you.

## psql (the database directly)

| Command | What it does |
| --- | --- |
| `docker compose exec db psql -U cp_user -d pokedex_db` | Open psql — type values literally; `$POSTGRES_USER` is empty in your Mac shell |
| `\dt` | List tables (inside psql) |
| `\d pokemon_app_pokemon` | Describe table: columns, types, constraints |
| `SELECT * FROM django_migrations;` | Django's ledger of applied migrations |
| `\q` | Quit psql |

## Django (manage.py — always through the container)

**Shortcut:** `docker compose exec web bash` drops you into a bash shell inside the container at `/app`. From there drop the `docker compose exec web` prefix and type commands exactly as class does — `python manage.py makemigrations`. Exit with `exit` or `Ctrl-D`.

Every command is three parts, and **only the first one goes away** inside the container:

| Piece | Answers | Inside container bash |
| --- | --- | --- |
| `docker compose exec web` | which machine | **dropped** — you're already there |
| `python manage.py` | which program | still required |
| `makemigrations` | which subcommand | still required |

`makemigrations` is not a program on `PATH` — it only exists as a subcommand of `manage.py`. Same for `migrate`, `shell`, `createsuperuser`.

Know which prompt you're at before typing:

| Prompt | Where | Run there |
| --- | --- | --- |
| `... pokedex %` | Your Mac | Full `docker compose exec web python manage.py ...` |
| `root@abc123:/app#` | Container bash | `python manage.py ...` (class style) |
| `>>>` | Django/Python shell | Python only — no shell commands |

| Command | What it does |
| --- | --- |
| `docker compose exec web bash` | Bash shell inside the container — prompt becomes `root@abc123:/app#` |
| `docker compose exec web python manage.py shell` | Python REPL with models pre-imported — the ORM sandbox (exit: `exit()` or `Ctrl-D`) |
| `docker compose exec web python manage.py makemigrations` | Write migration files from `models.py` changes (may ask y/N — `y` on rename preserves data) |
| `docker compose exec web python manage.py migrate` | Apply pending migrations to Postgres |
| `docker compose exec web python manage.py showmigrations` | Checklist: `[X]` applied, `[ ]` pending |
| `docker compose exec web python manage.py sqlmigrate pokemon_app 0003` | Print a migration's SQL without running it |
| `docker compose exec web python manage.py check` | Validate project config without touching the DB |

In the shell — class convention, no import needed:

```python
pikachu = Pokemon(pokemon_type="electric", name="Pikachu", level=5)  # in memory
pikachu.save()                                                        # INSERT happens here
Pokemon.objects.all()
Pokemon.objects.count()
```

## Data backup (fixtures + pg_dump)

| Command | What it does |
| --- | --- |
| `docker compose exec -T web python manage.py dumpdata pokemon_app.Pokemon --indent 2 > pokemon_app/fixtures/pokemon_data.json` | DB rows → JSON file in your repo |
| `docker compose exec web python manage.py loaddata pokemon_data` | JSON file → DB rows (name only — no path, no `.json`) |
| `docker compose exec -T db pg_dump -U cp_user pokedex_db > backup.sql` | Whole database → SQL text file **on your Mac, in your cwd** — schema + every table, Django's included |
| `docker compose exec -T db psql -U cp_user -d <empty_db> < backup.sql` | Replay a backup into a fresh database (errors if the tables already exist) |

Two backup tools, two altitudes: `dumpdata` is **Django-level** — chosen models as JSON, portable, reloadable anytime. `pg_dump` is **Postgres-level** — the entire database as replayable SQL (`CREATE TABLE` + `COPY` rows), users/sessions/migration ledger and all. Note the underscore: `pg_dump`, not `pgdump`.

**The `-T` rule — `-T` whenever a file is on either end; no `-T` when your keyboard is:**

| Situation | Flag | Why |
| --- | --- | --- |
| Redirect **out**: `dumpdata > file.json` | `-T` | a TTY injects `\r` and corrupts the file |
| Redirect **in**: `shell < script.py` | `-T` | else: `cannot attach stdin to a TTY-enabled container` |
| Command prompts you: `makemigrations`, `createsuperuser` | no `-T` | you need a keyboard to answer |

Run a saved ORM script through the shell:

```bash
docker compose exec -T web python manage.py shell < ./pokemon_app/ex_serializers/serialize_func.py
```

## Clear the DB and reload from fixture

```bash
cat pokemon_app/fixtures/pokemon_data.json                      # 0. confirm what the reload will restore
docker compose exec web python manage.py flush                  # 1. delete ALL rows, keep schema — type the full word: yes
docker compose exec web python manage.py loaddata pokemon_data  # 2. fixture → rows ("Installed N object(s)")
docker compose exec db psql -U cp_user -d pokedex_db -c "SELECT id, name FROM pokemon_app_pokemon;"   # 3. verify
```

`flush` empties every table — sessions and admin users too, not just pokémon. To clear only pokémon: `Pokemon.objects.all().delete()` in the shell. Restored rows keep their original `id` — the fixture stores the `pk`.

## When it breaks — symptom → fix

| You see | Cause → fix |
| --- | --- |
| `FATAL: role "-d" does not exist` | `$POSTGRES_USER` empty on your Mac → type `cp_user` / `pokedex_db` literally |
| `ModuleNotFoundError: No module named 'django'` or `KeyError: 'POSTGRES_DB'` | Ran `manage.py` on your Mac → prefix with `docker compose exec web` |
| `IndentationError: unexpected indent` at `>>>` | Pasted line has a leading space → no spaces before code |
| `NameError: name 'makemigrations' is not defined` | You're at `>>>` (Python), not a shell → exit, then use `exec web bash` or the full command |
| `bash: makemigrations: command not found` | Inside container bash you still need the program: `python manage.py makemigrations` — only the `docker compose exec web` prefix goes away |
| `zsh: parse error near '(.default)...'` | Copied the shell prompt too → copy from the command onward |
| `cannot attach stdin to a TTY-enabled container` | Redirecting a file **in** → add `-T`: `exec -T web ... < script.py` |
| `command not found: " docker"` (note the space) | Non-breaking space from a paste → retype the line |
| Your file's *source* prints, then `(END)` | A bare `< file` with no command — zsh's `READNULLCMD` paged it. Press `q`; the command was split across lines |
| A `>` redirect emptied your file | `>` truncates **before** the command runs, even if it fails |
| `That port is already in use` | Server already runs via the container's CMD → don't start `runserver` yourself; visit http://localhost:8000 |
| Database empty after `down`/`up` | Volume missing/wiped → check `volumes: pgdata` in compose; re-run `migrate` + `loaddata` |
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
# TERMINAL (on your Mac, in pokedex/)
docker compose up -d                                    # start
docker compose exec web python manage.py makemigrations # models.py → migration files
docker compose exec web python manage.py migrate        # migration files → Postgres
docker compose exec web python manage.py shell          # create/query objects
docker compose exec db psql -U cp_user -d pokedex_db    # inspect tables as SQL
docker compose logs web --tail 20                       # why the site is down
docker compose stop                                     # done for the day
```

## Not yet covered — future me

- QuerySet filtering: `.filter()`, `.get()`, `.exclude()`, field lookups
- `squashmigrations` (the team-safe way to collapse migration files)
- `createsuperuser` + the admin site
- Fixture currently at 0 bytes after the failed redirect — re-run the `dumpdata` line above before trusting `loaddata`
