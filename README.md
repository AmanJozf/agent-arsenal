# Agent Arsenal

Personal catalog of **74 curated skill suites (680+ `SKILL.md` playbooks)**, prompt rules, and MCP workflows for **Antigravity**, **Claude Code**, **Cursor**, **Codex**, and any `AGENTS.md`-compatible coding assistant.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Suites](https://img.shields.io/badge/Suites-74-blue.svg)](skills/)
[![Skills](https://img.shields.io/badge/SKILL.md-680%2B-orange.svg)](skills/)
[![Agents](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Cursor%20%7C%20Codex-black)](README.md)

Every skill folder includes a `WHAT_THIS_DOES.txt` summary with a real prompt example.

---

## Quick Start

Drop any standalone rule file straight into a project:

```bash
# Minimalist senior dev mode (smallest complete diff, no speculative bloat)
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/coding/ponytail/AGENTS.md -o AGENTS.md

# Terse mode (cuts output tokens while keeping code exact)
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/coding/caveman/AGENTS.md -o AGENTS.md

# Anti-slop UI direction
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/design/taste-skill/AGENTS.md -o AGENTS.md
```

### Sync on a Work Laptop

```bash
git clone --depth 1 https://github.com/AmanJozf/agent-arsenal.git
```

Then copy only the suites you want from `skills/<category>/<suite>/` into your agent's skills directory (for example `~/.gemini/config/skills/` for Antigravity or `~/.claude/skills/` for Claude Code).

---

## Compatibility

| Assistant | How it loads | Location |
|---|---|---|
| **Antigravity / Gemini CLI** | Global skill or workspace rule | `~/.gemini/config/skills/` or `AGENTS.md` |
| **Claude Code** | System rules or plugins | `CLAUDE.md` or `.claude-plugin/` |
| **Cursor / Windsurf** | Workspace rules | `.cursorrules` or `AGENTS.md` |
| **Codex / Copilot / OpenCode** | Instruction file | `AGENTS.md` / `codex.toml` / `opencode.json` |

---

## Skills Catalog

### 1. Coding & Engineering (`skills/coding/`)

| Skill | What it does | Source |
|---|---|---|
| [**Ponytail**](./skills/coding/ponytail/) | Minimalist dev mode: smallest complete diff, no speculative abstractions, 98% coverage on critical logic. | [dietrichgebert/ponytail](https://github.com/dietrichgebert/ponytail) |
| [**Caveman**](./skills/coding/caveman/) | Terse output mode and `/caveman-commit` to cut token waste without losing technical accuracy. | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) |
| [**Superpowers**](./skills/coding/superpowers/) | 15 structured workflow skills: brainstorming, implementation planning, TDD, debugging, and subagent dev. | [obra/superpowers](https://github.com/obra/superpowers) |
| [**Karpathy Skills**](./skills/coding/karpathy-skills/) | Guardrails against silent assumptions, scope creep, dead code, and over-engineering. | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) |
| [**GSD**](./skills/coding/gsd/) | Spec-driven, phase-by-phase planning and execution to prevent context rot on large builds. | [gsd-build/get-shit-done](https://github.com/gsd-build/get-shit-done) |
| [**gstack**](./skills/coding/gstack/) | Opinionated startup engineering workflow, plan reviews, QA, and shipping discipline. | [garrytan/gstack](https://github.com/garrytan/gstack) |
| [**Agent Skills**](./skills/coding/agent-skills/) | 25 engineering skills by Addy Osmani covering specs, TDD, code review, debugging, and security. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) |
| [**Anthropic Skills**](./skills/coding/anthropic-skills/) | 19 official reference skills for PDF, DOCX, PPTX, XLSX, MCP building, and webapp testing. | [anthropics/skills](https://github.com/anthropics/skills) |
| [**Matt Pocock Skills**](./skills/coding/matt-pocock-skills/) | Practical TypeScript, planning, and daily engineering workflow skills. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [**Vercel Suite**](./skills/coding/vercel-suite/) | React 19 and Next.js best practices, composition patterns, view transitions, and Vercel deploy. | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) |
| [**Graphify**](./skills/coding/graphify/) | Turns code, docs, SQL schemas, configs, and PDFs into a deterministic AST knowledge graph (`tree-sitter`). | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) |
| [**Find Skills**](./skills/coding/find-skills/) | Searches and installs community skills on demand via `npx skills find` / `add`. | [vercel-labs/skills](https://github.com/vercel-labs/skills) |
| [**Planning with Files**](./skills/coding/planning-with-files/) | Persistent file-based planning (`task_plan.md`, `findings.md`, `progress.md`) for long sessions. | [OthmanAdi/planning-with-files](https://github.com/OthmanAdi/planning-with-files) |
| [**Understand Anything**](./skills/coding/understand-anything/) | Turns unfamiliar or large codebases into interactive architecture maps for onboarding. | [Lum1104/Understand-Anything](https://github.com/Lum1104/Understand-Anything) |
| [**Prompt Master**](./skills/coding/prompt-master/) | Tool-specific prompt optimizer covering 20+ AI tools (LLMs, coding agents, image/video, automation). | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) |

### 2. Multi-Agent Orchestration (`skills/orchestration/`)

| Skill | What it does | Source |
|---|---|---|
| [**Paperclip**](./skills/orchestration/paperclip/) | Self-hosted Node.js/React control plane for orchestrating multi-agent teams with org charts and cost tracking. | [paperclipai/paperclip](https://github.com/paperclipai/paperclip) |
| [**Arena Skill**](./skills/orchestration/arena-skill/) | Spawns competing sub-agent strategies on hard problems and picks the winner in a bracket. | [Jakeschincariol/arena-skill](https://github.com/Jakeschincariol/arena-skill) |
| [**LLM Council**](./skills/orchestration/llm-council/) | Multi-perspective council workflow (propose, blind critique, chairman verdict) for tough decisions. | [karpathy/llm-council](https://github.com/karpathy/llm-council) |

### 3. Reverse Engineering (`skills/reverse-engineering/`)

| Skill | What it does | Source |
|---|---|---|
| [**Craft Anything**](./skills/reverse-engineering/craft-anything/) | Pure-Rust clean-room inspection and rebuild engine with 320 CLI/MCP tools. | [storytold/craft-anything](https://github.com/storytold/craft-anything) |

### 4. Security & AppSec (`skills/security/`)

| Skill | What it does | Source |
|---|---|---|
| [**Shannon**](./skills/security/shannon/) | Code-aware AI security tester for web apps and APIs before production. | [KeygraphHQ/shannon](https://github.com/KeygraphHQ/shannon) |
| [**HexStrike AI**](./skills/security/hexstrike-ai/) | Python MCP server bridging AI agents to security CLI tools in Kali/WSL2/Docker. | [0x4m4/hexstrike-ai](https://github.com/0x4m4/hexstrike-ai) |
| [**Trail of Bits Skills**](./skills/security/trailofbits-skills/) | 100 security skills: CodeQL/Semgrep static analysis, differential review, sharp edges, insecure defaults, supply-chain audit. | [trailofbits/skills](https://github.com/trailofbits/skills) |

### 5. Design & UI (`skills/design/`)

| Skill | What it does | Source |
|---|---|---|
| [**Taste Skill**](./skills/design/taste-skill/) | Editorial art direction, typography hierarchy, and contrast without generic AI UI patterns. | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) |
| [**Unslop**](./skills/design/unslop/) | 9-pass UI redline cleanup to remove repetitive cards, glowing borders, and visual clutter. | [heydamir/unslop](https://github.com/heydamir/unslop) |
| [**Impeccable**](./skills/design/impeccable/) | Structured UI critique, audit, polish, and `DESIGN.md` enforcement. | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |
| [**Emil Design Eng**](./skills/design/emil-design-eng/) | 23 UI craft and animation skills (spring physics, easing curves, layout-shift fixes, gestures, UI research). | [emilkowalski/skills](https://github.com/emilkowalski/skills) |
| [**UI/UX Pro Max**](./skills/design/ui-ux-pro-max/) | Color palettes by industry, font pairings, UI styles, and UX checklists. | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| [**Awesome Design MD**](./skills/design/awesome-design/) | 130+ brand `DESIGN.md` token contracts (Stripe, Linear, Apple, Vercel, Supabase, Notion, Anthropic, OpenAI). | [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md) |
| [**Web Design Guidelines**](./skills/design/web-design-guidelines/) | Automated audit for WCAG AA accessibility, semantic HTML, touch targets, and layout shift. | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) |
| [**Framer Motion**](./skills/design/framer-motion/) | Spring physics presets, `layoutId` transitions, and scroll-triggered React animations. | [motion.dev](https://motion.dev/) |
| [**21st.dev**](./skills/design/21st-dev/) | React/shadcn UI component search and brand SVG logos via Magic MCP. | [21st-dev/magic-mcp](https://github.com/21st-dev/magic-mcp) |
| [**Screenshot to Code**](./skills/design/screenshot-to-code/) | Converts screenshots, mockups, and wireframes into responsive HTML/React + Tailwind. | [abi/screenshot-to-code](https://github.com/abi/screenshot-to-code) |
| [**Image-to-Code**](./skills/design/image-to-code-skill/) | Enforces clean viewport hierarchy and avoids cluttered card-in-card nesting. | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) |
| [**Uiverse Galaxy**](./skills/design/uiverse/) | 3,000+ pure CSS and Tailwind micro-components with zero npm bloat. | [uiverse-io/galaxy](https://github.com/uiverse-io/galaxy) |
| [**Web Asset Generator**](./skills/design/web-asset-generator/) | Generates favicons, app icons, manifests, and OpenGraph social preview images. | [alonw0/web-asset-generator](https://github.com/alonw0/web-asset-generator) |

### 6. Presentations & Diagrams (`skills/presentations-diagrams/`)

| Skill | What it does | Source |
|---|---|---|
| [**PPT Master**](./skills/presentations-diagrams/ppt-master/) | Generates editable `.pptx` PowerPoint decks directly from documents and outlines. | [hugohe3/ppt-master](https://github.com/hugohe3/ppt-master) |
| [**Diagram Design**](./skills/presentations-diagrams/diagram-design/) | Turns codebases and specs into clean architecture and system diagrams. | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) |
| [**Archify**](./skills/presentations-diagrams/archify/) | Interactive HTML architecture diagrams, codebase coupling analysis, PR walkthroughs, and SVG/PNG/PPTX exports. | [tt-a1i/archify](https://github.com/tt-a1i/archify) |

### 7. 3D Modeling (`skills/3d/`)

| Skill | What it does | Source |
|---|---|---|
| [**img2threejs**](./skills/3d/img2threejs/) | Generates procedural, animation-ready Three.js 3D models from reference images. | [img2threejs/img2threejs](https://github.com/img2threejs/img2threejs) |

### 8. Browser Automation & Scraping (`skills/browser-automation/`)

| Skill | What it does | Source |
|---|---|---|
| [**Playwright CLI**](./skills/browser-automation/playwright-cli/) | Token-efficient browser testing and screenshots via CLI without context bloat. | [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) |
| [**Playwright MCP**](./skills/browser-automation/playwright-mcp/) | Structured browser control and accessibility snapshots over MCP. | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) |
| [**Firecrawl**](./skills/browser-automation/firecrawl/) | 5 skills for scraping, crawling, searching, and turning URLs into clean markdown. | [mendableai/firecrawl](https://github.com/mendableai/firecrawl) |
| [**Apify MCP**](./skills/browser-automation/apify/) | Web scraping, search, and 1,500+ cloud actors via MCP. | [apify/apify-mcp-server](https://github.com/apify/apify-mcp-server) |
| [**Flight Scout**](./skills/browser-automation/flight-scout/) | 3-way flight fare comparison (Round-trip, Multi-city, Alt-hub) with single-ticket and booking-page bag verification. | [AmanJozf/agent-arsenal](https://github.com/AmanJozf/agent-arsenal/tree/main/skills/browser-automation/flight-scout) |

### 9. Web & Social Research (`skills/research/`)

| Skill | What it does | Source |
|---|---|---|
| [**Last 30 Days**](./skills/research/last30days/) | Aggregates and ranks recent discussions across Reddit, X, Hacker News, YouTube, and GitHub. | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) |
| [**Agent Reach**](./skills/research/agent-reach/) | Zero-API-fee reader for Reddit, X/Twitter, YouTube transcripts, GitHub, and web pages. | [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) |
| [**Exa Search**](./skills/research/exa-search/) | Neural/semantic search across arXiv papers, GitHub repos, benchmarks, and docs via Exa MCP & API. | [exa.ai](https://exa.ai) |

### 10. Academic & Thesis (`skills/academic/`)

| Skill | What it does | Source |
|---|---|---|
| [**Academic Research Skills**](./skills/academic/academic-research-skills/) | 5-skill suite for deep research, literature screening, thesis drafting, and peer review simulation. | [Imbad0202/academic-research-skills](https://github.com/Imbad0202/academic-research-skills) |
| [**Academic Research Agent**](./skills/academic/academic-research-agent/) | CS Master's/PhD problem definition, novelty validation, and experiment planning. | [ngtiendong/Academic-Research-Agent-Skill](https://github.com/ngtiendong/Academic-Research-Agent-Skill) |
| [**Book to Skill**](./skills/academic/book-to-skill/) | Converts books, textbooks, and PDFs into modular, on-demand Agent Skills. | [virgiliojr94/book-to-skill](https://github.com/virgiliojr94/book-to-skill) |
| [**Consensus**](./skills/academic/consensus/) | Peer-reviewed academic search (400M+ papers), study-quality filters, and claim verification via Consensus MCP & API. | [consensus.app](https://consensus.app) |
| [**ResearchRabbit**](./skills/academic/research-rabbit/) | Citation-network literature mapping (*Earlier/Later/Similar Work*) with Zotero sync and open-source MCP options. | [researchrabbit.ai](https://researchrabbit.ai) |

### 11. Video (`skills/video-media/`)

| Skill | What it does | Source |
|---|---|---|
| [**HyperFrames**](./skills/video-media/hyperframes/) | HTML/CSS/GSAP-to-video engine for frame-accurate MP4/WebM renders and motion graphics. | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) |
| [**OpenMontage**](./skills/video-media/openmontage/) | Multi-agent video production pipeline (research, script, scene plan, assets, edit, render). | [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) |
| [**Brag**](./skills/video-media/brag/) | Reads project code to compose and render automated product launch videos. | [latent-spaces/brag](https://github.com/latent-spaces/brag) |
| [**Watch**](./skills/video-media/watch/) | Extracts timestamped frames and transcripts from YouTube, Loom, or local video. | [bradautomates/claude-video](https://github.com/bradautomates/claude-video) |
| [**FFmpeg Skill**](./skills/video-media/ffmpeg-skill/) | Local FFmpeg editing toolkit with 40+ workflows for trimming, resizing, captioning, and social exports. | [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) |
| [**Media Sorter**](./skills/video-media/media-sorter/) | Lossless photo/HEIC/Live Photo/video organizer & renamer using EXIF + `ffprobe` metadata, SHA-256 duplicate quarantine, dry-run previews, and undo manifests. | Built-in |
| [**SubForge**](./skills/video-media/subforge/) | Local-first English subtitle studio: 1-click embedded extraction, online lookup (SubDL, OpenSubtitles, YTS fallback), auto-language Groq Whisper Large v3 / offline `faster-whisper` CPU `int8`, timing-sync editor, and lossless MKV muxing. | Built-in |

### 12. Voice & Audio (`skills/voice-audio/`)

| Skill | What it does | Source |
|---|---|---|
| [**VoiceStudio**](./skills/voice-audio/voicestudio/) | Local-first voice cloning, TTS, Whisper STT, and 600+ language video dubbing with MCP support. | [debpalash/VoiceStudio](https://github.com/debpalash/VoiceStudio) |
| [**Handy**](./skills/voice-audio/handy/) | Offline speech-to-text desktop app using local Whisper/Parakeet models. | [cjpais/Handy](https://github.com/cjpais/Handy) |

### 13. Writing (`skills/writing/`)

| Skill | What it does | Source |
|---|---|---|
| [**Humanizer**](./skills/writing/humanizer/) | Strips 26 common AI writing tells while preserving facts and voice. | [blader/humanizer](https://github.com/blader/humanizer) |

### 14. Career (`skills/career/`)

| Skill | What it does | Source |
|---|---|---|
| [**Career Ops**](./skills/career/career-ops/) | Job-description scoring, ATS checks, and CV tailoring pipeline. | [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops) |

### 15. Gateways & Routing (`skills/gateways/`)

| Skill | What it does | Source |
|---|---|---|
| [**OmniRoute**](./skills/gateways/omniroute/) | Unified OpenAI-compatible gateway for 375+ providers and 1,400+ models with RTK + Caveman compression. | [cheaper-inference/OmniRoute](https://github.com/cheaper-inference/OmniRoute) |
| [**FreeLLMAPI**](./skills/gateways/freellmapi/) | Aggregates free LLM provider endpoints behind a single `/v1` router. | [tashfeenahmed/freellmapi](https://github.com/tashfeenahmed/freellmapi) |

### 16. Memory (`skills/memory/`)

| Skill | What it does | Source |
|---|---|---|
| [**Mem0**](./skills/memory/mem0/) | Persistent cross-session memory for user preferences and project context. | [mem0ai/mem0](https://github.com/mem0ai/mem0) |

### 17. Device Automation (`skills/automation/`)

| Skill | What it does | Source |
|---|---|---|
| [**CleanYourTV**](./skills/automation/cleanyourtv/) | Debloats Android TV / Google TV over Wi-Fi ADB. | [Gathin23/cleanyourtv](https://github.com/Gathin23/cleanyourtv) |
| [**Homedroid**](./skills/automation/homedroid/) | Turns an old Android 8+ phone into a no-root self-hosted home server (Jellyfin, Immich, Home Assistant, Vaultwarden, Tailscale, etc.). | [sudiptacmd/homedroid](https://github.com/sudiptacmd/homedroid) |
| [**RustDesk**](./skills/automation/rustdesk/) | Open-source, end-to-end encrypted remote desktop client and self-hosted relay server (`hbbs` + `hbbr`). | [rustdesk/rustdesk](https://github.com/rustdesk/rustdesk) |
| [**Immich**](./skills/automation/immich/) | Self-hosted Google Photos alternative via Docker Compose with mobile auto-backup, local ML search, Tailscale access, and 3-2-1 backups. | [immich-app/immich](https://github.com/immich-app/immich) |
| [**Obsidian Skills**](./skills/automation/obsidian-skills/) | Official Obsidian agent skills (Markdown, Bases, JSON Canvas, CLI) for vault workflows. | [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) |

### 18. Work & Productivity (`skills/work/`)

| Skill | What it does | Source |
|---|---|---|
| [**Knowledge Work Plugins**](./skills/work/knowledge-work-plugins/) | Anthropic's department-level playbooks (engineering, product, ops, data, finance, legal, sales, HR, support). | [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) |

### 19. Marketing & SEO (`skills/marketing/`)

| Skill | What it does | Source |
|---|---|---|
| [**Marketing Skills**](./skills/marketing/marketingskills/) | 53 skills for copywriting, SEO, CRO, pricing, launches, email, and A/B testing. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [**Open SEO**](./skills/marketing/open-seo/) | Open-source SEO skill definitions for keyword research, rank tracking, and site audits. | [every-app/open-seo](https://github.com/every-app/open-seo) |

---

## Resources (`resources/`)

- [**MotionSites Showcase**](./resources/design-inspiration/motion-sites/): Curated gallery of motion-driven websites with prompt blueprints and video backgrounds.

---

## Repository Layout

```text
agent-arsenal/
├── README.md
├── LICENSE
├── skills/
│   ├── coding/                  # Ponytail, Caveman, Superpowers, Karpathy, GSD, gstack, Graphify, Anthropic, Matt Pocock, Vercel, Find Skills, Planning with Files, Understand Anything, Prompt Master
│   ├── orchestration/           # Paperclip, Arena Skill, LLM Council
│   ├── reverse-engineering/     # Craft Anything
│   ├── security/                # Shannon, HexStrike AI, Trail of Bits Skills
│   ├── design/                  # Taste-Skill, Unslop, Impeccable, Emil Design Eng, UI/UX Pro Max, Awesome Design MD, Framer Motion, 21st.dev, Web Asset Generator
│   ├── presentations-diagrams/  # PPT Master, Diagram Design, Archify
│   ├── 3d/                      # img2threejs
│   ├── browser-automation/      # Playwright CLI/MCP, Firecrawl, Apify, Flight Scout
│   ├── research/                # Last 30 Days, Agent Reach, Exa Search
│   ├── academic/                # Academic Research Skills, Academic Research Agent, Book to Skill, Consensus, ResearchRabbit
│   ├── video-media/             # HyperFrames, OpenMontage, Brag, Watch, FFmpeg Skill, Media Sorter, SubForge
│   ├── voice-audio/             # VoiceStudio, Handy
│   ├── writing/                 # Humanizer
│   ├── career/                  # Career Ops
│   ├── gateways/                # OmniRoute, FreeLLMAPI
│   ├── memory/                  # Mem0
│   ├── automation/              # CleanYourTV, Homedroid, RustDesk, Immich, Obsidian Skills
│   ├── work/                    # Knowledge Work Plugins
│   └── marketing/               # Marketing Skills, Open SEO
└── resources/
```

---

## License

MIT — see [LICENSE](./LICENSE). Individual skills retain their upstream licenses.
