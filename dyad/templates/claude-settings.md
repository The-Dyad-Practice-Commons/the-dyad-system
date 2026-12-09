# Claude's settings: the doorbell's permission (a seed; nothing installs it)

A dyad system rings a unit's session when a message waits in its inbox (the doorbell, `dyad/dmc/message-route.jsonld`).
The ring is one tool call, `mcp__claude-code-remote__send_message`, and by Claude's default each session asks before
it runs. An "Allow always" given on that card is not saved with the repository, so a cloud container reset forgets it
and the card returns.

To keep the grant, add this rule to the repository's committed `.claude/settings.json` (create the file if absent,
merge the line into `permissions.allow` if it exists):

```json
{
  "permissions": {
    "allow": [
      "mcp__claude-code-remote__send_message"
    ]
  }
}
```

What it allows: sending a message to another session of your own account, and nothing else. A doorbell carries no
authority; the receiving unit reads it as data and takes every disposition from the ledger (Rule-3, the inbox).

Its limit: the environment reads the committed file only in a session with one repository; a session with several
attached may still ask.

`dyad install` never writes this file: a harness permission is the receiving operator's to grant (Rule-11 property 2).
It prints one line naming this seed while the rule is absent, and nothing once it is there.
