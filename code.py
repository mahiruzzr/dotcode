#!/usr/bin/env python3

import os, shutil, subprocess, traceback
from pathlib import Path

try:
    import readline
    # Keep 8-bit input intact so multibyte (e.g. CJK) characters can be typed and edited at the prompt.
    readline.parse_and_bind('set bind-tty-special-chars off')
    readline.parse_and_bind('set input-meta on')
    readline.parse_and_bind('set output-meta on')
    readline.parse_and_bind('set convert-meta off')
except ImportError:
    pass

from anthropic import Anthropic
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown

load_dotenv(override=True)
# A custom endpoint authenticates via ANTHROPIC_API_KEY, so drop any inherited bearer token that could conflict.
if os.getenv("ANTHROPIC_BASE_URL"):
    os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)

WORKDIR, client = Path.cwd(), Anthropic(base_url=os.getenv("ANTHROPIC_BASE_URL"))
MODEL, MAX_TURNS = os.environ["MODEL_ID"], 20
console = Console()

RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[2m"
BLUE, CYAN, GREEN, YELLOW, RED = (
    "\033[34m",
    "\033[36m",
    "\033[32m",
    "\033[33m",
    "\033[31m",
)

ENVIRONMENT_PROMPT = (
    "Windows: the bash tool runs through cmd.exe; use cmd.exe syntax, not Unix "
    "Bash or PowerShell syntax, and prefer dedicated file tools for file operations"
    if os.name == "nt"
    else "Unix-like: the bash tool runs the system shell"
)
SYSTEM = (
    f"You are a coding agent at {WORKDIR}. Environment: {ENVIRONMENT_PROMPT}. "
    "Use tools to solve tasks. Act, don't explain."
)

TOOLS = [
    {"name": "bash", "description": "Run a shell command.",
     "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
    {"name": "read_file", "description": "Read file contents.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["path"]}},
    {"name": "write_file", "description": "Write content to a file.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}},
    {"name": "edit_file", "description": "Replace exact text in a file once.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "old_text": {"type": "string"}, "new_text": {"type": "string"}}, "required": ["path", "old_text", "new_text"]}},
    {"name": "glob", "description": "Find files matching a glob pattern; ** matches recursively.",
     "input_schema": {"type": "object", "properties": {"pattern": {"type": "string"}}, "required": ["pattern"]}},
]


def run_bash(command: str) -> str:
    if any(d in command for d in ["rm -rf /", "sudo", "shutdown", "reboot", "> /dev/"]):
        return "Error: Dangerous command blocked"
    try:
        r = subprocess.run(command, shell=True, capture_output=True, text=True, errors="replace", timeout=120)
        out = (r.stdout + r.stderr).strip()
        return out[:50000] if out else "(no output)"
    except subprocess.TimeoutExpired:
        return "Error: Timeout (120s)"
    except OSError as e:
        return f"Error: {e}"


def safe_path(p: str) -> Path:
    path = (WORKDIR / p).resolve()
    if not path.is_relative_to(WORKDIR):
        raise ValueError(f"Path escapes workspace: {p}")
    return path


def run_read(path: str, limit: int | None = None) -> str:
    try:
        lines = safe_path(path).read_text(encoding="utf-8").splitlines()
        if limit and limit < len(lines):
            lines = lines[:limit] + [f"... ({len(lines) - limit} more lines)"]
        return "\n".join(lines)
    except Exception as e:
        return f"Error: {e}"


def run_write(path: str, content: str) -> str:
    try:
        file_path = safe_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} bytes to {path}"
    except Exception as e:
        return f"Error: {e}"


def run_edit(path: str, old_text: str, new_text: str) -> str:
    try:
        file_path = safe_path(path)
        text = file_path.read_text(encoding="utf-8")
        if old_text not in text:
            return f"Error: text not found in {path}"
        file_path.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
        return f"Edited {path}"
    except Exception as e:
        return f"Error: {e}"


def run_glob(pattern: str) -> str:
    import glob as g
    try:
        matches = sorted({
            match for match in g.glob(
                pattern, root_dir=WORKDIR, recursive=True)
            if (WORKDIR / match).resolve().is_relative_to(WORKDIR)
        })
        shown = matches[:200]
        if len(matches) > 200:
            shown.append("... (more matches omitted; narrow the pattern)")
        return "\n".join(shown) if shown else "(no matches)"
    except Exception as e:
        return f"Error: {e}"



TOOL_HANDLERS = {"bash": run_bash, "read_file": run_read, "write_file": run_write, "edit_file": run_edit, "glob": run_glob,}


def separator():
    return f"{DIM}{'─' * min(shutil.get_terminal_size().columns, 80)}{RESET}"


def agent_loop(messages: list):
    for _ in range(MAX_TURNS):
        response = client.messages.create(model=MODEL, system=SYSTEM, messages=messages, tools=TOOLS, max_tokens=8000)
        messages.append({"role": "assistant", "content": response.content})

        results = []
        for block in response.content:
            if block.type == "text":
                console.print("\n[cyan]⏺[/cyan] ", end="")
                console.print(Markdown(block.text))
            
            if block.type == "tool_use":
                tool_name, tool_args = block.name, block.input or {}
                arg_preview = str(next(iter(tool_args.values()), ""))[:50]
                print(f"\n{GREEN}⏺ {tool_name.capitalize()}{RESET}({DIM}{arg_preview}{RESET})")

                handler = TOOL_HANDLERS.get(tool_name)
                # Report failures back to the model as tool results so it can self-correct instead of crashing the loop.
                try:
                    output = handler(**tool_args) if handler else f"Error: Unknown tool {tool_name}"
                except Exception as e:
                    error_detail = f"{type(e).__name__}: {str(e)}"
                    error_trace = traceback.format_exc()
                    output = f"Error: Tool execution failed: {error_detail}\n\nTraceback:\n{error_trace}"

                result_lines = output.split("\n")
                preview = result_lines[0][:60]
                if len(result_lines) > 1:
                    preview += f" ... +{len(result_lines) - 1} lines"
                elif len(result_lines[0]) > 60:
                    preview += "..."
                print(f"  {DIM}⎿  {preview}{RESET}")
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})

        if not results:
            return

        messages.append({"role": "user", "content": results})

    print(f"{YELLOW}Warning: Reached max turns ({MAX_TURNS}), stopping.{RESET}")


if __name__ == "__main__":
    print(f"{BOLD}dotcode{RESET} | {DIM}{MODEL} | {WORKDIR}{RESET}\n")

    history = []
    while True:
        try:
            print(separator())
            query = input(f"\001{BOLD}{BLUE}\002❯\001{RESET}\002 ").strip()
            print(separator())
        except (EOFError, KeyboardInterrupt):
            break
        except Exception as err:
            print(f"{RED}⏺ Error: {err}{RESET}")
            continue
        if not query:
            continue
        if query.lower() in ("q", "exit"):
            break
        if query.lower() == "/c":
            history.clear()
            print(f"{GREEN}⏺ Cleared conversation{RESET}")
            continue
        history.append({"role": "user", "content": query})
        agent_loop(history)
        print()