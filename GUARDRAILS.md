# GUARDRAILS.md — Protected Actions

> **Rule**: The AI agent MUST **never** perform any of the actions listed below without receiving **explicit, unambiguous confirmation** from the user first.

## 🚫 Prohibited Without Confirmation

### 1. Turso Database Mutations
- `DROP TABLE`, `DROP INDEX`, `DROP VIEW`, or `DROP TRIGGER` statements.
- `ALTER TABLE` that renames, drops, or changes the type of an existing column.
- `DELETE FROM` without a well-scoped `WHERE` clause (bulk deletes).
- `TRUNCATE` or any operation that irreversibly removes rows.
- Any migration script that modifies the production schema.

### 2. Redis Session Key Deletion
- `DEL`, `UNLINK`, or `FLUSHDB`/`FLUSHALL` commands targeting **active** session keys (e.g., `session:active:*`, `queue:*`, `match:*`).
- Bulk key expiration changes (`EXPIRE`, `PEXPIRE`) on live session data.
- Any script or pipeline that could orphan an in-progress anonymous chat.

### 3. Git Remote Operations
- `git push` to **any** remote branch (`origin`, `upstream`, or otherwise).
- `git push --force` / `git push --force-with-lease` under any circumstance.
- Creating or deleting remote branches (`git push origin --delete <branch>`).
- Creating or pushing Git tags to a remote.

### 4. Environment File Modifications
- Editing, overwriting, or deleting `.env`, `.env.local`, `.env.production`, or any dotenv variant.
- Adding, removing, or changing any key-value pair inside an `.env` file.
- Renaming `.env.example` or using it to overwrite a live `.env`.

---

## ✅ How to Request Confirmation

Before performing any guarded action, the agent must:

1. **State the exact action** it intends to perform (e.g., the full SQL statement, the Redis command, the git command, or the `.env` diff).
2. **Explain why** the action is necessary.
3. **Wait** for the user to reply with explicit approval (e.g., "yes", "approved", "go ahead").

If the user does not confirm, the agent must **skip the action** and suggest a safe alternative or stop.
