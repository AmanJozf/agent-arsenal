---
name: exa-search
description: Neural and semantic search across arXiv papers, GitHub repositories, benchmarks, technical blogs, and real-time web results using Exa AI (MCP server + REST API). Use when researching technical topics, finding primary papers or codebases, or avoiding SEO-spam search results.
---

# Exa AI — Neural & Semantic Search for Papers, Code, and Docs

Connect your agent to **Exa AI** (`exa.ai`) for neural/semantic web search tailored to finding exact research papers (arXiv), GitHub repositories, benchmarks, and high-signal technical writing without SEO noise.

## When to Use

- Searching for specific arXiv preprints, technical benchmarks, or reference implementations by concept rather than exact keywords.
- Finding primary-source engineering blogs, documentation, and open-source repositories for a thesis or engineering project.
- Retrieving clean page contents and highlights directly in an agent workflow.

## Integration Options

### 1. Official Hosted MCP Server (Recommended)
- **Endpoint:** `https://mcp.exa.ai/mcp`
- Works out-of-the-box on a free rate-limited tier; append `?exaApiKey=YOUR_API_KEY` (or pass via headers) to use your own Exa API key.

### 2. Local `npx` MCP Server
```json
{
  "mcpServers": {
    "exa": {
      "command": "npx",
      "args": ["-y", "exa-mcp-server"],
      "env": {
        "EXA_API_KEY": "YOUR_EXA_API_KEY"
      }
    }
  }
}
```

### 3. REST API
- Set `EXA_API_KEY` from `dashboard.exa.ai`.
- Query `POST https://api.exa.ai/search` (with `useAutoprompt: true` and `contents: { text: true }` or `highlights: true`) to get semantic matches + extracted text.

## Core Thesis & Research Tips

- **Filter by domain** when you want primary sources only (e.g., `includeDomains: ["arxiv.org", "github.com", "openreview.net", "aclanthology.org"]`).
- **Use neural mode** for conceptual queries (*"papers comparing KV-cache quantization methods on long-context LLMs"*) and keyword mode for exact library/symbol names.
