"""Claude via the local Claude Code CLI (`claude -p`) — runs on your Claude plan, no API key."""
import json, re, shutil, subprocess
from pathlib import Path

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def ask(prompt: str, timeout: int = 600) -> str:
    if not shutil.which("claude"):
        raise SystemExit("`claude` CLI not found. Install: npm i -g @anthropic-ai/claude-code && claude (log in once)")
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "json"], capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(r.stderr or r.stdout)
    return json.loads(r.stdout)["result"]


def ask_json(prompt: str, retries: int = 2):
    """Ask for JSON; tolerate ```fences``` and retry with the parse error if it's malformed."""
    err = ""
    for _ in range(retries + 1):
        txt = ask(prompt + (f"\n\nYour previous reply was not valid JSON ({err}). Reply with ONLY the JSON." if err else ""))
        m = re.search(r"```(?:json)?\s*(.*?)```", txt, re.S)
        raw = (m.group(1) if m else txt).strip()
        raw = raw[min([i for i in (raw.find("{"), raw.find("[")) if i >= 0], default=0):]
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            err = str(e)
    raise RuntimeError(f"LLM did not return JSON: {err}")


def render_prompt(name: str, **vars) -> str:
    text = (PROMPTS / f"{name}.md").read_text()
    for k, v in vars.items():
        text = text.replace("{{" + k + "}}", v if isinstance(v, str) else json.dumps(v, indent=1))
    return text
