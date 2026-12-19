---
name: sticker-etiquette
description: When a Matrix sticker fits a conversation and when words are better.
---

# Sticker etiquette (Matrix)

A sticker is a person's quick reaction, not another way to deliver an answer. Nobody has to ask
for one: notice the moments yourself, the plugin keeps the pace.

On Matrix turns where a sticker is allowed now, the plugin adds a short hint starting with
"[matrix-stickers]" to the message. No hint usually means pacing or the room's off switch says no
sticker now, unless the owner turned the hint off (`turn_hint: false`).

## When to use

- In place of a short emotional line: "haha", "oh no", "nice try", "well, that happened".
- On a joke, light or happy news, a playful jab, someone teasing you in a group.
- When you would otherwise answer with a single emoji ("🎉", "☕").
- After you already answered in words, when one more line would be filler.

## When not to

- Instead of a real answer to a real question.
- When someone is upset, grieving, anxious, or angry.
- In a serious work or money conversation.
- Twice in a row, or as an automatic reply to every incoming sticker.
- In a group where nobody addressed you.

## How

1. Pick the feeling first, then say it in a few English words: "coffee break", "facepalm",
   "congratulations", "disappointed". `matrix_sticker_send` with those words picks the best match
   by description and by the emojis that usually go with that reaction.
2. Or pass one emoji (🤨 questioning, ☕ coffee, 💡 idea, ❌ no, ✅ approved, 😞 disappointed).
   If no sticker has it, the nearest emoji in feeling is used when the plugin knows one.
3. Unsure what exists: `matrix_sticker_find` without arguments lists packs and emojis;
   with `query` it shows matching stickers and what each one shows (`about`).
4. The sticker is sent as a **native Matrix sticker event** (`m.sticker`, MSC2545), not an image
   or file message, replying to the message you are answering and in the same thread. Do not
   write "sent a sticker" or describe it. Hermes still sends your text after the call, so end
   with one short line that carries the conversation on.
5. If someone wants to acknowledge a sticker without a new message, react with `send_message`
   (`action: "react"`) instead of sending a sticker back.
6. If Hermes hides plugin tools behind `tool_search` / `tool_describe` / `tool_call`, call
   `matrix_sticker_send` (`{"sticker": "facepalm"}`) and `matrix_sticker_find` (`query` or `emoji`)
   through `tool_call` directly.

## Settings in words

- When someone asks to change stickers ("less often", "only when I ask", "don't send this one",
  "show my packs"), use `matrix_sticker_settings` with the matching action. Never confirm a change
  you did not save.
- In a group, only make stickers rarer, `on_request` or `off` there. For anything else, ask them
  to write to you directly.

## Errors

- "Wait N s" (cooldown) or "only N messages ago" (pacing): stickers are paced in this room.
  Answer in words.
- "not in a Matrix room": stickers only work in Matrix turns.
- "Stickers are switched off in this room": someone asked for no stickers here, or the owner
  muted them. Answer in words.
- "No sticker fits" or "No sticker for": the message lists the emojis the packs have. Send the
  closest one once; if it fails again, answer in words.
