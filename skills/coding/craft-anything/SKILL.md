---
name: craft-anything
description: >
  Clean-room software inspection and reconstruction engine in pure Rust (320 CLI
  & MCP tools). Use when studying how a website, app, game, or binary works,
  running clean-room or deep-mode analysis, or rebuilding a target in a chosen
  stack with automated parity checks.
license: MIT OR Apache-2.0
---

# Craft Anything

Pure-Rust reverse-engineering and clean-room reconstruction engine (`storytold/craft-anything`) exposing 320 inspection tools across a desktop app, CLI (`craft-anything-cli`), and MCP server (`craft-anything-cli mcp`).

## When to use

- **Study a target with evidence:** Inspect websites (layout, fonts, colors, spacing across 3 screen widths), binaries, .NET, Java, Android, Apple, Electron/JS, firmware, packet captures, databases, or game files.
- **Clean-room rebuilds:** Run the **Study → Build → Check → Ready** loop to recreate a website, app, or game in a requested stack and verify parity against the original.
- **MCP / CLI toolset for agents:** Use `craft-anything-cli mcp` or individual CLI subcommands to give any coding agent structured, paged evidence (`core_evidence_browse`) without needing the GUI.

## Modes

- **Clean room (default, `--clean-room`):** Only observes external, user-visible behavior (screenshots, visible text, measured layout, colors, fonts, spacing, menus). Refuses tools that inspect internal code or source files.
- **Deep (`--deep` or `settings_set deep_mode true`):** Enables all 320 engine tools—built-in decoders, disassembler, decompiler, JS inspection, and Ghidra (when installed)—for private study of software you own or are authorized to examine.

## Core commands

```sh
# Check installation, coding agents, and engines
craft-anything-cli doctor

# List all 320 tools grouped by toolset
craft-anything-cli commands

# Start the MCP server for any MCP-compatible agent
craft-anything-cli mcp

# Connect Craft Anything to local coding-agent apps
craft-anything-cli setup

# Study & rebuild a target
craft-anything-cli rebuild https://example.com "Recreate this website"
craft-anything-cli rebuild - "A snake game in Rust" --rounds 1
craft-anything-cli rebuild https://example.com "Make the header blue" --continue-in "<project folder>"
craft-anything-cli rebuild - "Add a contact form" --project-folder "<your folder>" --existing edit
```

## Installation (if `craft-anything-cli` is missing)

- **Prebuilt binaries (recommended):** Download Windows (`.msi` / portable `.zip`), macOS (`.dmg` / CLI `.zip`), Linux, or FreeBSD builds from `https://github.com/storytold/craft-anything/releases/latest`.
- **From source (requires Rust 1.97+):**
  ```sh
  git clone https://github.com/storytold/craft-anything && cd craft-anything
  cargo install --path apps/craft-anything-cli
  ```

## Guardrails

- **Early alpha:** Claude Code is the primary live-tested builder; other ACP agents (Codex, Gemini CLI, Copilot, Grok, Kimi) and app/game behavioral checks are partially tested.
- **Dependency safety:** Generated projects run package managers (`npm`, `cargo`, `pip`) locally—review command prompts before allowing installs, or use `npm install --ignore-scripts`.
- **Responsible use:** Only examine software you own or have permission to inspect. Never use it to bypass DRM, logins, or anti-cheat, and do not copy proprietary logos, photos, or text without permission.
