# dotcode

A minimal terminal coding agent built with Python and the Anthropic SDK.

![dotcode](assets/screenshot.png)

## Features

- Interactive multi-turn CLI loop with conversation history
- Tool-calling agent loop capped at 10 turns per request (`MAX_TURNS = 10`)
- Workspace-scoped file tools (`safe_path` keeps file operations inside the current directory)
- Shell execution with a 120-second timeout and basic dangerous-command filtering
- Clean terminal output with ANSI styling, separators, and `**bold**` rendering
- Supports custom Anthropic-compatible endpoints via `ANTHROPIC_BASE_URL`

## Usage

1. Install dependencies (Python 3.10+):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create a `.env` file in the project directory:

```env
ANTHROPIC_API_KEY=your_api_key
MODEL_ID=your_model_id
# Optional: custom Anthropic-compatible endpoint
# ANTHROPIC_BASE_URL=https://api.example.com/anthropic
```

3. Start the agent:

```bash
python code.py
```

## Commands

At the `❯` prompt:

- `<message>` — Send a task or question to the agent
- `q` or `exit` — Quit the session (`Ctrl+C` and `Ctrl+D` also exit)

## Tools

- `bash` — Run a shell command (`command`), with basic dangerous-command filtering, a 120s timeout, and output capped at 50,000 chars
- `read_file` — Read a UTF-8 file in the workspace (`path`, optional `limit` lines)
- `write_file` — Write UTF-8 content to a workspace file (`path`, `content`), creating parent directories as needed
- `edit_file` — Replace the first exact match of `old_text` with `new_text` in a workspace file (`path`, `old_text`, `new_text`)
- `glob` — Recursively find workspace files matching `pattern` (up to 200 matches)

## License

MIT
