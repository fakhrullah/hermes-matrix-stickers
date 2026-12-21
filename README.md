# Hermes Matrix Stickers

Lets your Hermes agent answer with **native Matrix sticker events** (`m.sticker`, MSC2545) —
not `m.image` or `m.file` room messages — from local sticker packs. Stickers are sent through
the live Matrix gateway adapter, so they use the same mautrix connection and E2EE session as
your bot and render as real stickers in clients that support MSC2545 (Element, Element X,
Fluffychat, etc.).

Maintained by fakhrullah as an independent fork of [churnast/hermes-telegram-stickers](https://github.com/churnast/hermes-telegram-stickers) (MIT). The Matrix implementation is based on the maintainer’s working checkout, tested with Hermes Agent v1.0.4.

> For now,
> I am not submitting this plugin to the official Hermes plugin catalog.
> It will be available directly from this GitHub repository.
>
> IMPORTANT:
> I am not familiar with python - 90% code commit by me is vibe code

## Sticker examples

| Default sticker pack | Custom sticker pack |
| --- | --- |
| ![Default sticker in Matrix](assets/screenshot-default-sticker.png) | ![Custom sticker in Matrix](assets/screenshot-custom-sticker.png) |

## Features

- **Native Matrix stickers**: `matrix_sticker_send` uploads the image and sends an `m.sticker`
  event, replying to the message you are answering and in the same thread when applicable.
- **Encrypted rooms**: when the Matrix adapter has E2EE enabled (`MATRIX_E2EE_MODE=optional` or
  `required`), the image attachment is encrypted and the `m.sticker` event is Megolm-encrypted
  with inner type `m.sticker`.
- **Pick by meaning, emoji, or id**: finds a sticker from local pack metadata (`title`, `when`,
  `tags`, `description`) with reaction-word matching.
- **Pacing and off switch**: per-room cooldown, minimum turns between stickers, recent-pick
  avoidance, mute a room, ban individual stickers.
- **Proactive hint**: on allowed Matrix turns, a `pre_llm_call` hook adds a short hint so the
  agent may use a sticker on jokes, good news, or strong emotions.
- **Bundled sample pack**: 10 Harimau Malaya reaction stickers in `stickers/reactions/` so you can test immediately.

## Requirements

- Hermes Agent v1.0.4 or newer with the Matrix gateway connected and working.
- `plugins.isolation: in_process` (the Hermes default). The plugin talks to the live Matrix
  adapter in the gateway process, so it cannot run in the separate plugin host.
- For encrypted Matrix rooms (recommended for DMs): Matrix E2EE dependencies installed
  (`hermes pm install --extra matrix-e2ee`) and:

  ```bash
  hermes config set platforms.matrix.e2ee_mode optional
  # or in your profile's .env:
  # MATRIX_E2EE_MODE=optional
  ```

## Install

Clone the repository directly into the default Hermes profile's plugin directory, then enable
the plugin and restart the gateway:

```bash
mkdir -p ~/.hermes/plugins
git clone https://github.com/fakhrullah/hermes-matrix-stickers.git ~/.hermes/plugins/matrix-stickers
hermes -p default plugins enable matrix-stickers
hermes -p default gateway restart
```

### Named Hermes profile

For an existing named profile, replace `matrix` below with your profile name:

```bash
mkdir -p ~/.hermes/profiles/matrix/plugins
git clone https://github.com/fakhrullah/hermes-matrix-stickers.git ~/.hermes/profiles/matrix/plugins/matrix-stickers
hermes -p matrix plugins enable matrix-stickers
hermes -p matrix gateway restart
```

If you use a custom Hermes home, clone into its `plugins/matrix-stickers` directory.

If your gateway is running in a terminal, stop and start it instead of running the restart command.

Plugin tools are available in **new sessions** after the gateway reloads plugins. Send a new
message to your Matrix bot in a fresh chat/session.

### Update

Pull the latest changes and restart the gateway:

```bash
git -C ~/.hermes/plugins/matrix-stickers pull --ff-only
hermes -p default gateway restart
```

For a named profile, use its plugin directory and profile name in the update commands.

## Configuration

Set plugin settings with `hermes plugins config matrix-stickers` or `hermes config set`:

```bash
hermes config set plugins.entries.matrix-stickers.settings.packs '["reactions"]'
hermes config set plugins.entries.matrix-stickers.settings.cooldown_seconds 20
hermes config set plugins.entries.matrix-stickers.settings.min_messages_between 6
```

| Setting | Default | What it does |
| --- | --- | --- |
| `packs` | `["reactions"]` | Pack names or absolute paths, favourite first. Names resolve under the plugin's `stickers/` dir or `<HERMES_HOME>/assets/stickers/`. |
| `turn_hint` | `true` | Encourage the agent to use stickers naturally on eligible Matrix turns. |
| `cooldown_seconds` | `20` | Minimum seconds between two stickers in a room; `0` disables. |
| `min_messages_between` | `6` | Minimum Matrix turns between stickers in a room; `0` disables. |
| `allow_other_chats` | `false` | Allow the agent to send to another room by `chat_id` (a Matrix room ID). |

See [`config.example.yaml`](config.example.yaml) for a copy-paste example.

If you previously installed the Telegram version, disable that plugin and enable `matrix-stickers` in your Matrix profile. Configure Matrix packs and preferences under `plugins.entries.matrix-stickers.settings`. Matrix state lives in `<HERMES_HOME>/plugin-data/matrix-stickers/`.

### Sticker hints (`turn_hint`)

- `true` (default) — Hermes receives a short reminder in its context when a sticker is allowed in the current Matrix room. It may use a sticker to react to jokes, playful conversations, or good news.
- `false` — Disables the proactive sticker reminder. Hermes can still send stickers when you ask for one or when it decides to use one on its own.

For example, if you say "I finally passed my exam!", enabling `turn_hint` makes Hermes more likely to respond with a congratulatory sticker.

Room mute settings, cooldown, and minimum message spacing apply in both modes. Sticker-related messages can also trigger a separate reminder to manage sticker settings.

To disable the proactive reminder:

```bash
hermes config set plugins.entries.matrix-stickers.settings.turn_hint false
```

## Sticker packs

A pack is a local directory containing images and an `index.json`:

```json
{
  "pack": "harimau-malaya",
  "title": "Harimau Malaya — Reaction Stickers",
  "stickers": [
    {
      "file": "thumbs-up.webp",
      "title": "OK!",
      "emoji": "👍",
      "when": "Use to congratulate someone or praise good work.",
      "tags": ["agreement", "approval"],
      "description": "A smiling Malayan tiger giving a thumbs-up."
    }
  ]
}
```

Image files are resolved relative to the pack directory (`file`, `filename`, or `path`). Supported
formats: PNG, WebP, JPEG, GIF. If `description` is omitted, it is built from `title`, `when`, and
`tags`. (`emoji` defaults to 🙂.)

### Use the bundled `reactions` sample pack

The repo ships the Harimau Malaya pack in `stickers/reactions/` with ten WebP stickers
covering greetings, approval, appreciation, laughter, sadness, surprise, anger, side-eye,
exhaustion, and watching the drama. It is enabled by default. The configured pack directory
is `reactions`, and sticker IDs use the catalog name `harimau-malaya`.

### Use your own pack

1. Create a directory, e.g. `<HERMES_HOME>/assets/stickers/my_pack/`.
2. Add transparent PNG/WebP stickers and an `index.json` as above.
3. Add the pack to settings:

```bash
hermes config set plugins.entries.matrix-stickers.settings.packs '["my_pack"]'
```

You can also add absolute paths:

```bash
hermes config set plugins.entries.matrix-stickers.settings.packs '["/home/you/stickers/my_pack"]'
```

## Tools

| Tool | What it does |
| --- | --- |
| `matrix_sticker_find` | List packs/emojis, or search stickers by words/emoji/pack. Returns ids like `harimau-malaya:1`. |
| `matrix_sticker_send` | Send one sticker (`sticker`: words, emoji, or id) as a native `m.sticker` in the current Matrix room, as a reply/thread. |
| `matrix_sticker_mute` | Switch stickers off in the current room. |
| `matrix_sticker_settings` | `list`, `pace` (`where`: here/direct/groups; `every`: rarely/sometimes/often/number/off/on/on_request/same), `ban`/`unban`. |

Example agent requests:

- "send me a facepalm sticker using matrix_sticker_send"
- "send a coffee sticker"
- "stop sending stickers here" (agent calls `matrix_sticker_mute`)

## `/stickers` command

| Command | What it does |
| --- | --- |
| `/stickers` | Show packs, sticker count, whether stickers are on here, pacing settings. |
| `/stickers sync` | Reload the local pack files. |
| `/stickers off` / `/stickers on` | Mute/unmute stickers in this room. |
| `/stickers off <room_id>` / `/stickers on <room_id>` | Mute/unmute another room (direct chat with the bot only). |
| `/stickers ban <id>` / `/stickers unban <id>` | Ban/unban a sticker (direct chat only). |
| `/stickers describe` | Show how many stickers have descriptions from index.json. |

## Matrix transport details

`matrix_sticker_send` calls `matrix_transport.send_sticker_via_gateway`, which:

1. Resolves this profile's live `MatrixAdapter` from the gateway runner.
2. Schedules the send on the gateway event loop.
3. Reads the local sticker file, encrypts the attachment if the room is encrypted, and uploads it.
4. Sends `client.send_message_event(RoomID(room_id), EventType.STICKER, content)` with
   `body`, `url`/`file`, `info` (`mimetype`, `size`, `w`, `h`), and optional `m.relates_to`
   reply/thread metadata.
5. With mautrix E2EE active, the event is encrypted with inner type `m.sticker` (raw event type
   `m.room.encrypted`), never as `m.image` or `m.file`.

## Privacy and safety

- The plugin checks the `MATRIX_HOMESERVER` and `MATRIX_ACCESS_TOKEN` credentials through Hermes' secret scope when available. Sends use the connected Matrix adapter for the active profile, and tool errors redact the access token.
- Sticker images and `index.json` metadata are read from configured local pack directories. Descriptions come from the local metadata. `/stickers describe` reports description coverage.
- Sending uploads the selected image to the Matrix homeserver and sends a sticker event. For encrypted rooms, the adapter and mautrix provide attachment and event encryption. An encryption lookup failure stops the upload.
- Room mute settings, sticker bans, pacing, and recent sticker IDs are stored in `state.json` in the Matrix plugin data directory. The `pre_llm_call` hook reads the current Matrix session and message to decide whether to offer a sticker or settings hint.
- Sends default to the current room. `allow_other_chats: true` permits sending to another room. Direct chats are treated as owner contexts for pack and room settings, so configure Hermes' Matrix gateway access controls accordingly.

## Troubleshooting

- **"no live Matrix adapter"**: make sure the Matrix gateway is connected for this profile and
  `plugins.isolation` is `in_process`.
- **Stickers don't appear / encrypted warning**: enable E2EE (see Requirements). If the bot
  device was created without a recovery key, Element may label it "not cross-signed"; messages
  still decrypt, but you can set `MATRIX_RECOVERY_KEY` (or `MATRIX_RECOVERY_KEY_OUTPUT_FILE`) if
  you want cross-signing verification.
- **No sticker tools in an existing chat**: start a new session after installing/enabling, or
  restart the gateway.
- **First sticker blocked by pacing**: defaults allow one sticker every 20 seconds / 6 turns;
  lower `cooldown_seconds` and `min_messages_between` for testing.
- **Private core import warning in `hermes plugins validate`**: the plugin uses Hermes's live
  gateway runner/adapter internals to send from the correct profile and E2EE session; this is
  expected and may need updates if Hermes internals move.

## Development

```bash
python3 -m unittest discover -s tests -v
hermes plugins doctor . --ci
hermes plugins validate .
```

The reference implementation was tested against Hermes Agent v1.0.4 with Python 3.14 and the mautrix E2EE gateway. This fork includes offline tests for the ported implementation.

## Project lineage

The upstream fork baseline is [commit 210ce860](https://github.com/churnast/hermes-telegram-stickers/tree/210ce860a06ed24b87f34d9c418f544d2afde4f0). The original Telegram documentation and history remain available there. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the Matrix reference checkout and the sample pack provenance.

See also [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md), and [SECURITY.md](SECURITY.md).

## License

MIT. Original Telegram design and matching logic © 2026 churnast
([hermes-telegram-stickers](https://github.com/churnast/hermes-telegram-stickers)); Matrix
adaptation contributions © 2026 the hermes-matrix-stickers contributors. See [LICENSE](LICENSE).
