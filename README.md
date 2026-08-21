# Pokedex — Django ORM lecture project

Django 6.1 + DRF, Postgres 16. **Everything runs in Docker** — you never run `manage.py` on the Mac. Full command reference with explanations: [commands.md](commands.md).

Every command below runs on your Mac, from this folder (`pokedex/`, where `docker-compose.yml` lives).

## Contents

**Getting running**
- [Which startup am I?](#which-startup-am-i) — pick your scenario
  - [A. First time / blank slate](#a-first-time--blank-slate) — no database yet
  - [B. Containers gone, data kept](#b-containers-gone-data-kept) — after `down`
  - [C. Stopped — resume](#c-stopped--resume) — after `stop`
- [Shutting down](#shutting-down) — `stop` vs `down` vs `down -v`

**Working**
- [VS Code: select this project's interpreter](#vs-code-select-this-projects-interpreter) — do this once per machine
- [The `dpm` alias](#the-dpm-alias--run-managepy-in-the-container) — stop typing the long prefix
- [Three doors into Django](#three-doors-into-django) — admin site, your Mac, the container
- [Two doors into psql](#two-doors-into-psql) — from the container, from your Mac
- [Run the tests](#run-the-tests)
- [When it breaks](#when-it-breaks)

Deeper reference with the full symptom → fix table: [commands.md](commands.md).

---

## Which startup am I?

How you left it last time decides what you run now:

| How you left it | Go to |
| --- | --- |
| Never run here before, or `docker compose down -v` (volume deleted) | [A. First time](#a-first-time--blank-slate) |
| `docker compose down` or pruned images (volume kept) | [B. Containers gone, data kept](#b-containers-gone-data-kept) |
| `docker compose stop` (containers just paused) | [C. Stopped — resume](#c-stopped--resume) |

Not sure? Ask the machine:

```bash
docker compose ps -a      # containers exist? "Exited" = scenario C, nothing listed = A or B
docker volume ls          # pokedex_pgdata listed = your data survived → B, not A
```

---

## A. First time / blank slate

No database exists yet. This is also the path after `docker compose down -v`.

**1. Create `.env`**

```bash
cp .env.example .env       # then edit: real password, real secret key
```

`settings.py` reads `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` with `os.environ[...]` — no fallback. Missing `.env` = instant `KeyError` on boot.

**2. Build and start**

```bash
docker compose up -d --build
```

Builds the `web` image, pulls `postgres:16`, creates the network, starts both. `web` waits for the db healthcheck (`depends_on: service_healthy`) before Django boots. First run is slow — it's downloading base images.

**3. Verify**

```bash
docker compose ps                    # want: web + db both "Up", db "(healthy)"
docker compose logs --tail 20 web    # want: "Starting development server at http://0.0.0.0:8000/"
```

"Container is Up" and "the app works" are different claims — only the logs answer the second.

**4. Build the schema**

```bash
docker compose exec web python manage.py migrate
```

Empty database, so every migration in `pokemon_app/migrations/` applies for real — plus Django's own auth/admin/session tables. Expect a wall of `Applying ... OK`.

**5. Admin user + seed data**

```bash
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py loaddata pokemon_data
```

`createsuperuser` prompts you — no `-T` flag, and the password is invisible as you type. `loaddata` restores `pokemon_app/fixtures/pokemon_data.json` (name only — no path, no `.json`) and prints `Installed N object(s)`.

**6. Open it** → <http://localhost:8000/admin>

---

## B. Containers gone, data kept

You ran `docker compose down`, or pruned images, but `pokedex_pgdata` still exists. Your rows and your admin user are still in there.

**1. Rebuild and start**

```bash
docker compose up -d --build
```

New containers, new network, existing volume reattached. Keep `--build` if you pruned images or touched `Dockerfile` / `requirements.txt`; drop it otherwise and it starts faster.

**2. Verify**

```bash
docker compose ps
docker compose logs --tail 20 web
```

**3. Catch up the schema**

```bash
docker compose exec web python manage.py migrate
```

Usually prints `No migrations to apply` — the volume kept the schema. Run it anyway; it's free, and it's the one thing that bites you after pulling a teammate's new migration.

**Skip `createsuperuser` and `loaddata`.** Your user and pokémon survived — running `loaddata` again would just overwrite them with the fixture's older values.

> [!WARNING]
> **Keep the volume, keep its password.** Postgres reads `POSTGRES_PASSWORD` exactly once — the first time it initializes an empty data directory. After that the password lives *inside the volume* and the env var is ignored forever. Edit the password in `.env` while keeping the volume and Django dies with:
>
> ```
> FATAL: password authentication failed for user "cp_user"
> ```
>
> Fix it in place (the container's Unix socket trusts you without a password, which is why this works):
>
> ```bash
> docker compose exec db psql -U cp_user -d pokedex_db -c "ALTER USER cp_user WITH PASSWORD 'value-from-.env';"
> docker compose restart web
> ```
>
> Don't know the old password and don't need the data? `docker compose down -v`, then follow [scenario A](#a-first-time--blank-slate) — the fixture brings the pokémon back.

---

## C. Stopped — resume

Containers exist and are merely paused. Fastest path back to work.

```bash
docker compose up -d
docker compose logs --tail 20 web
```

No `--build` (the image is fine), no `migrate` (nothing changed while you were away). You're working in about two seconds.

> [!WARNING]
> **Use `up -d`, not `docker compose start`.** `start` restarts *old* containers with *old* network wiring. If either container was ever recreated on its own, the two land on different networks and Django dies with `failed to resolve host 'db'` — a confusing error that looks like a database problem but is really DNS. `up -d` reuses what's current and recreates what isn't, so it's correct in every scenario on this page.

---

## Shutting down

Pick the one that matches how soon you're coming back:

```bash
docker compose stop        # pause containers — resume with scenario C
docker compose down        # remove containers + network, keep data — resume with scenario B
docker compose down -v     # also delete the volume, wiping the database — resume with scenario A
```

Add `--remove-orphans` to `down` if the stack is in a weird state and containers linger.

---

## VS Code: select this project's interpreter

**Do this once per machine.** Your editor and your code use two different Pythons, and only one of them is your business here:

| | Runs your code | Powers autocomplete |
| --- | --- | --- |
| Which Python | 3.13 **inside the container** | `pokedex/.venv` **on your Mac** |
| Set by | `Dockerfile` (`FROM python:3.13`) | VS Code's interpreter picker |
| Affects | everything that actually executes | red squiggles, go-to-definition, IntelliSense |

The venv never runs anything. It exists so VS Code can resolve `from django.db import models` instead of underlining it. Pick the wrong one and the editor lies to you about a project that runs fine.

**Select it:**

1. `Cmd+Shift+P` → **Python: Select Interpreter**
2. If `pokedex/.venv` isn't in the list, choose **Enter interpreter path…** and paste:

```text
/Users/<you>/code/code_platoon/3_back_end/4_28JUL_Django_ORM/pokedex/.venv/bin/python
```

**Confirm it:** open any `.py` file — the status bar (bottom right) should read `3.14.5 ('.venv': venv)`. Or reopen the picker; the greyed line at the top now names the selected path.

**Then fill it.** Selecting the venv isn't enough — it has to *contain* the packages, and a venv created before a package was added won't have it. Sync it with the same file the image builds from:

```bash
# TERMINAL (on your Mac, in pokedex/)
.venv/bin/python -m pip install -r requirements.txt
```

Using `.venv/bin/python -m pip` targets this venv explicitly, activated or not — no chance of installing into system Python by accident. Then `Cmd+Shift+P` → **Developer: Reload Window** so the language server re-scans.

No venv yet? `python3 -m venv .venv` first, then the line above.

> [!IMPORTANT]
> **This is the maintenance cost of two Pythons.** Add a package and you update `requirements.txt`, rebuild the image (`docker compose up -d --build`), *and* re-run the pip line above — or the editor drifts out of sync with the container. Skipping the rebuild breaks your code; skipping the pip line only breaks autocomplete, which is why the symptom is a squiggle on a line that runs perfectly:
>
> ```text
> Import "rest_framework.views" could not be resolved
> ```

> [!WARNING]
> Do **not** accept `Use Python from python.defaultInterpreterPath` → `/usr/bin/python3`. That's macOS system Python 3.9.6 with no Django installed, so every Django import in the editor turns red while your containerized code keeps working perfectly — the most confusing possible combination.

> [!NOTE]
> Because `code_platoon` is the open folder, VS Code keeps **one** interpreter for the whole tree — selecting another project's venv (say `relationships/`) silently applies here too. If Django imports start showing as unresolved, this is the first thing to check. Borrowing a sibling project's venv does silence squiggles, but it makes this project's editor depend on a folder outside it: uninstall something over there and autocomplete breaks here, with nothing in this repo having changed. Fill this venv instead.

### Turn off automatic venv activation

By default the Python extension injects a `source .../activate` line into every new terminal. In a Docker-only project that's noise at best and misleading at worst — the `(.venv)` prefix implies your commands run in that environment, when every one of them runs in the container.

`Cmd+Shift+P` → **Preferences: Open User Settings (JSON)**, then add:

```json
"python.terminal.activateEnvironment": false
```

Applies to **newly opened** terminals only — close existing ones to clear the `(.venv)` prefix. This setting is independent of the interpreter choice above: autocomplete keeps working, the prompt just stops pretending.

---

## The `dpm` alias — run `manage.py` in the container

Same alias as the relationships project, translated to Compose:

```bash
alias dpm='docker compose exec web python manage.py'
```

| Relationships (raw `docker`) | Pokedex (Compose) |
| --- | --- |
| `docker exec -it relationship_web ...` | `docker compose exec web ...` |
| targets a **container name** | targets a **service name** |
| `-it` required by hand | TTY is on by default |

Two things changed and both are improvements:

- **`web`, not `pokedex-web-1`.** Compose looks up the service in `docker-compose.yml` and finds whichever container is currently playing that role. Rebuild, recreate, rename — the alias keeps working.
- **No `-it`.** In relationships you needed it or `createsuperuser` hung with no prompt. `docker compose exec` allocates a TTY by default, so interactive commands just work. The flag you'll actually reach for here is the *opposite* one, `-T`, to turn the TTY **off**.

The startup scenarios above spell every command out in full — they have to work on a machine that doesn't have the alias yet. Day to day, you type the short forms.

### Make it permanent — step by step

The relationships version died when you closed the terminal, because an alias typed at the prompt lives only in *that* shell.

**What `~/.zshrc` is:** a plain text file zsh reads top to bottom **every time you open a new terminal tab**. `~` is your home folder, so the full path is `/Users/dominicbarrale/.zshrc`. The leading dot makes it hidden, which is why it never shows up in Finder. Anything written there becomes part of every future shell — that's the entire difference between a temporary alias and a permanent one.

**1. Open it**

```bash
code ~/.zshrc
```

No `code` command? Use `open -a "Visual Studio Code" ~/.zshrc`, or edit in the terminal with `nano ~/.zshrc` (`Ctrl+O` then `Enter` to save, `Ctrl+X` to exit).

**2. Find the Docker block** — it ends at `dcr`:

```bash
# Docker
alias dps='docker ps'
alias dpa='docker ps -a'
alias dcu='docker compose up'
alias dcub='docker compose up --build'
alias dcd='docker compose down'
alias dcl='docker compose logs -f'
alias dcr='docker compose restart'      # ← put your cursor at the end of this line
```

**3. Press Enter and add these lines**, so the block ends like this:

```bash
alias dcr='docker compose restart'
alias dpm='docker compose exec web python manage.py'
alias dpmt='docker compose exec -T web python manage.py'
alias dsh='docker compose exec web bash'
alias dpsql='docker compose exec db psql -U cp_user -d pokedex_db'
```

No spaces around the `=` — `alias dpm = '...'` is a syntax error. Single quotes match the rest of the file and stop the shell from touching anything inside them.

**4. Save** — `Cmd+S`.

**5. Load it into the terminal you already have open**

```bash
source ~/.zshrc
```

`source` re-runs the file in your current shell, so you don't have to close the window. Every new tab picks it up automatically from here on.

**6. Confirm it registered**

```bash
alias dpm
```

Should echo back `dpm='docker compose exec web python manage.py'`. Silence means the file didn't save, or `source` didn't run.

**7. Test it for real** — from `pokedex/`:

```bash
dpm showmigrations
```

Expect `[X]` beside all five `pokemon_app` migrations plus Django's built-ins.

> [!NOTE]
> Now that it's permanent, `dpm` exists in **every** project, including ones with no `web` service — there you'll get `no such service: web`. Harmless, just a message to recognize.

### The whole family — and how to get back out

| Alias | Expands to | Drops you at | Leave with |
| --- | --- | --- | --- |
| `dpm ...` | `docker compose exec web python manage.py ...` | runs and returns to your Mac prompt | — |
| `dpmt ...` | same with `-T` (no TTY, for file redirects) | runs and returns | — |
| `dsh` | `docker compose exec web bash` | `root@abc123:/app#` | `exit` or `Ctrl-D` |
| `dpsql` | `docker compose exec db psql -U cp_user -d pokedex_db` | `pokedex_db=#` | `\q` or `Ctrl-D` |

And one more prompt you reach *through* `dpm shell` or `dsh`, not by alias: the Python REPL at `>>>` — leave with `exit()` or `Ctrl-D`.

**`Ctrl-D` is the universal escape.** It means "end of input," and every REPL — bash, psql, Python — treats that as done. The typed commands are *not* interchangeable: `exit()` at a bash prompt doesn't exit — in bash, `name()` is the syntax for *defining a function*, so bash shows you `>` and waits for a function body. `\q` at bash is `q: command not found`. When in doubt, `Ctrl-D`.

Unlike the others, **`dpsql` hardcodes this project's user and database** (`cp_user` / `pokedex_db`), so it's pokedex-only. `dpm`, `dpmt`, and `dsh` work in any project whose compose file has a `web` service.

### Using it

```bash
dpm makemigrations
dpm migrate
dpm showmigrations
dpm shell
dpm createsuperuser
dpm loaddata pokemon_data
dpm test
dpm sqlmigrate pokemon_app 0003
```

> [!IMPORTANT]
> **Run it from `pokedex/`.** `docker compose` finds its stack by reading `docker-compose.yml` in the current directory, and the alias inherits that. From anywhere else you get `no configuration file provided` — nothing is broken, you're just standing in the wrong folder. This is the tradeoff for service names: the old container-name form worked from any directory but broke whenever the container was recreated.

### When `dpm` won't work: file redirects

`dpm` carries a TTY, which corrupts redirected files. Anytime a file is on either end of the command, use the full form with `-T` — or add a second alias:

```bash
alias dpmt='docker compose exec -T web python manage.py'
```

| Situation | Use |
| --- | --- |
| File **out**: `dpmt dumpdata pokemon_app.Pokemon --indent 2 > pokemon_app/fixtures/pokemon_data.json` | `dpmt` |
| File **in**: `dpmt shell < pokemon_app/ex_serializers/serialize_func.py` | `dpmt` |
| It prompts you: `createsuperuser`, `makemigrations`, `flush` | `dpm` |

**The rule: `-T` whenever a file is on either end, no `-T` when your keyboard is.** The commands that actually redirect files — `dumpdata`, `pg_dump`, running saved scripts — live in [commands.md](commands.md#data-backup-fixtures--pg_dump).

### `dpm` works inside the container too

A zsh alias can't follow you through Door 3 — `~/.zshrc` belongs to your Mac, and the container is bash on another machine. So the container carries its **own** definition, baked into the image by one Dockerfile line (after `pip install`):

```dockerfile
RUN echo "alias dpm='python manage.py'" >> /root/.bashrc
```

Same word at both prompts. Each shell strips exactly the prefix that's redundant where you're standing:

| Prompt | `dpm migrate` expands to | Defined in |
| --- | --- | --- |
| `... pokedex %` | `docker compose exec web python manage.py migrate` | `~/.zshrc` (Mac, zsh) |
| `root@abc123:/app#` | `python manage.py migrate` | `/root/.bashrc`, written by the Dockerfile (bash) |

Because the Dockerfile changes the *image*, this took one `docker compose up -d --build` — unlike `models.py` edits, which are live instantly through the bind mount. If `dpm` ever says `command not found` **inside** the container, the running image predates that line: rebuild.

---

## Three doors into Django

Django is running in a container. There are three ways to reach it, and they differ in *where you are standing*, not in what Django does. Same project, same database, same `Pokemon` rows — three interfaces.

| Door | Where you are | Best for |
| --- | --- | --- |
| 1. Admin site | Browser | Seeing and editing rows without writing code |
| 2. Your Mac | `... pokedex %` | One-off commands — `dpm migrate` and go |
| 3. The container | `root@abc123:/app#` | A long working session, class-style typing |

### Door 1 — The admin site (clicked)

<http://localhost:8000/admin> — log in with your superuser.

`Pokemon` appears there because of one line in `pokemon_app/admin.py`:

```python
admin.site.register(Pokemon)
```

Click **Pokemon → Add Pokemon**, fill the form, **Save**. Django builds that form from your model — `level` renders as a number field because it's an `IntegerField`, `captured` as a checkbox because it's a `BooleanField`.

> [!IMPORTANT]
> **The admin runs your validators. The shell does not.** Saving through the admin builds a ModelForm and calls `full_clean()`, so `title_format_validate` rejects `"pikachu"` and `MinValueValidator(1)` rejects level 0 — you get red error text. In the shell, a bare `.save()` writes straight to the database and skips every validator. That's why `tests.py` calls `pikachu.full_clean()` explicitly before saving. If a row is in your database that "shouldn't be allowed," it came in through Door 2 or 3.

### Door 2 — From your Mac (the prefix carries it in)

```bash
docker compose exec web python manage.py migrate    # full command
dpm migrate                                         # alias
```

Prompt stays `... pokedex %`. Each command opens a connection into the container, runs, and exits. Nothing persists between commands — that's fine for `migrate`, `makemigrations`, `test`.

Files work normally here: you're on your Mac, so `> pokemon_app/fixtures/pokemon_data.json` lands in your repo where git can see it (use `dpmt` for that — see the `-T` rule above).

### Door 3 — Inside the container (the prefix disappears)

```bash
docker compose exec web bash    # full command
dsh                             # alias
```

Prompt becomes `root@abc123:/app#`. You're standing inside the container now, in the project directory, where Django's packages and the `db` hostname live. Drop the prefix and type exactly what class types:

```bash
python manage.py migrate    # full command, class style
dpm migrate                 # alias — the image-baked twin, expands to just python manage.py
```

Leave with `exit` or `Ctrl-D` — **not** `exit()`, which is Python's; at a bash prompt the parens start a function definition and bash sits waiting at `>` for the body.

Only the *first* piece of the command goes away. `python manage.py` is still required — `makemigrations` isn't a program on `PATH`, it's a subcommand of `manage.py`:

| Piece | Answers | Inside the container |
| --- | --- | --- |
| `docker compose exec web` | which machine | **dropped** — you're already there |
| `python manage.py` | which program | still required (or let `dpm` type it for you) |
| `makemigrations` | which subcommand | still required |

The `dpm` that works in here is **not** your Mac's zsh alias — it's the container's own, from the Dockerfile line in the [alias section](#dpm-works-inside-the-container-too).

### The ORM shell sits behind Door 2 or 3

```bash
docker compose exec web python manage.py shell    # from your Mac — full command
dpm shell                                         # from your Mac — alias
python manage.py shell                            # inside the container — full command
dpm shell                                         # inside the container — same word, container twin
```

Either way you land at `>>>` with settings and models loaded. This is the point of the ORM — work the data in Python, not SQL:

```python
Pokemon.objects.all()
Pokemon.objects.count()
Pokemon.objects.filter(captured=True)
```

Know which prompt you're at before typing — and each has its own way out:

| Prompt | Where | What it accepts | Leave with |
| --- | --- | --- | --- |
| `... pokedex %` | Your Mac | Shell commands, `dpm ...` | you're home |
| `root@abc123:/app#` | Container bash | Shell commands, `python manage.py ...`, `dpm ...` | `exit` or `Ctrl-D` |
| `>>>` | Python REPL | Python only — no shell commands | `exit()` or `Ctrl-D` |
| `pokedex_db=#` | psql | SQL + `\` commands | `\q` or `Ctrl-D` |

Nested prompts unwind one layer at a time: `dsh` → `python manage.py shell` puts Python inside bash inside your Mac shell, so `exit()` lands you back at `root@...:/app#`, and `exit` gets you home.

## Two doors into psql

psql bypasses Django entirely and talks to Postgres in its own language. Use it to confirm what the ORM *actually* wrote — the ORM is a translator, and this is how you read the original.

Two ways in, and the difference is which machine your `psql` program is running on:

| Door | Runs psql | Reaches the db via | Password |
| --- | --- | --- | --- |
| 1. From the container | Inside `db` | Unix socket | Not asked |
| 2. From your Mac | Homebrew psql | TCP on port 5433 | Prompts you |

### Door 1 — From the container (recommended)

```bash
docker compose exec db psql -U cp_user -d pokedex_db    # full command
dpsql                                                   # alias
```

You're running the `psql` that ships inside the Postgres container, connecting to a server on the same machine. It uses a Unix socket, which the official image trusts without a password — that's why nothing prompts you. Leave with `\q` or `Ctrl-D`.

**It cannot reach the wrong database.** `db` names this project's service — and unlike `dpm`/`dsh`, the alias bakes in this project's user and database, so `dpsql` is pokedex-only.

### Door 2 — From your Mac (through the published port)

```bash
psql -h localhost -p 5433 -U cp_user -d pokedex_db
```

This is Homebrew's psql (`/opt/homebrew/bin/psql`, currently 14.23) on your Mac, crossing the network into the container through the `5433:5432` mapping in `docker-compose.yml`. It'll prompt: `Password for user cp_user:` — the value from `.env`.

Reading that command left to right: `-h localhost` is your Mac, `-p 5433` is the host-side port the container publishes, `-U cp_user` is the role, `-d pokedex_db` is the database. Drop any of them and psql silently substitutes your macOS username, which is where `FATAL: role "dominicbarrale" does not exist` comes from.

> [!WARNING]
> **Door 2 can connect you to the wrong database.** Port 5433 is a *host* port, and it belongs to whichever container grabbed it first. A different project's Postgres held it earlier in this project's life, so `-p 5433` reached **that** database instead — tables missing, nothing obviously wrong. Door 1 is immune. If Door 2 ever shows you an unfamiliar schema, run `docker ps` and check what actually owns 5433.

> [!NOTE]
> A 14.x client against a 16 server is fine for everything here — `\dt`, `\d`, `SELECT`. Older clients only lag on newer server features you won't touch in this project.

### Once you're in (either door)

| Command | Does |
| --- | --- |
| `\dt` | List tables |
| `\d pokemon_app_pokemon` | Describe the table — columns, types, constraints |
| `SELECT id, name, level, captured FROM pokemon_app_pokemon;` | Read your rows |
| `SELECT * FROM django_migrations;` | Django's ledger of applied migrations |
| `\q` | Quit |

Backslash commands are psql's own; SQL statements need a closing `;` or psql just waits, leaving you at a `pokedex_db-#` continuation prompt.

Note the table name: Django builds it as `<app>_<model>`, lowercased — `pokemon_app` + `Pokemon` = `pokemon_app_pokemon`.

## Run the tests

```bash
dpm test
```

Django creates a throwaway `test_pokedex_db`, runs `pokemon_app/tests.py` against it, and destroys it — your real rows are never touched.

## When it breaks

```bash
docker compose logs --tail 20 web      # the traceback names the file and line
```

Symptom → fix table lives in [commands.md](commands.md#when-it-breaks--symptom--fix).
