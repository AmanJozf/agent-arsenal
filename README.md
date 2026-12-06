<div align="center">

# ⚡ Agent Arsenal

### Curated AI Coding Skills, Anti-Slop UI Engines & Autonomous Playbooks

A battle-tested personal catalog of high-impact AI coding skills, agent prompt rules, multi-provider gateways, browser automation, and token-saving workflows for **Antigravity**, **Claude Code**, **Cursor**, **Codex**, **Windsurf**, and any `AGENTS.md`-compatible assistant.

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/AmanJozf/agent-arsenal/pulls)
[![Compatible With](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Antigravity%20%7C%20Cursor%20%7C%20Codex-purple)](README.md)
[![Skills Count](https://img.shields.io/badge/Curated%20Skills-260+-orange.svg)](skills/)

<br/>

> **💡 Zero-Friction Reference:** Every skill folder includes a dedicated `WHAT_THIS_DOES.txt` containing a 1–3 sentence plain-English summary and an exact prompt example you can copy-paste.

</div>

---

## ⚡ Quick Start: Use Any Skill in 5 Seconds

Drop any skill directly into your current project workspace:

```bash
# 1. Grab Ponytail (Minimalist Senior Dev Mode — no bloat, 98% risky logic tested):
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/coding/ponytail/AGENTS.md -o AGENTS.md

# 2. Grab Caveman (Terse Mode — cuts 40-70% output tokens & conversational filler):
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/coding/caveman/AGENTS.md -o AGENTS.md

# 3. Grab Taste Skill (Anti-Slop Frontend — editorial design, no purple blobs):
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/design/taste-skill/AGENTS.md -o AGENTS.md

# 4. Grab Unslop (9-Pass Anti-Slop Redline Engine — quiets chrome, fixes AI tells):
curl -fsSL https://raw.githubusercontent.com/AmanJozf/agent-arsenal/main/skills/design/unslop/AGENTS.md -o AGENTS.md
```

*(For Claude Code, Cursor, or Codex CLI native marketplace commands, check each skill's dedicated folder guide).*

---

## 🧭 Compatibility Matrix

| Assistant / Environment | Integration Method | Configuration File |
|---|---|---|
| **Antigravity / Gemini CLI** | Native Global Skill or Project Rule | `~/.gemini/config/skills/` or `AGENTS.md` |
| **Cursor / Windsurf** | Workspace Rules | `.cursorrules` or root `AGENTS.md` |
| **Claude Code** | Native Plugins / System Rules | `CLAUDE.md` or `/plugin marketplace add` |
| **Codex CLI / Copilot CLI** | Plugin / Instruction File | `codex.toml` or `AGENTS.md` |
| **OpenCode / Kilo** | Agent Configuration | `opencode.json` |

---

## 📚 Categorized Skills Catalog

### 💻 1. Coding & Senior Engineering (`skills/coding/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**Ponytail**](./skills/coding/ponytail/) | **Minimalist Senior Dev Mode** | Smallest complete diff, -53% code bloat, 98% test coverage on critical logic, forbids premature abstractions. | [Guide](./skills/coding/ponytail/README.md) · [Source ↗](https://github.com/dietrichgebert/ponytail) |
| [**Caveman**](./skills/coding/caveman/) | **Terse Mode & Token-Saving Suite** | Cuts 40–70% output tokens by stripping conversational filler while keeping code exact. Includes `/caveman-commit`. | [Guide](./skills/coding/caveman/README.md) · [Source ↗](https://github.com/JuliusBrussee/caveman) |
| [**Vercel Suite**](./skills/coding/vercel-suite/) | **React 19 & Next.js Best Practices** | Production rules for Server Components, Suspense streaming, view transitions, and composition patterns. | [Guide](./skills/coding/vercel-suite/README.md) · [Source ↗](https://github.com/vercel-labs/agent-skills) |
| [**Agent Skills**](./skills/coding/agent-skills/) | **Production-Grade Engineering Skills** | 25 battle-tested senior engineering skills by Addy Osmani: TDD, spec design, code review, debugging, and security. | [Guide](./skills/coding/agent-skills/README.md) · [Source ↗](https://github.com/addyosmani/agent-skills) |
| [**Craft Anything**](./skills/coding/craft-anything/) | **Clean-Room Inspection & Rebuild Engine** | Pure-Rust reverse-engineering engine with 320 CLI/MCP tools to study websites, apps, games, and binaries, then rebuild with parity checks. | [Guide](./skills/coding/craft-anything/README.md) · [Source ↗](https://github.com/storytold/craft-anything) |
| [**Graphify**](./skills/coding/graphify/) | **AST Knowledge Graph for Codebases** | Turns code, docs, SQL schemas, configs, and PDFs into a deterministic local knowledge graph (`tree-sitter`) for caller tracing & PR blast radius. | [Guide](./skills/coding/graphify/README.md) · [Source ↗](https://github.com/Graphify-Labs/graphify) |
| [**Superpowers**](./skills/coding/superpowers/) | **15-Skill Structured Dev Workflow** | Enforces brainstorming, implementation planning, subagent-driven dev, TDD, systematic debugging, and verification-before-completion. | [Guide](./skills/coding/superpowers/README.md) · [Source ↗](https://github.com/obra/superpowers) |
| [**gstack**](./skills/coding/gstack/) | **Startup Engineering & Ship Ethos** | Opinionated YC-style engineering workflow covering plan reviews, paranoid code analysis, QA, and shipping discipline. | [Guide](./skills/coding/gstack/README.md) · [Source ↗](https://github.com/garrytan/gstack) |
| [**Find Skills**](./skills/coding/find-skills/) | **Open Ecosystem Skill Discovery** | Searches and installs community agent skills on demand via `npx skills find` / `npx skills add`. | [Guide](./skills/coding/find-skills/SKILL.md) · [Source ↗](https://github.com/vercel-labs/skills) |
| [**Paperclip**](./skills/coding/paperclip/) | **AI Agent Virtual Company Control Plane** | Self-hosted Node.js/React platform to orchestrate teams of AI agents with org charts, issue queues, and API cost tracking. | [Guide](./skills/coding/paperclip/README.md) · [Source ↗](https://github.com/paperclipai/paperclip) |
| [**Arena Skill**](./skills/coding/arena-skill/) | **Parallel Multi-Strategy Solver** | Spawns competing sub-agent strategies on hard tasks, pits outputs in a bracket, and picks the strongest solution. | [Guide](./skills/coding/arena-skill/README.md) · [Source ↗](https://github.com/Jakeschincariol/arena-skill) |
| [**Karpathy Skills**](./skills/coding/karpathy-skills/) | **Anti-Overengineering LLM Guidelines** | Stops silent assumptions, scope creep, dead code, and unrequested abstractions. | [Guide](./skills/coding/karpathy-skills/README.md) · [Source ↗](https://github.com/multica-ai/andrej-karpathy-skills) |
| [**GSD**](./skills/coding/gsd/) | **Spec-Driven Phase Execution** | Prevents context rot by breaking large builds into isolated milestones, plans, and verified phases. | [Guide](./skills/coding/gsd/README.md) · [Source ↗](https://github.com/gsd-build/get-shit-done) |
| [**Anthropic Skills**](./skills/coding/anthropic-skills/) | **19 Official Reference Skills** | Official Anthropic skills for PDF, DOCX, PPTX, XLSX, MCP server building, frontend design, and webapp testing. | [Guide](./skills/coding/anthropic-skills/README.md) · [Source ↗](https://github.com/anthropics/skills) |
| [**Matt Pocock Skills**](./skills/coding/matt-pocock-skills/) | **Daily TypeScript & Engineering Skills** | Practical TypeScript, planning, and engineering workflow skills. | [Guide](./skills/coding/matt-pocock-skills/README.md) · [Source ↗](https://github.com/mattpocock/skills) |

---

### 🎨 2. Design & Anti-Slop UI (`skills/design/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**Taste Skill**](./skills/design/taste-skill/) | **Anti-Slop Art Direction & Aesthetics** | Replaces generic AI purple blobs and repetitive cards with authentic editorial typography, spacing, and contrast. | [Guide](./skills/design/taste-skill/README.md) · [Source ↗](https://github.com/Leonxlnx/taste-skill) |
| [**Unslop**](./skills/design/unslop/) | **9-Pass Anti-Slop UI Redline Engine** | Eliminates formulaic AI tells (purple blobs, glowing borders, emoji badges) via structured 9-pass refinement. | [Guide](./skills/design/unslop/README.md) · [Source ↗](https://github.com/heydamir/unslop) |
| [**UI/UX Pro Max**](./skills/design/ui-ux-pro-max/) | **Design Intelligence Database** | Searchable system for product color palettes by industry, font pairings, UI styles, and UX anti-pattern checklists. | [Guide](./skills/design/ui-ux-pro-max/README.md) · [Source ↗](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| [**Awesome Design MD**](./skills/design/awesome-design/) | **84+ Tech Brand Design Systems** | Complete token contracts (`DESIGN.md`) for Stripe, Linear, Apple, Vercel, Supabase, Tesla, Notion, and Raycast. | [Guide](./skills/design/awesome-design/README.md) · [Source ↗](https://github.com/VoltAgent/awesome-design-md) |
| [**Framer Motion**](./skills/design/framer-motion/) | **Production React Animation Engine** | Pre-calibrated spring physics, shared layout transitions (`layoutId`), scroll triggers, and exit animations. | [Guide](./skills/design/framer-motion/README.md) · [Source ↗](https://motion.dev/) |
| [**Web Design Guidelines**](./skills/design/web-design-guidelines/) | **Vercel Interface Standards** | Automated audit against production standards: accessibility (WCAG AA), semantic tags, touch targets, zero layout shift. | [Guide](./skills/design/web-design-guidelines/README.md) · [Source ↗](https://github.com/vercel-labs/agent-skills) |
| [**21st.dev**](./skills/design/21st-dev/) | **Component Generator & Logo Search** | 10,000+ shadcn-compatible React components and official SVG brand logos via Magic MCP. | [Guide](./skills/design/21st-dev/README.md) · [Source ↗](https://github.com/21st-dev/magic-mcp) |
| [**Screenshot to Code**](./skills/design/screenshot-to-code/) | **Visual Mockup Replicator** | Converts screenshots, Figma mockups, and wireframes into clean, responsive HTML/React Tailwind code. | [Guide](./skills/design/screenshot-to-code/README.md) · [Source ↗](https://github.com/abi/screenshot-to-code) |
| [**Uiverse Galaxy**](./skills/design/uiverse/) | **Zero-Dependency Micro-Components** | 3,000+ pure CSS & Tailwind buttons, switches, animated loaders, and glassmorphic cards. | [Guide](./skills/design/uiverse/README.md) · [Source ↗](https://github.com/uiverse-io/galaxy) |
| [**img2threejs**](./skills/design/img2threejs/) | **Procedural 3D Three.js Generator** | Turns 2D object images into interactive, code-only Three.js 3D models with PBR materials and studio lighting. | [Guide](./skills/design/img2threejs/README.md) · [Source ↗](https://github.com/img2threejs/img2threejs) |
| [**Image-to-Code**](./skills/design/image-to-code-skill/) | **Spacious Hero & Viewport Layouts** | Enforces clean viewport hierarchy, avoiding cluttered card-in-card nesting. | [Guide](./skills/design/image-to-code-skill/README.md) · [Source ↗](https://github.com/Leonxlnx/taste-skill) |
| [**Impeccable**](./skills/design/impeccable/) | **Design Critique & Anti-Slop Quality** | Structured UI critique, audit, polish, and `DESIGN.md` enforcement to eliminate generic AI aesthetics. | [Guide](./skills/design/impeccable/README.md) · [Source ↗](https://github.com/pbakaus/impeccable) |
| [**Emil Design Eng**](./skills/design/emil-design-eng/) | **21 UI Craft & Animation Skills** | Emil Kowalski's animation curves, spring physics, layout-shift fixes, gestures, and UI/performance cheatsheets. | [Guide](./skills/design/emil-design-eng/README.md) · [Source ↗](https://github.com/emilkowalski/skills) |
| [**PPT Master**](./skills/design/ppt-master/) | **Editable PowerPoint Deck Generator** | Generates real `.pptx` slide decks with structured layouts and speaker notes directly from documents. | [Guide](./skills/design/ppt-master/README.md) · [Source ↗](https://github.com/hugohe3/ppt-master) |
| [**Diagram Design**](./skills/design/diagram-design/) | **Magazine-Style Architecture Diagrams** | Turns codebases and system specs into crisp, readable technical and architecture diagrams. | [Guide](./skills/design/diagram-design/README.md) · [Source ↗](https://github.com/cathrynlavery/diagram-design) |

---

### 🌐 3. Browser Automation & Scraping (`skills/browser-automation/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**Playwright CLI**](./skills/browser-automation/playwright-cli/) | **Token-Efficient Browser Testing** | Microsoft CLI-based browser testing and screenshots without bloating agent context with accessibility trees. | [Guide](./skills/browser-automation/playwright-cli/README.md) · [Source ↗](https://github.com/microsoft/playwright-cli) |
| [**Playwright MCP**](./skills/browser-automation/playwright-mcp/) | **Direct Browser Control Protocol** | Click elements, fill forms, navigate pages, and capture screenshots directly via MCP server. | [Guide](./skills/browser-automation/playwright-mcp/README.md) · [Source ↗](https://github.com/microsoft/playwright-mcp) |
| [**Apify MCP**](./skills/browser-automation/apify/) | **Web Scraping & Cloud Actors** | Extract clean data from any site, search Google in real-time, and run 1,500+ pre-built cloud scrapers safely. | [Guide](./skills/browser-automation/apify/README.md) · [Source ↗](https://github.com/apify/apify-mcp-server) |
| [**Firecrawl**](./skills/browser-automation/firecrawl/) | **Clean URL-to-Markdown Extraction** | 5 skills for scraping, crawling, searching, and interacting with sites to extract clean LLM-ready markdown. | [Guide](./skills/browser-automation/firecrawl/README.md) · [Source ↗](https://github.com/mendableai/firecrawl) |
| [**Agent Reach**](./skills/browser-automation/agent-reach/) | **Zero-Fee Web & Social Reader** | Cleanly reads Reddit, X/Twitter, YouTube transcripts, GitHub, and web pages without API fees. | [Guide](./skills/browser-automation/agent-reach/README.md) · [Source ↗](https://github.com/Panniantong/Agent-Reach) |

---

### 🎬 4. Video & Media Generation (`skills/video-media/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**HyperFrames**](./skills/video-media/hyperframes/) | **HTML/GSAP-to-Video Engine** | Render frame-accurate MP4/WebM videos, launch clips, animations, and kinetic typography in pure code. | [Guide](./skills/video-media/hyperframes/README.md) · [Source ↗](https://github.com/heygen-com/hyperframes) |
| [**VoiceStudio**](./skills/video-media/voicestudio/) | **Local-First Voice Studio & ElevenLabs Alternative** | Instant voice cloning, zero-cost TTS, multi-speaker audiobooks, video dubbing, Whisper STT, and built-in MCP server. | [Guide](./skills/video-media/voicestudio/README.md) · [Source ↗](https://github.com/debpalash/VoiceStudio) |
| [**Watch**](./skills/video-media/watch/) | **Video Understanding for Agents** | Pulls timestamped frames and transcripts from YouTube, Loom, or local video to diagnose UI bugs. | [Guide](./skills/video-media/watch/README.md) · [Source ↗](https://github.com/bradautomates/claude-video) |
| [**Brag**](./skills/video-media/brag/) | **Automated Launch Videos** | Inspects your codebase and UI to compose and render an animated product demo video automatically. | [Guide](./skills/video-media/brag/README.md) · [Source ↗](https://github.com/latent-spaces/brag) |
| [**OpenMontage**](./skills/video-media/openmontage/) | **Multi-Agent Video Production Studio** | Full agentic video pipeline (research, script, scene plan, assets, edit, compose) with Python, Node.js, and Remotion. | [Guide](./skills/video-media/openmontage/README.md) · [Source ↗](https://github.com/OpenMontageInc/OpenMontage) |

---

### 🌐 5. Gateways & Token Optimization (`skills/gateways/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**OmniRoute**](./skills/gateways/omniroute/) | **Multi-Provider AI Gateway & Router** | One OpenAI-compatible endpoint for 375+ providers & 1,400+ models with auto-fallback and RTK compression. | [Guide](./skills/gateways/omniroute/README.md) · [Source ↗](https://github.com/cheaper-inference/OmniRoute) |
| [**FreeLLMAPI**](./skills/gateways/freellmapi/) | **Free LLM Gateway Pool** | Aggregates 7.4B tokens/mo across 34 free providers behind a single unified endpoint. | [Guide](./skills/gateways/freellmapi/README.md) · [Source ↗](https://github.com/tashfeenahmed/freellmapi) |

---

### 🧠 6. Memory & Hardware Automation (`skills/memory/`, `skills/automation/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**Mem0**](./skills/memory/mem0/) | **Persistent Cross-Session Memory** | Remembers your personal coding preferences, habits, and stack requirements across all chats. | [Guide](./skills/memory/mem0/README.md) · [Source ↗](https://github.com/mem0ai/mem0) |
| [**CleanYourTV**](./skills/automation/cleanyourtv/) | **Smart TV Debloater & Ad Cleaner** | Connects via Wi-Fi ADB to Android TV / Google TV to disable ads and manufacturer telemetry safely. | [Guide](./skills/automation/cleanyourtv/README.md) · [Source ↗](https://github.com/Gathin23/cleanyourtv) |
| [**Handy**](./skills/automation/handy/) | **Offline Speech-to-Text Desktop App** | Free, local Whisper/Parakeet voice dictation into any active text field without cloud subscriptions. | [Guide](./skills/automation/handy/README.md) · [Source ↗](https://github.com/cjpais/Handy) |
| [**Career Ops**](./skills/automation/career-ops/) | **AI Job Search & CV Tailoring** | Evaluates job descriptions, checks ATS fit, and tailors CVs and interview prep. | [Guide](./skills/automation/career-ops/README.md) · [Source ↗](https://github.com/career-ops-hq/career-ops) |

---

### 🎓 7. Academic Research & Thesis Preparation (`skills/academic/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|:---:|
| [**Academic Research Skills**](./skills/academic/academic-research-skills/) | **Full Academic & Paper Lifecycle** | 5-skill suite for deep research, literature reviews, thesis drafting, and multi-perspective peer review simulation. | [Guide](./skills/academic/academic-research-skills/README.md) · [Source ↗](https://github.com/Imbad0202/academic-research-skills) |
| [**Academic Research Agent**](./skills/academic/academic-research-agent/) | **CS Master's & PhD Technical Research** | Formal problem definition, Research Reality Gates, novelty validation, and experiment planning for engineering degrees. | [Guide](./skills/academic/academic-research-agent/README.md) · [Source ↗](https://github.com/ngtiendong/Academic-Research-Agent-Skill) |
| [**Last 30 Days**](./skills/academic/last30days/) | **Recent Web & Social Trend Synthesis** | Aggregates and ranks discussions from the last 30 days across Reddit, X, Hacker News, YouTube, and GitHub. | [Guide](./skills/academic/last30days/SKILL.md) · [Source ↗](https://github.com/mvanhorn/last30days-skill) |
| [**Book to Skill**](./skills/academic/book-to-skill/) | **Books & PDFs → Modular Agent Skills** | Converts textbooks, PDFs, and docs into on-demand markdown skills (chapter index, glossary, techniques, decision rules). | [Guide](./skills/academic/book-to-skill/README.md) · [Source ↗](https://github.com/virgiliojr94/book-to-skill) |

---

### ✍️ 8. Writing & Anti-AI Prose (`skills/writing/`)

| Skill | Focus & Core Value | Key Highlights | Links |
|---|---|---|---|
| [**Humanizer**](./skills/writing/humanizer/) | **Remove AI Writing Patterns** | Rewrites AI-sounding prose into natural human writing without altering facts, stripping 26 common AI tells (based on Wikipedia's Signs of AI writing). | [Guide](./skills/writing/humanizer/README.md) · [Source ↗](https://github.com/blader/humanizer) |

---

## 🌐 Inspiration Vaults (`resources/`)

- [**MotionSites Showcase**](./resources/design-inspiration/motion-sites/): Curated gallery of award-winning, motion-driven websites with 40+ prompt blueprints and 50+ hosted cinematic video backgrounds.

---

## 📂 Repository Layout

```text
agent-arsenal/
├── README.md               # Main catalog & quick-start matrix
├── LICENSE                 # Open-source MIT License
├── skills/
│   ├── coding/             # Ponytail, Caveman, Vercel Suite, Addy Osmani skills, Craft Anything, Graphify
│   ├── design/             # Taste-Skill, UI/UX Pro Max, Brand Tokens, Framer Motion
│   ├── browser-automation/ # Playwright CLI/MCP, Apify Scrapers
│   ├── video-media/        # HyperFrames, Watch, Brag Video Generator, VoiceStudio
│   ├── gateways/           # OmniRoute & FreeLLMAPI multi-model routers
│   ├── memory/             # Mem0 continuous memory layer
│   ├── automation/         # CleanYourTV device debloater
│   ├── academic/           # Academic Research Skills suite & CS Master's/PhD Agent
│   └── writing/            # Humanizer (remove AI writing tells)
└── resources/              # Design inspiration vaults and video assets
```

---

## 🤝 Contributing & Adding New Skills

Contributions, new agent skills, and prompt optimizations are welcome!

1. Place the new skill under its appropriate category: `skills/<category>/<skill-name>/`
2. Include the universal rule file (`AGENTS.md` or `SKILL.md`).
3. Add a `WHAT_THIS_DOES.txt` quick-reference summary card with a real prompt example.
4. Add a clean `README.md` with install instructions and upstream credit.
5. Open a Pull Request!

---

<div align="center">

Crafted with care by [**Aman John Joseph**](https://github.com/AmanJozf)

</div>
