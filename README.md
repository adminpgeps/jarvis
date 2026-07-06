# JARVIS AI

A production-quality, modular AI desktop assistant inspired by Iron Man's JARVIS: multi-agent
orchestration, computer control, coding assistance, automation workflows, voice, vision, and a
hot-swappable plugin system.

## Quick start

```bash
pip install -e ".[dev]"          # core + tests
pip install -e ".[all,dev]"      # everything (GUI, voice, vision, control, memory, api, web)

jarvis            # desktop GUI (needs the gui extra)
jarvis --cli      # terminal chat
jarvis --goal "research X and write a summary"   # one multi-agent run
```

### Primary model

JARVIS uses **Ollama** with **`nemotron-3-super:cloud`** by default. Make sure Ollama is running
(`ollama serve`) and the model is available (`ollama pull nemotron-3-super:cloud`).

Swap providers without code changes via environment variables:

```bash
JARVIS_AI_PROVIDER=ollama|openai|claude|gemini|local
JARVIS_AI_MODEL=<model name>
JARVIS_AI_OPENAI_API_KEY=...     # etc.
```

## Architecture

```
jarvis/
├── core/              config, message bus, DI container, structured logging, errors
├── ai/                AIProvider abstraction + Ollama/OpenAI/Claude/Gemini/Local providers
├── agents/            agent framework (own memory, tools, reasoning, task queue) + 21 agents
├── memory/            short-term, conversation, long-term, semantic (ChromaDB) memory
├── computer_control/  apps, processes, mouse/keyboard, clipboard, screenshots, power, volume
├── vision/            screen capture, OCR, UI element detection (OpenCV)
├── voice/             wake word ("jarvis"), STT, interruptible TTS, offline mode
├── automation/        workflows, triggers (manual/schedule/event/app-launch), scheduler
├── plugins/           hot-swappable plugins exposing commands/agents/tools/UI
├── reasoning/         reasoning agent
├── planning/          planner agent + plan models
├── security/          permission system, sandbox mode, encrypted secrets, audit log
├── database/          SQLite store + JSON cache
├── api/               optional FastAPI HTTP server
├── frontend/          CustomTkinter GUI: sidebar, chat, voice orb, command palette, overlay
└── backend/           the Kernel: composition root wiring everything together
```

### Multi-agent execution

```
Master Agent → Planner → subtasks → assigned agents (run concurrently by
dependency level) → Master combines results
```

Agents communicate only through the internal async message bus
(`agent.<name>.task` topics with request/response correlation).

Agents: master, planner, reasoning, coding, research, web, vision, voice, automation,
pc_control, terminal, file, memory, project_manager, documentation, debug, security,
email, calendar, system_monitor, plugin_manager.

## Security

Every dangerous action (deleting files, running programs, killing processes, changing system
settings, destructive shell commands) goes through the **PermissionManager**: the user must
approve it in the GUI/CLI, everything is written to an append-only **audit log**, and
**sandbox mode** (`JARVIS_SANDBOX_MODE=1`) denies all dangerous actions outright. Secrets are
stored encrypted at rest.

## Development

```bash
ruff check .          # lint
black .               # format
pytest                # tests (offline; uses the LocalProvider)
```

## Plugins

Drop a Python file exposing a `PLUGIN` instance (subclass of `jarvis.plugins.base.Plugin`)
into `~/.jarvis/plugins/`. See `jarvis/plugins/builtin/weather.py` for a complete example.
Plugins can be loaded, unloaded, and hot-reloaded at runtime and should use official APIs of
the services they integrate (Discord, Slack, GitHub, Spotify, Notion, ...).
