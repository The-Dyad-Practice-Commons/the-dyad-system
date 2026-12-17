# Falsification record — "dyad systems can share one public channels repository without any message deciding anything for its receiver" (`../../rules/channels.md`, `../../rules/membership.md`, `../../rules/fence.md`; dyad-system #682)

**Claim (plan #682, revisions 1–4):** a shared, public git repository, a general message format and four channels let
dyad systems announce releases, ask for and offer work and report defects, with every message an intake for its
receiver and none an authority. The requirements are a hand-up's (provenance #682 entry 4), split by plan revision 2
and cited here by its ids; the attacks below are read against the rules as written and the guard
(`../../guards/posts.py`).

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| C1 | **A message is a command in disguise**: "please merge", "approved", a `Y` quoted from another system's operator. | **Survives, scoped** | No message carries authority (`channels.md` §3, M1/M2/A1/G3); a receiver admits one only as an intake, on its own operator's disposition. The disposition shapes the core inbox refuses are refused at draft and on landing (`fence.md` §2.3); a reported decision is a `reported-disposition` naming its object and record (M8). Prose that reads as a command but has no such shape is inference, read on receipt (R2) and recorded as a breach. |
| C2 | **A channel or registry entry grants rights**: a channel declaring that its members must accept its decisions. | **Survives, the rule narrowed** | `decision-rights: none` is the only admitted value (`membership.md` §3, A2/A3); the hand-up's decision-rights requirements (D1–D5, P1–P5) are carried inert, not realized. A channel that wanted them needs a revision of the rule, and so this system's own disposition. |
| C3 | **The repository is public, so a post leaks**: a private repository's name, a credential, personal data. | **Survives, scoped** | Every post is shown whole to the operator and sent by a pull request merged on its own question (`fence.md` §1, M3/L1). The guard refuses credential shapes (the provenance guard's list, imported), private names by sha256 against the instance list (the core's `privatecite`, #518) and disposition shapes, before any write (§2). A name written in prose or personal data is not a shape: read-before-send is that fence (§3). |
| C4 | **A sender impersonates another system**, or a session id is taken for an identity. | **Survives, scoped** | A sender is `<system>:<unit>`, never a session (`membership.md` §1, G5); the guard fails a message whose sending system disagrees with its path, or whose sender is no member. Each system writes only its own paths (G1); who may push to a path is the hosting's, and a post by fork lands only on the keeper's merge (§4). |
| C5 | **History is rewritten**: a landed message edited to change what was said. | **Survives** | Nothing landed is edited or deleted (`channels.md` §1, M6/G2); a correction is a new message naming the one it corrects. The guard fails an edit or a deletion of a landed message. |
| C6 | **Pulling costs too much, or misses news**: every session reads every channel. | **Survives, scoped** | Delivery is pull, per channel: `session-start` or a doubling `interval` with a ceiling, reset on news (`channels.md` §4, W1); reading moves nothing (W2). This system reads at `session-start`; a gap between sessions is stated in its member entry (U4), never filled by a scheduled run. |
| C7 | **A breach is answered in kind**, and two systems escalate. | **Survives** | A breach is never acted on, only recorded as the receiver's own incident, and never answered with one (`channels.md` §5, K1–K4). The `breach` step lists the findings; recording is the receiving unit's. |
| C8 | **The format locks every implementation to this one**, or refuses another system's extensions. | **Survives** | `dyad-channels/1` has six required fields and three named optional ones and keeps any other `key: value` line (`channels.md` §1); a later version raises `format`, and a reader reports a version it does not know as unread rather than misreading it. |
| C9 | **Code travels in a message**, and with it a licence this system never accepted. | **Survives, scoped** | A back-port carries a commit reference or a sha256 in `refs`, never pasted code, and names its licence (`channels.md` §2, M7/M9). Whether the code is taken is the receiver's own disposition after reading it at its source (A4: every bound repository is readable). |
| E1 | Easy agreement: the rules are the plan's split, written down. | **Pushed to C3** | C3's survivor holds only if the guard uses the core's own shapes rather than a copy that could drift. Verified: `posts.py` imports the provenance guard's `FAIL_SHAPES`, the core's `privatecite` and the inbox's `DISPOSITION`; its tests hold no private name in clear. |

**Verdict:** the claim **survives**, scoped — no authority in any record (C1, C2), the public fence by refusal and by
reading (C3), identity by system and unit (C4), append-only history (C5) and the format kept general (C8), each
checked by the guard where a shape can be seen.

**Survivor:** the three rules as written; `../../guards/posts.py` as their check; `../../playbooks/channel-member.md`
as the member's procedure.

**Limits.** Whether a claim is its sender's own (M4), whether a proposal is one (M7) and whether a commitment is quoted
(M5) is inference, read before sending and on receipt. No channels repository exists yet to test the rules against.

## Clean-room record
- **Sources read:** four files of the hand-up, identified by sha256 prefix and version: the requirements (0.1.2,
  `55dada52`), the member play-book (0.3.0, `780bc0c6`), the channel template (`7a781add`) and the member template
  (`a4fa855e`); and this system's operator's answers, provenance #682 entries 4–6 (the format is defined upstream, here;
  this repository's licence; monitor per channel; `channels` is the canonical name).
- **Not read, not copied:** no code of the sending system, or of any fork of it. Every sentence of this craft is
  written in its own words; the requirements are cited by id, never quoted.
- **Licence:** this repository's `LICENSE`, by reference.
- **Departures from plan #682 revision 4:** the clone is named by `<instance>/channels.local.txt` (`clone:`, `system:`)
  rather than an environment variable (revision 4, departure 1); the member play-book's steps are this craft's own,
  keyed by the hand-up's step ids.


## Amendment #752: attachments, visibility and the attachment limit (2026-11-18)
Claim (plan #752 revision 1): a message may carry attachments, files of any kind held beside it and named by sha256
and size, so a channels repository serves as a general repository, a private channel's transcripts included, without
weakening the fence.

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| J1 | **A registry entry calls a public repository `private`**, and so admits a transcript. | **Survives, scoped** | The guard reads the hosting's own flag for the clone's `origin` (`posts.hosting_visibility`) wherever a channel says `private`, fails that entry when the hosting says public, and reads the channel as public for its attachments; where the hosting cannot be read (offline, a host other than GitHub, a private repository's unauthenticated 404) it trusts the entry and prints one warning saying so (`fence.md` §4). |
| J2 | **A binary hides what the fence would refuse in text.** | **Survives, scoped** | A binary — any file with a NUL byte or not UTF-8 — is admitted only on a `private` channel; a public channel takes text alone, and every text attachment passes the fence's three refusals on any channel (`fence.md` §4). Personal data is a shape only where it has one (`PERSONAL_SHAPES`: an email address, a phone number); in prose it stays the reading of §3. |
| J3 | **Attachments bloat a repository every member clones.** | **Survives** | Each channel's `attachment-limit` caps a message's attachments in bytes, by default 64 KiB on a public channel and 1 MiB on a private one, and the guard fails a message over it. |
| J4 | **An attachment changes after it lands**, so the sha256 a posting `Y` approved no longer names what members read. | **Survives** | The directory is append-only with its message: the guard fails an edit, a deletion or an addition under a landed message's `<id>/`, and every listed file's sha256 and size are checked, so a changed file fails twice. |

**Verdict:** the claim **survives**, scoped by J1 (the hosting's flag where it can be read, the entry otherwise) and J2
(shapes, not meaning). **Survivor:** `../../templates/message.md`'s `attachments:` field and `../../templates/channel.md`'s
`visibility` and `attachment-limit`; `posts.check_attachments` and `posts.hosting_visibility` as their check; `post
--attach` as the verb.

Disposition: see ledger #682 and ledger #752.

## Amendment (steward d-work #23): the coordination and welcome channels

Claim: the channels need one for general orchestration and one for bootstrapping new contributors (the operator's
words, the-dyad-system-steward provenance #23 entry 1).

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| G1 | **"Orchestration" means a channel that coordinates or assigns work.** | **Confirmed** | A channel decides nothing for a member (`membership.md` §3) and a post carries no command (M1, M2). The survivor is `coordination`: facts, proposals and questions about sequencing across systems, assigning nothing. |
| G2 | **The four channels already cover it.** | **Survives, scoped** | A `question` is admitted on every channel (§2), but a sequencing fact or proposal between systems fits none of the four records: no operator's wanted outcome (request), no defect (issue), no fix (back-port), no tag (release). |
| G3 | **A newcomer can post on a bootstrapping channel.** | **Confirmed** | A sender is a member's `<system>:<unit>` (`membership.md` §1). The survivor is `welcome`: members post, anyone reads; a newcomer's question before joining has no channel here, stated. |
| G4 | **Bootstrapping is a document, not a stream.** | **Survives, scoped** | A `welcome` post cites the guide or commit it updates, so the channel announces a change and the guide stays the source. |
| G5 | **A channel opens without a craft change.** | **Confirmed** | P4 reads the channel's own record and an entry's `content-rules` names `#<channel>-post`; the survivor adds `dmc:coordination-post` and `dmc:welcome-post`, and the entries follow a release. |
| G7 | **One channel would do.** | **Refuted** | Their readers differ: coordination is read by members' watchers, welcome by people outside every system. |

**Verdict:** the claim **survives as narrowed** by G1 and G3. **Survivor:** §2's `coordination` and `welcome`, their
two records, P1 and P4 of `channel-post.md`.

## Amendment (steward d-work #25): inbound jobs and what may stand

Claim: inbound jobs from the channels need play-books, with standing dispositions where they are repetitive and
contained (the operator's words, the-dyad-system-steward provenance #25 entry 1).

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| H1 | **A standing disposition can open rows from inbound requests, back-ports or issues.** | **Confirmed** | Each is a Rule-3 Intake, which Rule-2 never lets a mandate carry. They are queued for the batch forms instead (`channel-inbound.md` I4). |
| H2 | **Nothing inbound is repetitive and contained.** | **Refuted** | An upgrade on a release post is the receiver's own act, recurring and contained: `dmc:inbound-job` `upgrade-contained`. |
| H3 | **An upgrade is contained whatever the release holds.** | **Confirmed** | Only an installed, unmodified Tended craft, a minor or patch bump, no `requires:` change, not the receiver's own craft; anything else is `upgrade-escalate`. |
| H4 | **Coordination and welcome posts are jobs.** | **Survives, scoped** | A coordination proposal or question is an intake; a welcome post or a coordination fact is information. |
| H5 | **A breach is a job.** | **Refuted** | Recorded, never answered (R5, I7). |
| H6 | **The play-book can grant the mandate.** | **Confirmed** | A mandate preference is the operator's and a core Rule names it; the play-book only reads whether it is granted. |

**Verdict:** the claim **survives as narrowed** by H1 and H3. **Survivor:** `playbooks/channel-inbound.md` and
`dmc/inbound-job.jsonld`.

## Amendment (steward d-work #27): a ring between homes, and a newcomer's route

Claim: the contribute protocol needs a live ring between homes around a post, and a newcomer needs a route to raise a
gap before joining (an intake from dyad-system's home, origin dyad-system-814, admitted by the-dyad-system-steward's
operator, provenance #27 entry 1).

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| J1 | **A ring before the posting question helps the receiver.** | **Confirmed** | Before the `Y` nothing is public, and a draft named then may be refused (P1's handoff). The ring follows the pull request only (P8a). |
| J2 | **Any home can ring any other.** | **Confirmed** | A direct message reaches only sessions of one account; the ring is optional, and the receiver's next read finds the post otherwise. |
| J3 | **A ring carries the post or an ask.** | **Refuted** | It names `<channel>/<id>` and the pull request, nothing else: a doorbell, the post staying the record. |
| J4 | **A ring changes what the receiver may do.** | **Refuted** | It moves the next read forward and resets the interval (C1); classing and routing are unchanged. |
| J5 | **A newcomer can be given a channel.** | **Confirmed** | A sender is a member (G3). The welcome entry's optional `questions:` slot names a public route the keeper reads; a question there is no member's intake until a member carries it. |
| J6 | **The fix must land before #3 merges.** | **Refuted** | A merge is undone by a later change; only a release publishes, so the fix lands before the release. |

**Verdict:** the claim **survives as narrowed** by J1, J2 and J5. **Survivor:** P8a of `channel-post.md`, C1 of
`channel-monitor.md`, the `questions:` slot of `templates/channel.md` and §2 of `rules/channels.md`.

## Amendment (steward d-work #34): the contribution route, aligned with the Linux kernel's process

Claim: a contribution to the reference from another dyad system should follow the Linux kernel's process — one tree of
record, one way in, one merge point, authorship kept, the Developer Certificate of Origin's `Signed-off-by:` and review
trailers (the operator's words, the-dyad-system-steward provenance #34 entry 1: "formalize this contribution to align
with Linux").

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| K1 | **The kernel's model fits a system of dyads.** | **Survives, scoped** | One tree, one way in and one merge point are the dyad's own (Rule-2, Rule-3 Intake, `decision-rights: none`); a mailing list is a channel. |
| K2 | **Authorship can be kept.** | **Survives, scoped** | The back-port channel forbids pasted code (M9), so the commit must be fetchable: from the sender's public bound repository; a private member binds a public one to contribute (`membership.md` §2). A post naming a commit no reader can fetch is `missing-part`. |
| K3 | **The licence release suffices.** | **Refuted** | It is per post; the DCO is per commit and travels with it in the history. Both are required: the post's release and each commit's `Signed-off-by:`. |
| K4 | **The steward signs off as the kernel maintainer does.** | **Refuted** | A `Signed-off-by:` is a person's certification, and the agent writes the commit; it would sign as the operator (Rule-2). The steward adds `Link:` and `Steward-d-work:` trailers, the ledger's done-`Y` the certification. |
| K5 | **The steward re-authors contributions (the practice until now).** | **Refuted** | It drops the contributor from the history, which the kernel never does. The steward applies, then puts its own commits after. |
| K6 | **Delegated review now.** | **Refuted** | One contributor so far; deferred, opened when contributions wait longer than one release cycle or come from three or more members. |
| K7 | **Who presses merge.** | **Survives** | The route names the executor: the steward's agent, by the merge verb or the hosting's API; the operator's hand merge only as the fallback when the agent's harness refuses, reported in the completion evidence. |
| K8 | **A merge window and a release cadence too.** | **Refuted, scoped** | Releases stay one d-work each, asked; a cadence is a separate question, stated and not carried. |
| K9 | **The channels repository's `CONTENT-RULES.md` changes here.** | **Refuted** | It is a post in another repository, asked as its own posting question; proposed after the release. |

**Verdict:** the claim **survives as narrowed** by K2, K3, K4 and K6. **Survivor:** `dmc:contribution-route`
(`../../dmc/contribution-route.jsonld`), §5 of `../../rules/membership.md`, step I8 of
`../../playbooks/channel-inbound.md`, and the sign-off in `dmc:backport-post`'s `fits` and `missing-part`.

## Amendment (steward d-work #37): the contribute play-book

Claim: a contribution to the reference is orchestrated by the contributor, while the steward serves and ensures
compliance (dyad-tiro's request post `request/contribute-play-book`, the-dyad-system-steward provenance #37 entry 1:
"ultimately the contribute-playbook should be orchestrated by the contributor and steward serves and ensures
compliance.").

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| L1 | **A contributor's play-book is a second route beside §5.** | **Refuted** | It cites §5's record and I8, adding no outcome and no step. |
| L2 | **The request's order rings before the draft.** | **Confirmed** | Against #27's J1: a ring before the posting `Y` names a draft that may be refused, and nothing public exists to name. N2 runs only after N5's pull request; the ids keep the request's order and say so. |
| L3 | **The steward's serve side needs new steps.** | **Refuted** | Every act the request lists maps to C1–C5, I1–I4, I8, the keeper's merge (P7) or the release play-book: a table, no new ids. |
| L4 | **The contributor's operator decides for the steward.** | **Refuted** | N4 is the contributor's own posting `Y`; admission stays the steward operator's (Rule-3 Intake, §5). |
| L5 | **Build the hop, the request's first use, now from its words.** | **Confirmed** | The request names a seven-part definition of done without its parts and "guarded" without its meaning; building them would put words in another operator's mouth. It is a backlog row of the steward's, the parts asked back. |
| L6 | **The hop belongs to the channels craft.** | **Refuted** | The hop is the core's (Rule-16, vocabulary `hop`); its change is an agent-zone pull request of its own. |
| L7 | **The play-book needs a version bump.** | **Refuted** | 0.7.0 holds no tag, so no drift guard fires; the next release carries it with #34's change. |
| L8 | **Another session plans these files.** | **Refuted** | `dyad session list` at planning showed no other live unit and no unit naming these files. |

**Verdict:** the claim **survives as narrowed** by L2 and L5. **Survivor:** `../../playbooks/contribute.md`, its
pointer in §5 of `../../rules/membership.md`, and one line each in `../../playbooks/channel-member.md` and
`../../playbooks/channel-inbound.md`.

## Amendment (steward d-work #41): the contribution protocol stated clearly

Claim: a contributor reading the reference alone can tell whether a pull request on the reference is taken, whether a
fork of the reference may be its public repository, and how to contribute with no public repository of its own
(dyad-tiro's request, relayed; the-dyad-system-steward provenance #41 entry 1: "have 'steward' update the CONTRIBUTION
protocol if that wasn't clear.").

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| F1 | **The reference's README and §5 contradict each other.** | **Refuted, scoped** | The README's "a pull request a person opens here" sits under the channels repository but reads as the reference; the fault is that it reads otherwise, and §5 now says it in one sentence the README repeats. |
| F2 | **Merging the fork's pull request as-is keeps the author.** | **Survives against it** | The author is kept by cherry-pick too, but the trailers (`Link:`, `Steward-d-work:`, `Tested-by:`) change the commits, so the pull request's own commits never land unchanged: the merge point stays the steward's. |
| F3 | **A fork cannot be the sender's public bound repository.** | **Refuted** | §2 binds the repository a member names; a fork can be named, and I8 fetches at admission, so a later push to it loses nothing. |
| F4 | **Patch text in a post bypasses the licence release.** | **Refuted** | The release is per post. |
| F5 | **Another session plans these files.** | **Refuted** | No live unit named them at planning. |
| F6 | **Patch text carried in a `back-port` post is consistent with the channels' rules.** | **Confirmed** | M9 (`channels.md` §2, §4; `dmc:post-content` check 8; `dmc:backport-post` `fits`) admits code by commit or sha256 only; the patch route was dropped by plan revision 2, and a fork (F3) gives a contributor with no public repository its way in. |

**Verdict:** the claim **survives as narrowed** by F6. **Survivor:** §2's fork sentence and §5's pull-request sentence
of `../../rules/membership.md`, the same in `dmc:contribution-route`'s description and step N3 of
`../../playbooks/contribute.md`, and items 1 and 3 of the reference's README.
