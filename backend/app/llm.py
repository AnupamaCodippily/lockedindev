"""Model-provider layer. Bring-your-own-key.

Currently targets Claude via the official Anthropic SDK. The provider is chosen
in Settings, so this stays a thin seam we can extend to other providers later.
"""
from __future__ import annotations

import json
import re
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
    the_model = model or settings_store.model_for("agents")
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


def _client():
    cfg = settings_store.load()
    if cfg.get("provider", "claude") != "claude":
        raise LLMError(f"Provider '{cfg.get('provider')}' is not supported yet.")
    api_key = cfg.get("api_key") or ""
    if not api_key:
        raise LLMError("No API key configured. Add one in Settings.")
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover
        raise LLMError("The 'anthropic' package is not installed.") from exc
    return anthropic.Anthropic(api_key=api_key), cfg, anthropic


def _extract_json_array(text: str) -> list:
    # Tolerate ```json fences or surrounding prose.
    fenced = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    raw = fenced.group(1) if fenced else None
    if raw is None:
        start, end = text.find("["), text.rfind("]")
        raw = text[start : end + 1] if start != -1 and end > start else "[]"
    try:
        data = json.loads(raw)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def _extract_json_object(text: str) -> dict:
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    raw = fenced.group(1) if fenced else None
    if raw is None:
        start, end = text.find("{"), text.rfind("}")
        raw = text[start : end + 1] if start != -1 and end > start else "{}"
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def generate(prompt: str, *, system: str = "", model: str | None = None) -> str:
    """One-shot text generation with an explicit model (used by jobs)."""
    return chat(
        [{"role": "user", "content": prompt}],
        model=model or settings_store.model_for("summaries"),
        system_override=system,
    )


def web_search_news(
    technology: str,
    *,
    prefer: list[str] | None = None,
    avoid: list[str] | None = None,
    limit: int = 8,
) -> list[dict]:
    """Scrape the web for recent news on a technology.

    Returns a list of {title, url, source, published, preview?}. Relays real
    headlines/links only — no generated summaries (to save tokens).
    """
    client, cfg, anthropic = _client()

    prefs = ""
    if prefer:
        prefs += f"\nPrefer sources similar to: {', '.join(sorted(set(prefer)))}."
    if avoid:
        prefs += f"\nDeprioritize sources similar to: {', '.join(sorted(set(avoid)))}."

    prompt = (
        f'Search the web for the most recent news, releases, blog posts, and '
        f'postmortems/incident write-ups about "{technology}" (developer/tech focus). '
        f"Return ONLY a JSON array, most recent first, at most {limit} items. Each item: "
        '{"title": str, "url": str, "source": str (site or domain), '
        '"published": str (approx date or ""), "preview": str (optional short factual '
        "snippet/subtitle from the source, max 140 chars)}. "
        "Do NOT write your own summaries or commentary — relay real headlines and links only."
        + prefs
    )

    messages = [{"role": "user", "content": prompt}]
    tools = [{"type": "web_search_20260209", "name": "web_search"}]

    for _ in range(4):
        try:
            resp = client.messages.create(
                model=settings_store.model_for("search"),
                max_tokens=2000,
                messages=messages,
                tools=tools,
            )
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Search error ({exc.status_code}): {exc.message}") from exc
        except anthropic.APIError as exc:
            raise LLMError(f"Search error: {exc}") from exc

        if resp.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": resp.content})
            continue

        text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
        items = _extract_json_array(text)
        out: list[dict] = []
        seen: set[str] = set()
        for it in items:
            if not isinstance(it, dict):
                continue
            url = str(it.get("url", "")).strip()
            title = str(it.get("title", "")).strip()
            if not url or not title or url in seen:
                continue
            seen.add(url)
            out.append(
                {
                    "title": title[:300],
                    "url": url,
                    "source": str(it.get("source", "")).strip()[:120],
                    "published": str(it.get("published", "")).strip()[:60],
                    "preview": str(it.get("preview", "")).strip()[:200],
                }
            )
            if len(out) >= limit:
                break
        return out

    raise LLMError("Web search did not complete.")
