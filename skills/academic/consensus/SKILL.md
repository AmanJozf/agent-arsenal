---
name: consensus
description: Search 400M+ peer-reviewed research papers, filter by study quality, run citation snowballing, and verify thesis claims with Consensus (MCP server + REST API). Use when validating academic claims, finding empirical consensus, or auditing citations in literature reviews.
---

# Consensus — Peer-Reviewed Academic Search & Claim Verification

Connect your agent to **Consensus** (`consensus.app`) to search over 400M+ peer-reviewed papers (including PubMed) with evidence-quality filtering, citation snowballing, and cited synthesis.

## When to Use

- Validating whether empirical literature supports or contradicts a specific claim in a thesis or paper.
- Filtering academic search results by study design (RCTs, meta-analyses, systematic reviews), sample size, or journal quartile (SJR).
- Running citation snowballing or auditing draft paragraphs to verify that citations accurately reflect source findings.

## Integration Options

### 1. Official Hosted MCP Server (Recommended)
- **Endpoint:** `https://mcp.consensus.app/mcp`
- **Auth:** OAuth sign-in via Consensus account or Bearer token/API key in your MCP client.
- **Supported Clients:** Claude Desktop / Claude Code, Cursor, VS Code, Windsurf, Codex, ChatGPT, and Antigravity.

Example MCP client config:
```json
{
  "mcpServers": {
    "consensus": {
      "url": "https://mcp.consensus.app/mcp"
    }
  }
}
```

### 2. REST API (`x-api-key`)
Generate an API key from your Consensus profile under **API & MCP Dashboard**, set `CONSENSUS_API_KEY`, and pass it via header `x-api-key: $CONSENSUS_API_KEY`.

- `GET /v1/search` — Synchronous semantic literature search returning ranked papers, metadata, and open-access full-text chunks.
- `POST /v1/threads` — Asynchronous research agent task for multi-step citation crawls, full-paper reading, and cited narrative reports.

## Core Thesis Workflows

1. **Claim Verification:** Ask a targeted yes/no or causal question (e.g., *"Does speculative decoding reduce LLM inference latency without degrading output quality?"*) and inspect the consensus distribution and study-level evidence.
2. **Citation Snowballing:** Start from seed papers returned by `/v1/search` and trace forward/backward citations.
3. **Draft Audit:** Cross-check claims in your *Background* or *Related Work* section against peer-reviewed full-text snippets before finalizing citations.
