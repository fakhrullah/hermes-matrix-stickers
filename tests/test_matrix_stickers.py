"""Offline tests for the matrix-stickers plugin (stdlib unittest, no network)."""

from __future__ import annotations

import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import stickers as st  # noqa: E402

ROOM = "!room:example.org"
ROOT_EVENT = "$root"
MESSAGE = "$msg1"


class FakeSender:
    def __init__(self, fail=None):
        self.calls = []
        self.fail = fail

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise self.fail
        return f"$event{len(self.calls)}"


def make_service(tmp: str, sender=None, session=None, clock=None, config=None, rng=None):
    cfg = {"packs": ["reactions"], "turn_hint": True, "cooldown_seconds": 20,
           "min_messages_between": 6, "allow_other_chats": False}
    cfg.update(config or {})
    sess = {"platform": "matrix", "chat_id": ROOM, "thread_id": ROOT_EVENT,
            "message_id": MESSAGE, "chat_type": "dm"}
    sess.update(session or {})
    return st.StickerService(
        get_config=lambda key, default=None: cfg.get(key, default),
        sender=sender or FakeSender(),
        data_dir=lambda: Path(tmp),
        clock=clock or (lambda: 1000.0),
        rng=rng or random.Random(1),
        session=lambda: sess,
    )


