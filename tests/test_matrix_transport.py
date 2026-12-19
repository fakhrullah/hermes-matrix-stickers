"""Offline tests for native Matrix sticker transport."""

from __future__ import annotations

import asyncio
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matrix_transport as mt  # noqa: E402

ROOM = "!room:example.org"
ROOT_EVENT = "$root"
MESSAGE = "$msg1"


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_encryption_lookup_failure_prevents_upload(self):
        class FakeClient:
            async def upload_media(self, *args, **kwargs):
                raise AssertionError("unexpected upload")

        class FakeAdapter:
            _client = FakeClient()

            async def _room_needs_encrypted_upload(self, room_id):
                raise RuntimeError("room state unavailable")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sticker.png"
            path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)
            with self.assertRaisesRegex(mt.MatrixTransportError, "could not determine room encryption"):
                await mt.send_sticker_on_adapter(FakeAdapter(), room_id=ROOM, file_path=str(path))

    def test_send_sticker_on_adapter_sends_m_sticker_not_m_image(self):
        # fake mautrix types + client to verify event type and content shape
        calls = []

        class FakeClient:
            async def upload_media(self, data, **kwargs):
                calls.append(("upload", len(data), kwargs))
                return "mxc://example.org/abc"

            async def send_message_event(self, room_id, event_type, content):
                calls.append(("send", str(room_id), str(event_type), content))
                return "$sent1"

        class FakeAdapter:
            _client = FakeClient()

            async def _room_needs_encrypted_upload(self, room_id):
                return False

        fake_types = types.ModuleType("mautrix.types")
        fake_types.EventType = types.SimpleNamespace(STICKER="m.sticker")
        fake_types.RoomID = str
        fake_crypto = types.ModuleType("mautrix.crypto.attachments")
        fake_crypto.encrypt_attachment = lambda data: (data, types.SimpleNamespace(serialize=lambda: {"key": "k"}))
        fake_root = types.ModuleType("mautrix")
        fake_pkg = types.ModuleType("mautrix.crypto")
        old = {k: sys.modules.get(k) for k in (
            "mautrix", "mautrix.types", "mautrix.crypto", "mautrix.crypto.attachments")}
        sys.modules.update({"mautrix": fake_root, "mautrix.types": fake_types,
                            "mautrix.crypto": fake_pkg, "mautrix.crypto.attachments": fake_crypto})
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                f.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8 + (512).to_bytes(4, "big") * 2 + b"0" * 32)
                path = f.name
            try:
                event_id = asyncio.run(mt.send_sticker_on_adapter(
                    FakeAdapter(), room_id=ROOM, file_path=path, body="Good Job",
                    reply_to=MESSAGE, thread_id=ROOT_EVENT))
            finally:
                Path(path).unlink(missing_ok=True)
            self.assertEqual(event_id, "$sent1")
            uploads = [c for c in calls if c[0] == "upload"]
            sends = [c for c in calls if c[0] == "send"]
            self.assertEqual(len(uploads), 1)
            self.assertEqual(len(sends), 1)
            _, room, event_type, content = sends[0]
            self.assertEqual(room, ROOM)
            self.assertEqual(event_type, "m.sticker")
            self.assertNotEqual(event_type, "m.image")
            self.assertEqual(content["body"], "Good Job")
            self.assertEqual(content["url"], "mxc://example.org/abc")
            self.assertEqual(content["info"]["w"], 512)
            self.assertEqual(content["info"]["h"], 512)
            self.assertEqual(content["m.relates_to"]["m.in_reply_to"]["event_id"], MESSAGE)
            self.assertEqual(content["m.relates_to"]["event_id"], ROOT_EVENT)
            self.assertEqual(content["m.relates_to"]["rel_type"], "m.thread")
        finally:
            for k, v in old.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v

    def test_encrypted_room_encrypts_attachment_and_uses_file_object(self):
        calls = []

        class FakeClient:
            async def upload_media(self, data, **kwargs):
                return "mxc://example.org/enc"

            async def send_message_event(self, room_id, event_type, content):
                calls.append((str(event_type), content))
                return "$enc1"

        class FakeAdapter:
            _client = FakeClient()

            async def _room_needs_encrypted_upload(self, room_id):
                return True

        fake_types = types.ModuleType("mautrix.types")
        fake_types.EventType = types.SimpleNamespace(STICKER="m.sticker")
        fake_types.RoomID = str
        fake_crypto = types.ModuleType("mautrix.crypto.attachments")
        fake_crypto.encrypt_attachment = lambda data: (b"ciphertext", types.SimpleNamespace(
            serialize=lambda: {"key": "k", "iv": "iv", "hashes": {"sha256": "h"}, "v": "v2"}))
        fake_root = types.ModuleType("mautrix")
        fake_pkg = types.ModuleType("mautrix.crypto")
        old = {k: sys.modules.get(k) for k in (
            "mautrix", "mautrix.types", "mautrix.crypto", "mautrix.crypto.attachments")}
        sys.modules.update({"mautrix": fake_root, "mautrix.types": fake_types,
                            "mautrix.crypto": fake_pkg, "mautrix.crypto.attachments": fake_crypto})
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                f.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)
                path = f.name
            try:
                asyncio.run(mt.send_sticker_on_adapter(FakeAdapter(), room_id=ROOM, file_path=path))
            finally:
                Path(path).unlink(missing_ok=True)
            self.assertEqual(len(calls), 1)
            event_type, content = calls[0]
            self.assertEqual(event_type, "m.sticker")
            self.assertIn("file", content)
            self.assertEqual(content["file"]["url"], "mxc://example.org/enc")
            self.assertIn("key", content["file"])
        finally:
            for k, v in old.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v


if __name__ == "__main__":
    unittest.main(verbosity=2)
