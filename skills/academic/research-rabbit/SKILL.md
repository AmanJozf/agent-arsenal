---
name: research-rabbit
description: Literature discovery and citation-network mapping workflow using ResearchRabbit (researchrabbit.ai) with Zotero two-way sync, plus open-source Semantic Scholar / OpenAlex MCP alternatives for agent-driven citation graph traversal. Use when starting a thesis literature review or expanding from seed papers.
---

# ResearchRabbit — Citation-Network Discovery & Literature Mapping

Use **ResearchRabbit** (`researchrabbit.ai`) to visually map citation networks (*Earlier Work*, *Later Work*, *Similar Work*) from 1–3 seed papers and sync collections to **Zotero**, or pair it with open-source citation-graph MCP servers when you want an agent to traverse references programmatically.

## When to Use

- Starting a thesis or paper literature review when you only have 1–3 known seed papers and need to discover foundational predecessors and recent follow-ups.
- Auditing whether your bibliography missed a major cluster of related work or key authors in the subfield.
- Syncing curated paper collections two-way with Zotero for BibTeX export.

## Note on API / MCP Support

ResearchRabbit **does not offer an official public REST API or MCP server**—its native workflow is its web app plus **two-way Zotero synchronization**.

### Recommended Hybrid Thesis Workflow
1. **Seed & Map (Browser — ResearchRabbit):**
   - Create a collection in `researchrabbit.ai` and add 1–3 core seed papers (by DOI, title, or arXiv ID).
   - Inspect **Earlier Work** (foundational citations), **Later Work** (recent papers citing your seeds), and **Similar Work** (co-citation clusters).
   - Sync the resulting collection directly to **Zotero** and export `.bib` into your thesis repo.
2. **Automate Citation Traversal (Agent — Open-Source MCPs):**
   - When you want your AI agent to traverse citation graphs directly from the terminal/IDE, pair this workflow with open-source Semantic Scholar / OpenAlex MCP servers (e.g., `research-intelligence-mcp` or `@gonzih/research-rabbit`) or combine with `consensus` and `exa-search`.
3. **Screen & Draft:**
   - Feed the exported paper list into `academic-research-skills` (`sr-screener`, `deep-research`, `academic-paper`) for PRISMA screening and thesis drafting.
