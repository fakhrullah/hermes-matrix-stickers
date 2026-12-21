# Changelog

All notable changes to Hermes Matrix Stickers are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

For releases before the Matrix fork, see the [upstream Telegram changelog](https://github.com/churnast/hermes-telegram-stickers/blob/210ce860a06ed24b87f34d9c418f544d2afde4f0/CHANGELOG.md).

## [Unreleased]

## [1.1.0] - 2026-12-21

### Changed

- Replace the bundled reaction stickers with Harimau Malaya, a set of ten Malayan tiger WebP stickers with reaction descriptions and emoji tags.
- The default `reactions` directory now contains stickers with `harimau-malaya:<number>` IDs. Existing bans for `reactions:<number>` IDs refer to the previous artwork.
- Document direct GitHub installation and updates for default and named Hermes profiles.
- Clarify how `turn_hint` encourages proactive sticker use and how to disable the reminder.
- Update the tool examples and offline regression tests for the new bundled pack.

## [1.0.0] - 2026-12-19

Initial Matrix implementation, based on the Telegram plugin's 1.2.0 release.

### Added

- Native Matrix `m.sticker` events through the live Hermes Matrix adapter, with replies, threads, and encrypted media support.
- Local sticker packs and four Matrix tools for finding, sending, muting, and managing stickers.
- The `/stickers` command, per-room pacing, sticker bans, recent-pick avoidance, and proactive sticker hints.
- A bundled `reactions` sample pack and offline Matrix regression tests.

### Fixed

- Resolve configured pack directories to catalog IDs for sticker selection and bans.
- Stop media uploads when the room encryption check fails.

[Unreleased]: https://github.com/fakhrullah/hermes-matrix-stickers/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/fakhrullah/hermes-matrix-stickers/compare/9acef11ed600149d0d9f462c1ff6fab7c3638b42...v1.1.0
[1.0.0]: https://github.com/fakhrullah/hermes-matrix-stickers/compare/210ce860a06ed24b87f34d9c418f544d2afde4f0...9acef11ed600149d0d9f462c1ff6fab7c3638b42
