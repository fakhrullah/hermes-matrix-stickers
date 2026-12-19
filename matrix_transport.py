"""Matrix transport for the sticker plugin.

Sends a native MSC2545 ``m.sticker`` event through the live Matrix gateway adapter, so it uses
the same mautrix client and E2EE (Olm/Megolm) session as the rest of Hermes. It never sends an
``m.image`` / ``m.file`` room message.

This requires ``plugins.isolation: in_process`` (the Hermes default): the plugin needs the live
gateway runner and its Matrix adapter in the same process.
"""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("matrix_stickers.transport")


class MatrixTransportError(Exception):
    """A Matrix transport failure with a user/model-readable reason."""


def _read_secret(name: str) -> str:
    try:
        from agent.secret_scope import get_secret  # type: ignore

        return str(get_secret(name, "") or "")
    except Exception:
        return os.environ.get(name, "")


def matrix_configured() -> bool:
    """True when this Hermes profile has Matrix connection settings (the live gateway adapter
    supplies the actual client and token)."""
    return bool(_read_secret("MATRIX_ACCESS_TOKEN").strip() and _read_secret("MATRIX_HOMESERVER").strip())


def scrub_secret(text: str) -> str:
    """Keep the access token out of any error or log text leaving the plugin."""
    token = _read_secret("MATRIX_ACCESS_TOKEN").strip()
    return text.replace(token, "<token>") if token else text


def _profile_candidates(ctx: Any = None) -> list[str]:
    candidates: list[str] = []
    seen: set[str] = set()

    def add(value: Any) -> None:
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            candidates.append(text)

    if ctx is not None:
        try:
            add(ctx.profile_name)
        except Exception:
            pass
    try:
        from gateway.session_context import get_session_env  # type: ignore

        add(get_session_env("HERMES_SESSION_PROFILE", ""))
    except Exception:
        pass
    try:
        from hermes_constants import get_hermes_home  # type: ignore

        home = Path(get_hermes_home())
        if home.parent.name == "profiles":
            add(home.name)
    except Exception:
        pass
    add("default")
    return candidates


def resolve_live_adapter(ctx: Any = None, chat_id: str = "", thread_id: str = ""):
    """Return ``(runner, adapter, error)`` for this profile's live Matrix adapter."""
    if os.environ.get("HERMES_PLUGIN_HOST_PROCESS") == "1":
        return None, None, ("matrix-stickers needs the live Matrix adapter in the Hermes gateway process; "
                            "set plugins.isolation: in_process (the default)")
    try:
        from gateway.run import _gateway_runner_ref  # type: ignore
    except Exception as exc:
        return None, None, f"cannot import gateway runner: {exc}"
    runner = _gateway_runner_ref()
    if runner is None:
        return None, None, "no live Hermes gateway process is running"
    try:
        from gateway.config import Platform  # type: ignore

        platform = Platform.MATRIX
    except Exception as exc:
        return None, None, f"Matrix platform unavailable: {exc}"
    resolver = getattr(runner, "_authorization_adapter", None)
    adapter = None
    if callable(resolver):
        for profile in _profile_candidates(ctx):
            try:
                adapter = resolver(platform, profile)
            except Exception:
                adapter = None
            if adapter is not None:
                break
    if adapter is None:
        try:
            adapter = getattr(runner, "adapters", {}).get(platform)
        except Exception:
            adapter = None
    if adapter is None:
        return runner, None, "no live Matrix adapter is registered for this profile"
    return runner, adapter, ""


def _adapter_loop(runner: Any, adapter: Any):
    loop = getattr(runner, "_gateway_loop", None)
    if loop is not None and loop.is_running():
        return loop
    task = getattr(adapter, "_sync_task", None)
    if task is not None and not task.done():
        return task.get_loop()
    return None


def _image_size(data: bytes) -> tuple[int | None, int | None]:
    """Best-effort width/height for PNG, JPEG and WebP; (None, None) when unknown."""
    try:
        if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            chunk = data[12:16]
            if chunk == b"VP8X" and len(data) >= 30:
                w = 1 + int.from_bytes(data[24:27], "little")
                h = 1 + int.from_bytes(data[27:30], "little")
                return w, h
            if chunk == b"VP8 " and len(data) >= 30:
                w = int.from_bytes(data[26:28], "little") & 0x3FFF
                h = int.from_bytes(data[28:30], "little") & 0x3FFF
                return w, h
            if chunk == b"VP8L" and len(data) >= 25:
                bits = int.from_bytes(data[21:25], "little")
                w = (bits & 0x3FFF) + 1
                h = ((bits >> 14) & 0x3FFF) + 1
                return w, h
        if len(data) >= 4 and data[:2] == b"\xff\xd8":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                i += 2
                if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                    continue
                if i + 2 > len(data):
                    break
                length = int.from_bytes(data[i:i + 2], "big")
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    if i + 7 <= len(data):
                        h = int.from_bytes(data[i + 3:i + 5], "big")
                        w = int.from_bytes(data[i + 5:i + 7], "big")
                        return w, h
                    break
                i += max(0, length)
    except Exception:
        pass
    return None, None


