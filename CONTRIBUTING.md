# Contributing

Keep additions small, practical, and easy for an agent (or human) to use in one line.

## Folder Layout

Skills live under `skills/<category>/<skill-name>/`:

```text
skills/
  <category>/
    <skill-name>/
      WHAT_THIS_DOES.txt   # required: plain-English summary + example prompt
      SKILL.md             # skill instructions (or upstream suite layout)
```

- Reuse an existing category when possible.
- Preserve upstream directory structure for vendored suites — don't add wrapper `SKILL.md` files that could cause duplicate discovery.

## `WHAT_THIS_DOES.txt` Convention

Every suite folder must include a `WHAT_THIS_DOES.txt` with:
1. A short plain-English description of what the skill does.
2. At least one realistic example prompt showing how to trigger it.

## Before Opening a PR

1. Add the suite row to its category section in `README.md` (and update badge counts if totals changed).
2. Run the validator from the repo root:

   ```bash
   python scripts/validate_skills.py
   ```
