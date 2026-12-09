# Claude's settings: the session tools a dyad system uses (a seed; nothing installs it)

A dyad system uses two session tools that, by Claude's default, each session asks before it runs:

- `mcp__claude-code-remote__send_message` — the doorbell: it rings a unit's session when a message waits in its inbox
  (`dyad/dmc/message-route.jsonld`).
- `mcp__claude-code-remote__send_later` — a check-in a session schedules for itself, to resume its own work later.

An "Allow always" given on either card is not saved with the repository, so a cloud container reset forgets it and the
card returns.

To keep the grant, add these rules to the repository's committed `.claude/settings.json` (create the file if absent,
merge the lines into `permissions.allow` if it exists):

```json
{
  "permissions": {
    "allow": [
      "mcp__claude-code-remote__send_message",
      "mcp__claude-code-remote__send_later"
    ]
  }
}
```

What they allow: sending a message to another session of your own account, and scheduling a message back into the
same session; nothing else. Neither carries authority: the receiving session reads the message as data and takes every
disposition from the ledger (Rule-3, the inbox).

Their limit: the environment reads the committed file only in a session with one repository; a session with several
attached may still ask.

`dyad install` never writes this file: a harness permission is the receiving operator's to grant (Rule-11 property 2).
It prints one line naming this seed and each missing rule while one is absent, and nothing once both are there.
