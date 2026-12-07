---
name: shannon
description: >
  AI pentester for web applications and APIs (KeygraphHQ/shannon). Analyzes
  source code, identifies attack vectors, and verifies vulnerabilities against
  authorized local or staging deployments before production.
license: AGPL-3.0
---

# Shannon

Code-aware AI security tester (`KeygraphHQ/shannon`, AGPL-3.0) for web applications and APIs.

## Setup

```sh
git clone https://github.com/KeygraphHQ/shannon
```

Follow the repository's TypeScript/Docker setup instructions to run against your local or staging target.

## When to use

- Pre-production security verification of your own web apps and APIs (auth, injection, IDOR, SSRF, access control).
- **Authorization boundary:** Only run against repositories and local/staging servers you own or have explicit written authorization to test.
