"""Model-provider layer. Bring-your-own-key.

Currently targets Claude via the official Anthropic SDK. The provider is chosen
in Settings, so this stays a thin seam we can extend to other providers later.
"""
from __future__ import annotations

from typing import Callable

from . import settings_store

# A tool executor takes (tool_name, input_dict) and returns a string result.
ToolExecutor = Callable[[str, dict], str]

_MAX_TOOL_ITERATIONS = 6


class LLMError(RuntimeError):
    pass


def chat(
    messages: list[dict],
    *,
    model: str | None = None,
    system_override: str | None = None,
    extra_system: str | None = None,
    tools: list[dict] | None = None,
    tool_executor: ToolExecutor | None = None,
) -> str:
    """Run a chat turn (with optional tool use) and return the reply text.

    `messages`        list of {"role": "user"|"assistant", "content": str}.
    `system_override` base persona; falls back to the settings system prompt.
    `extra_system`    appended context (goals, current date, ...).
    `tools`           Anthropic tool schemas the model may call.
    `tool_executor`   callback that actually runs a tool call.
    """
    cfg = settings_store.load()
    provider = cfg.get("provider", "claude")

    if provider != "claude":
        raise LLMError(f"Provider '{provider}' is not supported yet.")

    api_key = cfg.get("api_key") or ""
    if not api_key:
        raise LLMError("No API key configured. Add one in Settings.")

    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover
        raise LLMError("The 'anthropic' package is not installed.") from exc

    client = anthropic.Anthropic(api_key=api_key)

    base = system_override if system_override is not None else cfg.get("system_prompt", "")
    system = base or ""
    if extra_system:
        system = f"{system}\n\n{extra_system}".strip()

    # Working message list — grows as we loop through tool calls.
    convo: list[dict] = [
        {"role": m["role"], "content": m["content"]} for m in messages
    ]
    the_model = model or cfg.get("model", "claude-opus-4-8")
    max_tokens = int(cfg.get("max_tokens", 4096))

    for _ in range(_MAX_TOOL_ITERATIONS):
        try:
            resp = client.messages.create(
                model=the_model,
                max_tokens=max_tokens,
                system=system or None,
                messages=convo,
                tools=tools or [],
            )
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Provider error ({exc.status_code}): {exc.message}") from exc
        except anthropic.APIError as exc:
            raise LLMError(f"Provider error: {exc}") from exc

        if resp.stop_reason != "tool_use" or not tool_executor:
            return "".join(
                b.text for b in resp.content if getattr(b, "type", None) == "text"
            )

        # Echo the assistant turn (with its tool_use blocks) back, then run tools.
        convo.append({"role": "assistant", "content": resp.content})
        results = []
        for block in resp.content:
            if getattr(block, "type", None) != "tool_use":
                continue
            try:
                out = tool_executor(block.name, dict(block.input))
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": out}
                )
            except Exception as exc:  # surface tool failures to the model
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": f"Error: {exc}",
                        "is_error": True,
                    }
                )
        convo.append({"role": "user", "content": results})

    raise LLMError("Tool loop exceeded its step limit.")
