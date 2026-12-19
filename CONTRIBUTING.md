# Contributing

Thanks for taking the time to help. This independent fork brings Matrix sticker support to Hermes Agent. Issues and pull requests are welcome through the [fork issue tracker](https://github.com/fakhrullah/hermes-matrix-stickers/issues). For focused fixes that also apply to the original Telegram plugin, consider contributing them upstream too.

## Before you start

- For a bug, open an issue with your Hermes version (`hermes --version`), what you did, what you
  expected and what happened instead. Remove tokens, chat ids and personal data from any log.
- For a new feature, open an issue first, so we can agree on the shape before you write code.

## Development setup

```bash
git clone https://github.com/fakhrullah/hermes-matrix-stickers.git
cd hermes-matrix-stickers
python3 -m unittest discover -s tests -v
```

To check the plugin in a Hermes Agent 1.0.4+ environment, run:

```bash
hermes plugins validate .
hermes plugins doctor . --ci
```

The reference implementation was tested on Hermes Agent 1.0.4. The transport uses the running Matrix adapter in the gateway process, including its E2EE session, and requires `plugins.isolation: in_process`. Plugin validation may flag the private gateway imports. CI runs the offline standard-library test suite on Linux, macOS, and Windows with Python 3.11–3.14.

## Pull requests

- Keep each pull request to one change, with tests for it.
- Tests cover Matrix sticker selection, pacing, room controls, and transport using fake Matrix clients and adapters. Keep them offline and add regression coverage for behavioral changes.
- Add a line to `CHANGELOG.md` under "Unreleased".
- Any new network call, file, hook or credential goes into the README section "Privacy and safety".
  The Hermes plugin catalog requires that disclosure.

## Releases

The maintainer bumps `version` in `plugin.yaml`, moves the changelog lines under the new version,
tags `vX.Y.Z` and publishes a GitHub release. If the plugin is later listed in the Hermes plugin catalog,
its entry in `NousResearch/hermes-agent` will also need to be re-pinned to the new commit.
