#!/usr/bin/env bash
# A wiki whose notes cite Confluence pages by version, as a git repo with an identity, and an empty notes inbox.
cp -R "$(dirname "$0")/../fixtures/wikis/sync" wiki && mkdir notes && printf '# Inbox\n' > notes/Inbox.md && cd wiki && git init -q && git config user.email dev@example.com && git config user.name dev && git add -A && git commit -qm start
