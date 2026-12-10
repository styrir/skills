---
summary: "Codex closeout and explicit delegated completion."
read_when:
  - "Maintaining the Codex review-completion adapter."
---

# Codex review completion

Codex owns this workflow in `scripts/codex_closeout.py` and
`scripts/codex_review.py`. The shared helper dispatches only the Codex entrypoint;
its common functions and the Claude route are unchanged. Verk core/store/policy
and independent-reviewer code are not modified. Each other harness must own its
own enforcement using its own events.

## Ready work and Stop

Use the normal closeout command with committed qualification or source-only
scope. Codex retains an explicitly pending request until a receipt. Its native
Stop response is `decision: "block"` with `reason` asking the model to continue
review/repair. It does not merely warn and then discard the reminder. Repeated
continued Stop events retain the request; a receipt removes it. Without a pending request, Codex Stop can still read the author's brief to relay operator exceptions. It does not relay answer actions for `not_assessed` reviews. Stale/dirty work is not submitted: the continuation asks the agent
to re-qualify at current HEAD, unless Verk's current receipt already covers the
recorded revision, which clears the request. No tests run at Stop and no new
daemon is created.
User interruption is a host event and remains effective; this is completion
workflow enforcement, not protection against a malicious same-user process.

Each blocked Stop costs a model turn, so blocking is limited. After
`MAX_BLOCKED_STOPS` (3) consecutive blocks on an unchanged result for the same
contract and revision, Stop stops continuing and reports the closeout as
unresolved in a `systemMessage`. The third block tells the agent to say so in its
final message. This doesn't accept anything: the request stays and no receipt is
implied. A changed result or a new revision blocks again from one, and a later
Stop that finds a receipt still clears the request. Foreground `complete`,
`recover` and closeout reruns don't restart the count unless Stop then sees a
different result. A result that keeps changing keeps blocking, including one whose
error text varies. At that limit a session usually ends before a slow independent
review does; rerun closeout once the verdict is in.

The native Stop command/timeout need not change. Refresh the installed package
from this source using the existing packager and plugin add route. Preserve hook
trust; do not edit trust hashes. Handler tests and real host dispatch are separate
observations. [Official Codex hooks documentation](https://learn.chatgpt.com/docs/hooks#stop)
describes the native continuation response.

## Missing checkout

If the recorded checkout is gone, Stop does not reconcile, run checks or complete
anything. It makes one read of `verk view` only from the directory selected with
`VERK_CLOSEOUT_READ_DIR`; the host's cwd and home are never inferred as a selection.
That directory gains no authority. Only the receipt named by the current
`view.proof`, matching the request's contract, project, revision and artifact,
clears the request; a historical entry at the same revision does not. With no
selected directory, or no such receipt, the request stays, Stop keeps blocking
with `needs_action: checkout_missing`, and unchanged diagnostics shrink to a
one-line count. `closeout.py recover --repo <dir> --id <contract>` is the same
read with the directory selected in the foreground. User interruption is not
acceptance.

## Explicit operator delegation

When the operator asks Codex to finish reviews automatically, use
`--delegate-approved-goals` with foreground closeout. That authorization is copied
into this session's pending request for Stop follow-through. It is not inferred
from a passing test or generic permission to edit code.

Stop and foreground closeout follow the delegation; `closeout.py complete --id <contract>` is the
explicit route to the same step. `closeout.py observe` never takes it, even with delegation recorded.

This route handles goal-completion reviews only. The independent reviewer still
judges the exact target. Codex reads only the installed reviewer's existing
owner-controlled report and verdict manifest, never an arbitrary author report.
It requires matching decision/contract/revision, a successful final approval,
matching report length and Reviewed marker, current acceptance/subjects/project,
satisfied children/prerequisites and the reviewed child receipts. Missing or
failed review stays pending; rejected, stale or altered review cannot approve.

After rechecking the decision and clean HEAD, the adapter uses the existing
public `answer --report` CLI as the OS operator **under the user's explicit
delegation**. The resolution records the actual Codex session, delegation and
independent report SHA-256. This is an operator-delegated completion, not an author
review or impersonation of the independent reviewer. Core still validates the
answer and issues the receipt through normal reconciliation. No policy/review
mode, bindings, stores, checks or receipt rules are changed. Normal `verk.py`
commands remain author-only; this route exposes no arbitrary answer/setup/policy
operation and refuses another operator or harness.

For this operator, the 2 November 2026 instruction explicitly authorizes automatic
review completion in the Codex adapter. Apply this route to completed independent
goal reviews without sending terminal chores back to the operator. Other kinds
continue through Verk's existing independent reviewer.
