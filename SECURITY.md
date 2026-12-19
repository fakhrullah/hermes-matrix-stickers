# Security policy

## Supported versions

This is an unreleased development fork. Security reports are welcome through the fork's private reporting form.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Report it privately instead: the
"Report a vulnerability" button on the [Security tab](https://github.com/fakhrullah/hermes-matrix-stickers/security/advisories/new) of this
repository. We will reply as soon as we can.

Helpful details: affected commit, Hermes Agent version, steps to reproduce, and what an attacker could achieve.

## In scope

Exposure of the Matrix access token, stickers sent to a room other than the current one without `allow_other_chats`, unintended access to local sticker files or room settings, and failures to protect media or events in encrypted rooms are in scope.
