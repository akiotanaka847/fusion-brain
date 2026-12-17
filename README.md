# Fusion Brain

A brain for **Adobe Workfront Fusion**, built for Claude Code. It builds simple or complex flows and hands them over as JSON ready to import, or builds them directly in Fusion. It analyzes blueprints and finds their bottlenecks, connects APIs, brings in AI agents, guides the developer step by step, and **learns** from what you teach it.

The agent's guides, the tool's subcommands (`validar`, `aprender`, `privado`) and its output are written in Spanish.

---

## Install

You need Claude Code (the terminal, or the Code tab of the desktop app), Python 3.9 or later, and git.

```bash
claude plugin marketplace add akiotanaka847/fusion-brain
```

```bash
claude plugin install fusion-brain@fusion-brain
```

Restart Claude Code.

**To let it work inside your Fusion** (optional). Each person signs in with their own Adobe account:

```bash
claude mcp add --scope user --transport http fusion-mcp https://mcp.fusion.adobe.com/mcp
```

```bash
claude mcp add --scope user --transport http workfront https://mcp.workfront.adobe.com/mcp/v1/workfront
```

Then run `/mcp` inside Claude Code to sign in. Your Fusion and Workfront admins decide whether writing is allowed.

| | Not connected | Connected |
| --- | --- | --- |
| Build | Hands over a reviewed JSON blueprint, plus what you have to pick when you import it | Validates it against your team, tests it in a throwaway scenario, and publishes it once you approve |
| Analyze | The JSON you paste | Any of your scenarios, with its real runs and operations |
| Troubleshoot | Based on what you tell it | Reads runs, bundles, queues and connections |

**Update:**

```bash
claude plugin marketplace update fusion-brain
```

```bash
claude plugin update fusion-brain@fusion-brain
```

What the brain learned on your machine lives in `~/.fusion-brain` and survives updates.

---

## Use

Just talk; Claude brings it in on its own when the topic is Fusion. Or call it:

| To | Type |
| --- | --- |
| Get guidance | `/fusion-brain:fusion I don't know where to start` |
| Build | `/fusion-brain:fusion when a request comes in, create it in the CRM and store the ID in Workfront` |
| Analyze | `/fusion-brain:fusion analyze this blueprint, 200 items and 30 events a day` and paste the JSON |
| Connect | `/fusion-brain:fusion connect Fusion to an API that uses OAuth 2.0` |
| AI agents | `/fusion-brain:fusion I want an agent to create requests without seeing credentials` |
| Troubleshoot | `/fusion-brain:fusion my scenario ran green and wrote nothing` |
| Teach it | `/fusion-brain:aprender` plus the file, the text or the lesson |

---

## How it learns

| You give it | It learns |
| --- | --- |
| A scenario export | The modules it uses, their version and their fields. Names only, never values |
| The response from `fusion_apps_get` | A whole app, with its required fields and their options |
| A document, a meeting, a solved error | The lessons that help someone else, one at a time, each with its source |
| "Catch up with Adobe" | Downloads the official documentation and reports what changed, including what Adobe **removed** |

Three rules keep it reliable:

1. **Nothing gets in without a source.** Adobe facts carry the page, tested facts carry what was tested, and what someone said stays "to be verified" until it is tested.
2. **It does not pile up contradictions.** If a note looks like an existing one, it makes you compare them and retire the one that no longer holds.
3. **It does not keep what it shouldn't.** It rejects credentials, webhook URLs, emails, IDs and instance domains. It cannot guess your clients' names: write them in `~/.fusion-brain/privado.txt`, one per line, and it rejects those too. That list never leaves your machine.

What it learns stays on each person's machine. To share it with the whole team:

```bash
python3 plugins/fusion-brain/herramientas/cerebro.py aprender compartir --repo .
```

That leaves the changes ready in your copy of the repository, without apps that belong to a client or fields an account named. Review them with `cerebro.py privado .`, which must report 0 findings, and with `git diff`; then bump `version` in `plugins/fusion-brain/.claude-plugin/plugin.json` and open a pull request.

---

## What's inside

| Path in `plugins/fusion-brain/` | What it is |
| --- | --- |
| [`agents/fusion-experto.md`](plugins/fusion-brain/agents/fusion-experto.md) | The agent: how to build, analyze, troubleshoot, connect, guide and learn |
| [`skills/`](plugins/fusion-brain/skills/) | The `/fusion-brain:fusion` and `/fusion-brain:aprender` commands |
| [`conocimiento/`](plugins/fusion-brain/conocimiento/) | Guides: blueprint, mapping, platform, connections and APIs, Workfront, AI and agents, MCP servers |
| [`catalogo/modulos.json`](plugins/fusion-brain/catalogo/modulos.json) | 120 apps and 165 Fusion modules with their internal names. 12 apps have all their fields |
| [`plantillas/`](plugins/fusion-brain/plantillas/) | Eight starter blueprints: webhook, scheduled, batch, pagination, chain, AI with review, tool for an agent |
| [`herramientas/cerebro.py`](plugins/fusion-brain/herramientas/cerebro.py) | Blueprint validator, catalog, Adobe documentation search and learning. No dependencies |

You can use it without Claude:

```bash
python3 plugins/fusion-brain/herramientas/cerebro.py validar my-blueprint.json --items 200 --eventos 30
```

## How well tested it is

- The validator was run on 179 blueprints that Fusion had accepted: no false structure errors. The errors it flagged were real bugs in those flows.
- Every validator rule has a test that triggers it ([`pruebas/`](pruebas/)).
- The template expressions were tested with the real JSONata engine and hostile inputs.
- **The templates have not run inside a Fusion instance yet.** Treat them like any new flow: test first in a throwaway scenario.
- The catalog comes from one instance; depending on your license, some apps may not be available to you.

```bash
python3 -m unittest discover -s pruebas
```

[`execution/eval-agente/`](execution/eval-agente/) has a blueprint with twelve planted problems, to check that the agent explains them well.

---

## Codex and other agents

They read [`AGENTS.md`](AGENTS.md), which points to the same brain: [`docs/instalar-cerebro-codex.md`](docs/instalar-cerebro-codex.md) (in Spanish).

## Security

The repository is public and holds only logic: how a flow is built and how Fusion and Workfront behave. No credentials, webhook URLs, IDs, client or people names, or real data go in. Every change goes through an automatic check that scans all the files. Nothing is published to Fusion without explicit approval.

## License

[MIT](LICENSE) © 2026 Akio Tanaka. Adobe's documentation is not copied here: each person downloads it from Adobe's public repositories (`AdobeDocs`, MIT license).
