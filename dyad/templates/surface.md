# A surface: a page of your own over your records

A surface is one small Python file that turns records into any page part you like. The tabs of the Navigator and of the
Operation Dashboard are surfaces. Ask the agent for a change in words, or write one yourself.

## Start
- `dyad navigator customize units` copies a shipped surface into your system, `<instance>/surfaces/units.py`. Yours is then used in its
  place. With a name that is not there, the command lists what can be copied.
- `dyad navigator customize garden` copies the filled example, `dyad/templates/surfaces/garden.py`. It draws the records of the example
  type, which `dyad navigator customize garden-plot` copies.
- Any other file `<instance>/surfaces/<key>.py` is a tab of its own.

The Navigator reads the file again at each load. `/default` shows every record by the shipped surfaces alone, whatever yours do. One of yours that
fails shows its error, and the shipped one under it. An upgrade never touches your copy; the Navigator and the upgrade say when the shipped one has
changed since.

## The file
| part | what it is |
|---|---|
| `VIEW = ("<key>", "<title>", <rank>)` | one line, its key the file's name; tabs stand in the order of their rank |
| `view(root, now)` | returns the tab's HTML as text. `root` is the clone, a `Path`; `now` is the newest commit's time. "" is an empty tab |
| `view(root, now, only=None)` | the same, for a tab that can be cut to one unit: `only` is the names of the units to show |

## What it may call
These will not change without notice (`dyad/surface.md`, S9). Anything else in the core may.

| call | what it gives |
|---|---|
| `project_operation.esc(s)` | a value as safe text. Every value from a record goes through it |
| `project_operation.link(anchor, text)` | a link: `row-<n>`, `record-<id>`, `unit-<name>`, `edit-<id>` for a record's form, or an `id` of your own page |
| `project_operation.facts(pairs)` | a list of names and values, from `(name, HTML)` pairs |
| `project_operation.drawer(title, hint, body, open=False, cls='', id='')` | one line that opens |
| `project_operation.parts(name, got)` | sub-tabs, from `(key, button HTML, body HTML)` |
| `project_operation.rows_data(root)` | `({number: row}, {number: its board entry})` |
| `project_operation.row_drawer(i, rows, f, on, now, home=False, name='')` | one row as a drawer |
| `typed_records.load(root)` | `(types, records, problems)`: your records by id, each with `type`, `fields` and `documents` |
| `typed_records.load_views(root, types=None)` | `(views, problems)`: your view files by name |
| `typed_records.select(view, records)` | the records a view holds, in its order |
| `typed_records.view_fields(view, t)` | the fields a view shows of a type |
| `typed_records.text_of(v)` | any value in words |
| `native_records.read(root, name)` | the system's own records of one schema: `{key: {field: value}}` |

Styles may use the page's colours, `var(--ink)`, `--dim`, `--card`, `--line`, `--link`, `--silent`, `--working`, which follow light and dark.

## What it cannot do
- **Save.** A surface draws. A save is the Navigator's form, and the record library checks it, whoever drew the link. While a surface loads and draws, Python refuses it every file opened for writing, every process but git reading,
  every thread and every connection, and the error is shown in its tab. This stops a mistake and a plain attempt. It is no wall against code made to get past it:
  a surface runs in the same Python as the Navigator. So read another operator's surface before you install it.
- **Load from another site.** The page allows nothing from elsewhere: no script, font or picture.
- **Run a script made from a record.** A `<script>` runs only when its text stands word for word in the surface's file. Put what it needs in the page's
  elements. An `onclick` in the HTML does not run.
- **Show the truth by itself.** A surface may leave out or miscount. So link each record it shows: its own page shows every field as stored.

## Sharing
A surface is code, and runs on the computer of whoever opens the Navigator. Yours reaches `main` by a pull request. Another operator's is installed on
your answer, never by itself, and `dyad navigator --repo` never runs the surfaces of the clone it reads.
