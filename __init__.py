"""matrix-stickers: let Hermes answer with native Matrix sticker events (MSC2545).

Adapted for Matrix from churnast/hermes-telegram-stickers (MIT). Registers four tools
(matrix_sticker_find, matrix_sticker_send, matrix_sticker_mute, matrix_sticker_settings), one
slash command (/stickers), a pre_llm_call hint hook, and a sticker-etiquette skill. Stickers are
local PNG/WebP assets; matrix_sticker_send uploads one and sends an ``m.sticker`` event (never
m.image/m.file) through the live Matrix gateway adapter, so it shares Hermes' Matrix connection
and E2EE session.
"""

from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path

from . import schemas
from .matrix_transport import MatrixTransportError, matrix_configured, scrub_secret, send_sticker_via_gateway
from .stickers import StickerError, StickerService

_service = None


def _json(data) -> str:
    return json.dumps(data, ensure_ascii=False)


def _scrub(text: str) -> str:
    return scrub_secret(text)


def _handle_find(args, **kwargs) -> str:
    service = _live_service()
    if service is None:
        return _json({"error": "matrix-stickers service is not loaded"})
    try:
        return _json(service.find(args or {}))
    except StickerError as exc:
        return _json({"error": _scrub(str(exc))})
    except Exception as exc:
        return _json({"error": _scrub(f"matrix_sticker_find failed: {type(exc).__name__}: {exc}")})


def _handle_send(args, **kwargs) -> str:
    service = _live_service()
    if service is None:
        return _json({"error": "matrix-stickers service is not loaded"})
    try:
        return _json(service.send(args or {}))
    except (StickerError, MatrixTransportError) as exc:
        return _json({"error": _scrub(str(exc))})
    except Exception as exc:
        return _json({"error": _scrub(f"matrix_sticker_send failed: {type(exc).__name__}: {exc}")})


def _handle_mute(args, **kwargs) -> str:
    service = _live_service()
    if service is None:
        return _json({"error": "matrix-stickers service is not loaded"})
    try:
        return _json(service.mute_current_chat())
    except StickerError as exc:
        return _json({"error": _scrub(str(exc))})
    except Exception as exc:
        return _json({"error": _scrub(f"matrix_sticker_mute failed: {type(exc).__name__}: {exc}")})


def _handle_settings(args, **kwargs) -> str:
    service = _live_service()
    if service is None:
        return _json({"error": "matrix-stickers service is not loaded"})
    try:
        return _json(service.settings(args or {}))
    except StickerError as exc:
        return _json({"error": _scrub(str(exc))})
    except Exception as exc:
        return _json({"error": _scrub(f"matrix_sticker_settings failed: {type(exc).__name__}: {exc}")})


def _run_stickers_command(raw_args: str) -> str:
    service = _live_service()
    if service is None:
        return "Stickers: plugin is not loaded"
    try:
        return _scrub(service.command(raw_args))
    except StickerError as exc:
        return _scrub(f"Stickers: {exc}")
    except Exception as exc:
        return _scrub(f"Stickers: /stickers failed: {type(exc).__name__}: {exc}")


def _stickers_command(raw_args: str = "") -> str:
    return _run_stickers_command(raw_args)


def _live_service():
    module = sys.modules.get(__name__)
    return getattr(module, "_service", None) if module is not None else None


def _on_pre_llm_call(platform="", sender_id="", user_message="", **kwargs):
    service = _live_service()
    if service is None or str(platform or "").strip().lower() != "matrix":
        return None
    try:
        hint = service.turn_hint(platform, sender_id, user_message)
    except Exception:
        hint = ""
    return {"context": hint} if isinstance(hint, str) and hint else None


def register(ctx) -> None:
    global _service

    def _send(ctx=ctx, **kwargs):
        try:
            return send_sticker_via_gateway(ctx, **kwargs)
        except MatrixTransportError as exc:
            raise StickerError(str(exc)) from exc

    _service = StickerService(get_config=ctx.get_config, sender=_send)
    tools = (
        (schemas.FIND, _handle_find, "🗂"),
        (schemas.SEND, _handle_send, "🐾"),
        (schemas.MUTE, _handle_mute, "🔕"),
        (schemas.SETTINGS, _handle_settings, "⚙"),
    )
    for schema, handler, emoji in tools:
        ctx.register_tool(
            name=schema["name"], toolset="matrix_stickers", schema=schema, handler=handler,
            check_fn=matrix_configured, requires_env=["MATRIX_ACCESS_TOKEN", "MATRIX_HOMESERVER"],
            emoji=emoji, default_platforms=("matrix",),
        )
    ctx.register_command(
        "stickers", _stickers_command,
        description="Matrix sticker packs: status, sync, off/on (here or by room id), ban/unban, describe",
        args_hint="[sync | off [room id] | on [room id] | ban <id> | unban <id> | describe]",
    )
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    skill = Path(__file__).parent / "skills" / "sticker-etiquette" / "SKILL.md"
    if skill.exists():
        with contextlib.suppress(Exception):
            ctx.register_skill("sticker-etiquette", skill,
                               description="When a Matrix sticker fits a conversation and when it does not.")
