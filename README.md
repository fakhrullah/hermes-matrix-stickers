# Hermes Matrix Stickers

Hermes Matrix Stickers aims to bring context-aware sticker selection and sending to Hermes Agent's Matrix gateway.

**Status: work in progress.** This repository currently contains the inherited Telegram implementation. Matrix support has not been implemented yet, and the existing plugin is not a Matrix sticker plugin.

## Planned features

- Select stickers by meaning, emoji, and reaction.
- Send stickers into the relevant Matrix room and conversation.
- Configure sticker collections and room-level preferences.
- Pace sticker use and avoid repetition.
- Support Matrix media conventions, thumbnails, upload limits, and client rendering differences.
- Investigate encrypted rooms and Megolm compatibility.

These are development goals, not claims about current functionality.

## Project lineage

This project is an independent fork of [Hermes Telegram Stickers](https://github.com/churnast/hermes-telegram-stickers), originally developed by churnast and licensed under the MIT License. This fork is maintained by fakhrullah and is being adapted for the Matrix platform. The fork retains the upstream Git history and its existing Telegram implementation as a development baseline. There is no upstream endorsement.

The baseline is upstream commit [`210ce860a06ed24b87f34d9c418f544d2afde4f0`](https://github.com/churnast/hermes-telegram-stickers/tree/210ce860a06ed24b87f34d9c418f544d2afde4f0). For details about the inherited Telegram behavior, see the [original README at that commit](https://github.com/churnast/hermes-telegram-stickers/blob/210ce860a06ed24b87f34d9c418f544d2afde4f0/README.md).

## Development

The inherited tests and CI currently exercise the Telegram implementation. They are useful for tracking the state of the fork while Matrix support is developed.

```bash
git clone https://github.com/fakhrullah/hermes-matrix-stickers.git
cd hermes-matrix-stickers
python -m pip install pytest ruff
python -m pytest -c tests/pytest.ini --rootdir tests tests
ruff check .
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and contribution guidance.

## Privacy and safety

The inherited implementation uses the Telegram Bot API and the Telegram bot token already configured in Hermes. It stores sticker metadata and settings in Hermes plugin data, and can send images to Hermes' configured vision provider when descriptions are requested. Review the [upstream privacy and safety documentation](https://github.com/churnast/hermes-telegram-stickers/blob/210ce860a06ed24b87f34d9c418f544d2afde4f0/README.md#-privacy-and-safety) for the full inherited behavior. Matrix-specific data handling will be documented as that integration is implemented.

## Project documents

- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)
- [License](LICENSE)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
