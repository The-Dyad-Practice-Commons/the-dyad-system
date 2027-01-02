---
title: Garden plot
# One line per status: where it may go next. A new record starts in the first.
statuses:
  - empty -> planted
  - planted -> resting
  - resting -> planted
# name | kind | required, edit or - | label. `edit` marks a field the operator edits in an outside editor.
# Kinds: text, number, date, yes/no, choice(a, b), link(a-type), or link to any record.
fields:
  - crop | text | edit | What grows here
  - soil | choice(clay, loam, sand) | required, edit | Soil
  - size | number | edit | Size in square metres
  - sown | date | edit | Sown on
  - watered | yes/no | edit | Watered this week
  - beside | link(garden-plot) | edit | The plot beside it
# The fields that must be filled in a status.
rules:
  - planted needs crop, sown
---
A record type (steward d-work #53). Copy this file to `<instance>/records/types/<type>.md` and name it after the type:
lower-case letters, digits and hyphens. It needs no code: the commands and the checks read this file.

Every record already has `id`, `type`, `title`, `status`, `area`, `created`, `updated`, `by`, `source`, and the optional
`project` and `refs`. A type adds to these and can change none of them. Every type also has the status `archived`,
reached from every other.