async def send_sticker_on_adapter(adapter: Any, *, room_id: str, file_path: str, body: str = "",
                                  reply_to: str | None = None, thread_id: str | None = None) -> str:
    """Upload *file_path* and send a Matrix MSC2545 ``m.sticker`` event in *room_id*.

    Returns the event id. Raises on any failure.
    """
    client = getattr(adapter, "_client", None)
    if client is None:
        raise MatrixTransportError("the Matrix adapter is not connected")
    path = Path(file_path).expanduser()
    if not path.is_file():
        raise MatrixTransportError(f"sticker file not found: {path.name}")
    data = path.read_bytes()
    if not data:
        raise MatrixTransportError(f"sticker file is empty: {path.name}")
    content_type = mimetypes.guess_type(path.name)[0] or "image/png"
    if not content_type.startswith("image/"):
        raise MatrixTransportError(f"not an image file: {path.name}")

    encrypted_file = None
    upload_data = data
    try:
        needs_encrypted = bool(await adapter._room_needs_encrypted_upload(room_id))
    except Exception as exc:
        raise MatrixTransportError(f"could not determine room encryption: {exc}") from exc
    if needs_encrypted:
        try:
            from mautrix.crypto.attachments import encrypt_attachment  # type: ignore

            upload_data, encrypted_file = encrypt_attachment(data)
        except Exception as exc:
            raise MatrixTransportError(f"attachment encryption failed: {exc}") from exc

    try:
        mxc_url = await asyncio.wait_for(
            client.upload_media(upload_data, mime_type=content_type, filename=path.name, size=len(upload_data)),
            timeout=45)
    except Exception as exc:
        raise MatrixTransportError(f"media upload failed: {type(exc).__name__}: {exc}") from exc

    info: dict[str, Any] = {"mimetype": content_type, "size": len(data)}
    width, height = _image_size(data)
    if width and height:
        info["w"] = width
        info["h"] = height
    content: dict[str, Any] = {"body": body or path.stem, "info": info}
    if encrypted_file is not None:
        content["file"] = {**encrypted_file.serialize(), "url": str(mxc_url)}
    else:
        content["url"] = str(mxc_url)

    if reply_to:
        content["m.relates_to"] = {"m.in_reply_to": {"event_id": str(reply_to)}}
    if thread_id:
        relates_to = content.get("m.relates_to", {})
        relates_to["rel_type"] = "m.thread"
        relates_to["event_id"] = str(thread_id)
        relates_to["is_falling_back"] = True
        relates_to.setdefault("m.in_reply_to", {"event_id": str(reply_to or thread_id)})
        content["m.relates_to"] = relates_to

    try:
        from mautrix.types import EventType, RoomID  # type: ignore
    except Exception as exc:
        raise MatrixTransportError(f"mautrix is not available in this Hermes: {exc}") from exc

    try:
        # EncryptingAPI (mautrix.Client) encrypts this event with inner type m.sticker when the
        # room is encrypted and crypto is enabled; otherwise it is sent as plain m.sticker.
        event_id = await asyncio.wait_for(
            client.send_message_event(RoomID(room_id), EventType.STICKER, content), timeout=45)
    except Exception as exc:
        raise MatrixTransportError(f"m.sticker event send failed: {type(exc).__name__}: {exc}") from exc
    return str(event_id)


def send_sticker_via_gateway(ctx: Any = None, *, room_id: str, file_path: str, body: str = "",
                             reply_to: str | None = None, thread_id: str | None = None,
                             timeout: float = 60.0) -> str:
    """Sync entry point for tool handlers: dispatch the sticker send on the gateway event loop."""
    runner, adapter, error = resolve_live_adapter(ctx, room_id, thread_id or "")
    if adapter is None:
        raise MatrixTransportError(error or "no live Matrix adapter")
    loop = _adapter_loop(runner, adapter)
    if loop is None:
        raise MatrixTransportError("the live Matrix adapter's event loop is not running")
    coro = send_sticker_on_adapter(adapter, room_id=room_id, file_path=file_path, body=body,
                                   reply_to=reply_to, thread_id=thread_id)
    try:
        future = asyncio.run_coroutine_threadsafe(coro, loop)
    except Exception as exc:
        if asyncio.iscoroutine(coro):
            coro.close()
        logger.debug("matrix-stickers: failed to schedule send on gateway loop: %s", exc)
        raise MatrixTransportError("could not schedule the sticker send on the gateway event loop") from exc
    try:
        return future.result(timeout=timeout)
    except Exception as exc:
        if isinstance(exc, MatrixTransportError):
            raise MatrixTransportError(scrub_secret(str(exc))) from exc
        if type(exc).__name__ == "TimeoutError" or exc.__class__.__name__ == "TimeoutError":
            raise MatrixTransportError("timed out waiting for the Matrix sticker send") from exc
        raise MatrixTransportError(scrub_secret(f"{type(exc).__name__}: {exc}")) from exc
