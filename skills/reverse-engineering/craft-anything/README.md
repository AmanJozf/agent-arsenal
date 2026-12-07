# Craft Anything

> Pure-Rust clean-room software inspection and reconstruction engine with 320 CLI & MCP tools.

- **Upstream:** [`storytold/craft-anything`](https://github.com/storytold/craft-anything)
- **License:** MIT OR Apache-2.0
- **Category:** `skills/coding/`

## What It Includes

- **320 Inspection Tools:** Website layout/styles across 3 screen widths, native binaries, .NET, Java, Android, Apple, Electron/JS, firmware, packet captures, databases, and game files.
- **Study → Build → Check → Ready Loop:** Captures structured evidence, builds a clean-room project in your chosen stack, and compares the result against the original.
- **CLI & MCP Native:** Run `craft-anything-cli mcp` to expose all 320 tools to any MCP-compatible coding agent.

## Quick Start

```sh
# Check setup and available coding agents
craft-anything-cli doctor

# Serve all 320 tools over MCP
craft-anything-cli mcp

# Rebuild a website in clean-room mode
craft-anything-cli rebuild https://example.com "Recreate this website"
```

See [SKILL.md](./SKILL.md) for full agent instructions, Deep mode (`--deep`), and installation options.
