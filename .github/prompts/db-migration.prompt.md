---
mode: agent
description: Create and validate an Alembic migration under this project's SQLite constraints
---

Create a database migration for the model change I describe.

This is the riskiest recurring task in the repo, for three reasons:

1. **The database is SQLite.** There is no `ALTER COLUMN` and no `DROP COLUMN`.
   Alembic emulates them by rebuilding the table, but only inside
   `with op.batch_alter_table(...)`. Autogenerate does not know this.
2. **`entrypoint.sh` rewrites `alembic_version` on container start**, forcing
   known-bad revision ids to `5a8b8bcdeeb1` before running `flask db upgrade`.
   Deleting or renumbering that revision breaks every deployed instance at boot.
3. **The history must stay linear and single-headed.** It has been repaired by
   hand before — see the `.bak` file and the `consolidate_android_device_fields`
   revision.

Current chain: `8843e2c97c02 → 40d3f921e7c6 → 5a8b8bcdeeb1 → a9c8b7d6e5f4`

## Steps

1. Make the model change in `app/models.py` first, and check whether
   `app/services/user_data_service.py` needs a matching change — it is the only
   layer that should touch persistence.

2. Autogenerate:
   ```bash
   FLASK_APP=run.py python -m flask db migrate -m "short description"
   ```

3. **Read the generated file and fix it.** Wrap every `alter_column`,
   `drop_column`, `drop_constraint` and `create_foreign_key` in a batch block:

   ```python
   with op.batch_alter_table("device", schema=None) as batch_op:
       batch_op.add_column(sa.Column("android_battery_level", sa.Integer(), nullable=True))
   ```

   Confirm `down_revision` points at the current head, and write a real
   `downgrade()` — do not leave `pass`.

4. Validate:
   ```bash
   python .claude/skills/db-migration/scripts/check_migration.py
   ```

5. Apply:
   ```bash
   FLASK_APP=run.py python -m flask db upgrade
   ```

   Never run a migration against `data/app.db` — it holds live user data and key
   material. If it needs testing against real data, ask me to copy the database
   out first.
