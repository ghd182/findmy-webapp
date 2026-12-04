# AI assistant tooling

Setup guide for the AI coding assistants configured in this repository. This is
the human-facing index; the assistants themselves read the instruction files
listed below.

Everything here is committed, so a fresh clone gets the same setup. Personal
overrides (`.claude/settings.local.json`, `.gemini/settings.local.json`) stay
local and are gitignored.

---

## Instruction files

Three assistants, one source of truth, because none of them read each other's
format:

| File | Read by | Role |
|---|---|---|
| [AGENTS.md](AGENTS.md) | Google Antigravity, GitHub Copilot, Gemini CLI, most other agents | **Canonical.** Tool-neutral architecture, commands, constraints. |
| [CLAUDE.md](CLAUDE.md) | Claude Code | Same material, more depth. |
| [GEMINI.md](GEMINI.md) | Gemini CLI, Gemini Code Assist | Thin — safety rules inline, points at AGENTS.md. |
| [.github/copilot-instructions.md](.github/copilot-instructions.md) | Copilot Chat, Copilot coding agent, Copilot code review | Condensed inline (Copilot does not follow pointers reliably). |

The hard safety rules (never touch `.env`, `data/`, `*.keys`, `*.plist`,
`google-services.json`) are repeated **inline in all four** on purpose. Everything
else points at AGENTS.md.

When the architecture changes, update `AGENTS.md` and `CLAUDE.md` first, then
sync the condensed copies if the change touches one of the five headline traps
(centralized auth gate, URL prefixes, the version pair, SQLite batch migrations,
the three API consumers).

---

## Claude Code

### Hooks — `.claude/settings.json`

| Event | Script | Effect |
|---|---|---|
| PreToolUse (`Edit\|Write\|NotebookEdit\|Read\|Bash`) | `.claude/hooks/guard_sensitive_paths.py` | Blocks writes to `.env`, `data/`, `*.keys`, `*.plist`, `*.pem`, `*.db`, `google-services.json`, `local.properties`; blocks *reads* of credential and key material. Also inspects Bash commands for redirects and destructive commands aimed at those paths. |
| PostToolUse (`Edit\|Write`) | `.claude/hooks/post_edit_checks.py` | `py_compile` + `ruff` on edited `.py`, `node --check` on edited `.js`, and a reminder to bump the paired version string when `APP_VERSION` or `CACHE_NAME` is touched. |

Both fail open — a broken hook logs and exits 0 rather than wedging the session —
except when they deliberately block, which is exit 2.

Regression suite (29 cases, run it after changing either hook):

```bash
python .claude/hooks/test_hooks.py
```

The guard is a safety net, not a permission system. `.claude/settings.json` also
carries matching `permissions.deny` rules as a second layer.

### Skills — `.claude/skills/`

User-invoked (`/name`):

| Skill | Does |
|---|---|
| `bump-version` | Bumps `APP_VERSION` and `CACHE_NAME` together. Script: `scripts/bump_version.py [--check\|--patch SLUG\|<version>]` |
| `db-migration` | Alembic workflow under SQLite constraints. Validator: `scripts/check_migration.py` |

Model-invoked background knowledge (`user-invocable: false`) — these are the five
reference docs that used to sit unread in `app/templates/`, now loaded
automatically when the matching subsystem is in play:
`flask-backend`, `database-sqlalchemy`, `frontend-theming`, `pwa-service-worker`,
`web-push-notifications`.

### Subagents — `.claude/agents/`

- **`security-reviewer`** — audits authorization, IDOR, rate limiting, CSRF,
  share links, secret handling. Knows that authorization is centralized in
  `before_request_checks`, so it does not report every undecorated route.
- **`api-contract-checker`** — cross-checks an API change against all three
  consumers, including the Kotlin Retrofit client in the submodule.

### Plugins (optional, install per-user)

```bash
claude plugin install hookify@claude-plugins-official          # authoring more hooks
claude plugin install commit-commands@claude-plugins-official  # structured commits
```

---

## Gemini (CLI, Code Assist, Antigravity)

| File | Purpose |
|---|---|
| `.gemini/settings.json` | Loads `GEMINI.md` + `AGENTS.md` as context; registers the MCP servers |
| `.gemini/config.yaml` | Gemini Code Assist **PR review** config — severity threshold, comment cap, ignore patterns |
| `.gemini/styleguide.md` | What to review for, and explicitly what *not* to comment on |
| `.gemini/commands/*.toml` | Custom `/commands`: `bump-version`, `db-migration`, `security-review`, `api-contract-check` |

`.gemini/config.yaml` needed an explicit `!.gemini/config.yaml` negation in
`.gitignore`, because the repo ignores `*.yaml` wholesale to keep
docker-compose variants out.

**Google Antigravity** reads `AGENTS.md` — no extra configuration. Its agents
inherit the same constraints as every other assistant.

---

## GitHub Copilot

| File | Applies to |
|---|---|
| `.github/copilot-instructions.md` | Everything |
| `.github/instructions/flask-routes.instructions.md` | `app/**/routes.py`, `app/main/api.py`, `app/__init__.py` |
| `.github/instructions/migrations.instructions.md` | `migrations/**`, `app/models.py` |
| `.github/instructions/frontend.instructions.md` | `app/static/js/**`, `app/templates/**`, `sw.js` |
| `.github/instructions/android.instructions.md` | `FindMyforAndroid/**` |
| `.github/prompts/*.prompt.md` | Reusable prompts: `bump-version`, `db-migration`, `security-review`, `api-contract-check` |
| `.vscode/mcp.json` | MCP servers for Copilot in VS Code |

Path-scoped `.instructions.md` files load only when a matching file is in
context, which keeps the always-on instruction budget small.

`.vscode/mcp.json` also needed a `.gitignore` negation, since `.vscode/` was
ignored wholesale.

---

## MCP servers

Declared three times because each tool reads its own file — same two servers:

| Server | Why |
|---|---|
| **context7** | Live docs for `FindMy` 0.7.6, `pywebpush`, `py-vapid`, `bleak`, plus SQLAlchemy 2.0 and Flask 3.1 — versions whose APIs differ from the 1.x era that dominates model training data. |
| **Playwright** | The UI is the product (Leaflet map, geofence editor, share pages, PWA install/offline). There is no frontend test coverage, so this is the only way an assistant can verify a change in the real app. |

| Tool | File |
|---|---|
| Claude Code | `.mcp.json` |
| Gemini CLI | `.gemini/settings.json` |
| Copilot / VS Code | `.vscode/mcp.json` |

Both run via `npx` — no global install, but Node is required (v22 is present).
First use downloads the package.

---

## Development environment

```bash
python -m pip install -r requirements-dev.txt   # pytest, pytest-cov, ruff
python -m pytest tests/                         # test suite
python -m ruff check app/                       # errors only
python .claude/hooks/test_hooks.py              # hook regression suite
```

`pyproject.toml` configures ruff and pytest. It has no `[project]` or
`[build-system]` table on purpose — this is a Flask app, not a package, and pip
must never try to build the directory.

Ruff is configured for **errors only** (`F`, `E9`, minus `F401`/`F403`/`F841`/
`F541`). Style rules are off deliberately: the codebase predates any formatter,
and enforcing them would make the post-edit hook fire on every edit to a file
that merely happens to contain a pre-existing warning. Anything ruff reports now
is worth acting on.
