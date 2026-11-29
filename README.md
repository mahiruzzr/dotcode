# dotcode

A minimal terminal coding agent built with Python and the Anthropic SDK.

![dotcode](assets/screenshot.png)

## Features

- Interactive multi-turn CLI loop with conversation history, clearable with `/c`
- Tool-calling agent loop capped at 50 turns per request (`MAX_TURNS = 50`)
- Workspace-scoped file tools (`safe_path` keeps file operations inside the current directory)
- Shell execution with a 120-second timeout and basic dangerous-command filtering
- Tool errors are returned to the model as tool results instead of crashing the loop
- Agent replies rendered as Markdown with [Rich](https://github.com/Textualize/rich); compact one-line previews for tool calls and results
- Supports custom Anthropic-compatible endpoints via `ANTHROPIC_BASE_URL`

## Usage

1. Install dependencies (Python 3.10+):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create a `.env` file in the directory you run the agent from (values override existing environment variables):

```env
ANTHROPIC_API_KEY=your_api_key
MODEL_ID=your_model_id
# Optional: custom Anthropic-compatible endpoint (ANTHROPIC_AUTH_TOKEN is ignored when set)
# ANTHROPIC_BASE_URL=https://api.example.com/anthropic
```

3. Start the agent (the current directory becomes the workspace):

```bash
python code.py
```

## Commands

At the `❯` prompt:

- `<message>` — Send a task or question to the agent
- `/c` — Clear the conversation context
- `q` or `exit` — Quit the session (`Ctrl+C` and `Ctrl+D` also exit)

## Tools

- `bash` — Run a shell command (`command`) in the system shell (`cmd.exe` on Windows), with basic dangerous-command filtering, a 120s timeout, and output capped at 50,000 chars
- `read_file` — Read a UTF-8 file in the workspace (`path`, optional `limit` lines)
- `write_file` — Write UTF-8 content to a workspace file (`path`, `content`), creating parent directories as needed
- `edit_file` — Replace the first exact match of `old_text` with `new_text` in a workspace file (`path`, `old_text`, `new_text`)
- `glob` — Find workspace files matching `pattern` (`**` matches recursively; up to 200 matches)

## License

MIT

## Acknowledgements

Special thanks to:

- **ChatGPT (OpenAI)** — AI development assistance, architecture discussions, code analysis, debugging, and design recommendations.

This project was developed through human creativity and AI-assisted collaboration.
