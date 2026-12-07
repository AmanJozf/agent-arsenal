---
name: hexstrike-ai
description: >
  MCP server (0x4m4/hexstrike-ai) bridging AI agents with 150+ security
  assessment CLI tools inside Kali Linux / WSL2 / Docker. Use only on
  authorized local, lab, or owned environments.
license: MIT
---

# HexStrike AI

Python MCP server (`0x4m4/hexstrike-ai`, MIT) that connects AI coding agents to standard security CLI tools (`nmap`, `nuclei`, `sqlmap`, `ffuf`, etc.) in a Linux/Kali/WSL2 environment.

## Setup

```sh
git clone https://github.com/0x4m4/hexstrike-ai
```

Requires WSL2 / Kali Linux / Docker with the underlying security CLI tools installed.

## When to use

- Defensive security auditing and lab/staging testing inside an authorized Linux/WSL2 environment.
- **Authorization boundary:** Only run against targets you own or have explicit permission to assess.
