---
name: graphify
description: >
  Turn any codebase (plus docs, SQL schemas, configs, and PDFs) into a
  queryable local knowledge graph using deterministic AST parsing (tree-sitter)
  with no vector store. Use when mapping large or unfamiliar codebases, tracing
  callers and data flow, or checking PR blast radius before refactoring.
license: MIT
---

# Graphify

Local, deterministic knowledge-graph engine (`Graphify-Labs/graphify`) for coding agents. Uses AST parsing (`tree-sitter`) instead of vector embeddings so every edge is explicit and explained (extracted vs. inferred).

## When to use

- **Large or unfamiliar codebases:** Build an architectural map across code, docs, SQL schemas, configs, and PDFs before editing.
- **Blast-radius & caller tracing:** Find who calls what, module dependencies, and cross-file impact before refactoring or reviewing PRs.
- **Token-efficient navigation:** Query the graph instead of repeatedly grepping or reading whole files.

*(Skip for tiny single-file scripts where direct `rg` + `read_file` is already instant.)*

## Installation & setup

```sh
# Install CLI via uv (recommended) or pip
uv tool install graphifyy

# Install the /graphify skill into supported coding agents
graphify install
```

## Core workflow

1. **Build / update the graph** in the target repo (run `graphify` / `/graphify` per project setup).
2. **Query architecture & paths:** Trace callers, dependencies, and data flow between modules.
3. **Check PR / refactor blast radius:** Verify every downstream caller and file-line impact before making edits.