class PackTests(unittest.TestCase):
    def test_bundled_reactions_pack_has_ten_stickers(self):
        catalog, descriptions, skipped = st.load_catalog(["reactions"])
        self.assertEqual(skipped, {})
        self.assertEqual(catalog["pack_list"], ["harimau-malaya"])
        pack = catalog["packs"]["harimau-malaya"]
        self.assertEqual(pack["title"], "Harimau Malaya — Reaction Stickers")
        self.assertEqual(len(pack["stickers"]), 10)
        self.assertEqual(len(descriptions), 10)
        for s in pack["stickers"]:
            p = Path(s["path"])
            self.assertTrue(p.is_file(), p)
            self.assertGreater(p.stat().st_size, 10_000)
            self.assertEqual(s["emoji"], s["emoji"].strip())
            self.assertTrue(s["description"])

    def test_find_lists_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = make_service(tmp)
            out = service.find({})
            self.assertEqual(out["total_packs"], 1)
            self.assertEqual(out["packs"][0]["pack"], "harimau-malaya")
            self.assertEqual(out["packs"][0]["count"], 10)

    def test_find_by_word_and_emoji(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = make_service(tmp)
            out = service.find({"query": "laughing hard"})
            self.assertEqual(out["stickers"][0]["id"], "harimau-malaya:4")
            out = service.find({"emoji": "👍"})
            self.assertEqual(out["stickers"][0]["id"], "harimau-malaya:2")
            out = service.find({"query": "good job"})
            self.assertEqual(out["stickers"][0]["id"], "harimau-malaya:2")
            out = service.find({"emoji": "😞"})  # nearest feeling to disappointed
            self.assertEqual(out["stickers"][0]["id"], "harimau-malaya:5")
            self.assertIn("nearest", out.get("hint", ""))


class SendTests(unittest.TestCase):
    def test_custom_pack_path_supports_search_send_and_ban(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / "local-pack"
            pack.mkdir()
            (pack / "coffee.png").write_bytes(b"image")
            (pack / "index.json").write_text(json.dumps({
                "pack": "coffee-reactions", "stickers": [{
                    "file": "coffee.png", "uid": "custom-coffee", "emoji": "☕", "title": "Coffee break",
                }],
            }), encoding="utf-8")
            service = make_service(tmp, config={"packs": [str(pack)], "cooldown_seconds": 0,
                                                "min_messages_between": 0})
            self.assertEqual(service.find({"query": "coffee"})["stickers"][0]["id"], "coffee-reactions:1")
            self.assertEqual(service.send({"sticker": "☕"})["sticker"], "coffee-reactions:1")
            service.settings({"action": "ban", "sticker": "coffee-reactions:1"})
            self.assertEqual(service.find({"query": "coffee"})["stickers"], [])
            with self.assertRaises(st.StickerError):
                service.send({"sticker": "coffee-reactions:1"})

    def test_send_uses_native_sticker_transport_and_reply_thread(self):
        with tempfile.TemporaryDirectory() as tmp:
            sender = FakeSender()
            service = make_service(tmp, sender=sender)
            out = service.send({"sticker": "laughing hard"})
            self.assertTrue(out["success"])
            self.assertEqual(out["event_type"], "m.sticker")
            self.assertEqual(out["sticker"], "harimau-malaya:4")
            self.assertEqual(out["event_id"], "$event1")
            self.assertEqual(out["replied_to"], MESSAGE)
            self.assertEqual(len(sender.calls), 1)
            call = sender.calls[0]
            self.assertEqual(call["room_id"], ROOM)
            self.assertEqual(call["reply_to"], MESSAGE)
            self.assertEqual(call["thread_id"], ROOT_EVENT)
            self.assertTrue(call["file_path"].endswith("laughing-hard.webp"))

    def test_cooldown_blocks_second_sticker(self):
        now = [1000.0]
        with tempfile.TemporaryDirectory() as tmp:
            sender = FakeSender()
            service = make_service(tmp, sender=sender, clock=lambda: now[0])
            service.send({"sticker": "facepalm"})
            with self.assertRaises(st.StickerError) as ctx:
                service.send({"sticker": "approved"})
            self.assertIn("Wait", str(ctx.exception))
            self.assertEqual(len(sender.calls), 1)
            now[0] += 21
            service.send({"sticker": "approved"})
            self.assertEqual(len(sender.calls), 2)

    def test_recent_picks_are_avoided(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = make_service(tmp, sender=FakeSender(), rng=random.Random(0),
                                   config={"cooldown_seconds": 0, "min_messages_between": 0})
            # All ten stickers match "tiger", so successive picks should stay fresh.
            seen = [service.send({"sticker": "tiger"})["sticker"] for _ in range(4)]
            self.assertEqual(len(set(seen)), 4)

    def test_mute_and_unmute_via_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            sender = FakeSender()
            service = make_service(tmp, sender=sender, config={"cooldown_seconds": 0,
                                                               "min_messages_between": 0})
            self.assertTrue(service.mute_current_chat()["muted"])
            with self.assertRaises(st.StickerError) as ctx:
                service.send({"sticker": "facepalm"})
            self.assertIn("switched off", str(ctx.exception))
            self.assertIn("switched on", service.command("on"))
            self.assertTrue(service.send({"sticker": "facepalm"})["success"])

    def test_turn_pacing(self):
        with tempfile.TemporaryDirectory() as tmp:
            sender = FakeSender()
            service = make_service(tmp, sender=sender, config={"cooldown_seconds": 0,
                                                               "min_messages_between": 2})
            self.assertTrue(service.turn_hint("matrix", "u", "hello"))  # turn 1
            service.send({"sticker": "facepalm"})
            self.assertEqual(service.turn_hint("matrix", "u", "hello"), "")  # turn 2, too soon
            with self.assertRaises(st.StickerError) as ctx:
                service.send({"sticker": "approved"})
            self.assertIn("paced", str(ctx.exception))
            self.assertTrue(service.turn_hint("matrix", "u", "hello"))  # turn 3, gap reached
            self.assertTrue(service.send({"sticker": "approved"})["success"])

    def test_settings_pace_and_ban(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = make_service(tmp, sender=FakeSender(), config={"cooldown_seconds": 0,
                                                                     "min_messages_between": 0})
            out = service.settings({"action": "pace", "where": "here", "every": "rarely"})
            self.assertTrue(out["success"])
            self.assertEqual(service.state()["chats"][ROOM]["gap"], 6)
            out = service.settings({"action": "ban", "sticker": "harimau-malaya:4"})
            self.assertTrue(out["banned"])
            found = service.find({"query": "laughing hard"})["stickers"]
            self.assertFalse(any(s["id"] == "harimau-malaya:4" for s in found))
            out = service.settings({"action": "unban", "sticker": "harimau-malaya:4"})
            self.assertFalse(out["banned"])
            found = service.find({"query": "laughing hard"})["stickers"]
            self.assertEqual(found[0]["id"], "harimau-malaya:4")
            out = service.settings({"action": "pace", "where": "here", "every": "on_request"})
            self.assertTrue(out["on_request"])
            self.assertFalse(service.turn_hint("matrix", "u", "hello"))
            # tool still works when explicitly asked
            self.assertTrue(service.send({"sticker": "facepalm"})["success"])

    def test_turn_hint_only_on_matrix_and_mentions_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = make_service(tmp)
            self.assertEqual(service.turn_hint("telegram", "u", "hi"), "")
            hint = service.turn_hint("matrix", "u", "hi")
            self.assertIn("matrix_sticker_send", hint)
            self.assertIn("m.sticker", hint)
            hint = service.turn_hint("matrix", "u", "change my sticker settings")
            self.assertIn("matrix_sticker_settings", hint)

    def test_missing_pack_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = make_service(tmp, config={"packs": ["does-not-exist"]})
            with self.assertRaises(st.StickerError) as ctx:
                service.find({})
            self.assertIn("None of the sticker packs could be loaded", str(ctx.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
