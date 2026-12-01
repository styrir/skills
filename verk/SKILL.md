---
name: verk
description: Use Verk for durable agent task tracking, resuming contracts, leases, checkpoints, proof and handoffs across local repositories. Use when the user mentions Verk, asks what work is active, or repository guidance calls for task tracking. Beads is decommissioned for this operator; do not run bd or repair or synchronize its stores.
---

# Verk

Verk is the task authority for this operator. It is a local CLI over one SQLite store, normally `~/.verk`, with no server or sync. Work is contracts with acceptance, attempts, leases, checkpoints and receipts. Use its public CLI; never edit its database or fabricate completion.

## Codex desktop

Use the bundled session wrapper for every Verk command:

```sh
python3 <skill-dir>/scripts/verk.py --repo /absolute/project/path brief --json
```

Resolve `<skill-dir>` from this skill's location. `--repo` selects the real repository, not this chat's artifact directory. Read its guidance and the brief before choosing work. The wrapper calls the installed `~/.local/bin/verk` or `verk-check` with argument arrays, preserving quoted text. It uses the host's `CODEX_SESSION_ID` as `VERK_SESSION` and stamps `VERK_ACTOR=codex:<session>` or `codex:<session>/<thread>` when `CODEX_THREAD_ID` differs. If the host provides only a thread ID, the wrapper uses it as the session ID. It does not act as the operator. If identity or the executable is missing, stop and report it; do not silently call the CLI as the operator.

This is a chat workflow, not a persistent side panel or an edit-enforcement hook. The packaged plugin adds an opt-in Stop follow-up for explicitly requested closeouts. Read [desktop integration](references/desktop.md) when changing hooks, packaging a plugin, comparing Claude Code/Pi integration, or diagnosing discovery.

The wrapper serves two routes only: Codex desktop, and the explicit Claude Code closeout (pass `--harness claude-code` to the closeout helper, with `CLAUDE_CODE_SESSION_ID` from the actual Claude session). Everywhere else, use `verk` itself: Pi, Claude Code's own shell, Codex CLI and reviewer sessions get their identity from their own integration, and the wrapper never supplies one.

The wrapper never overwrites another principal. It refuses, before running anything, when the environment shows another harness's session variable or marker (for example `PI_CODING_AGENT`, `CLAUDE_CODE_SESSION_ID` under Codex, `CODEX_THREAD_ID` under Claude), when `VERK_ACTOR` or `VERK_SESSION` already names a different principal (equal or absent values are fine), or under `VERK_REVIEWER=1`. A refusal is not a failure to work around: run `verk` directly where your harness supplies your identity. Neither route accepts an operator or reviewer role. Claude pending markers have their own harness prefix.

## Work lifecycle

Use the wrapper with these Verk arguments; replace example IDs with IDs returned by the CLI.

- Orient: `brief --json`; use `brief --all --json` only when cross-project work matters. Inspect the chosen contract with `view vk-123 --json`. In an unbound repository, preview with `setup` and follow the [setup boundary](#operator-boundaries) below.
- Start before editing: `start vk-123 --json`. Resume the existing contract when it matches. For new authorized work, `add "Concrete outcome" --kind code --accept "Observable acceptance" --start --json`. Keep a stable `--idempotency-key` for a retried write; after an uncertain result, inspect state before retrying.
- When the approved delivery policy names a PR target, bind the existing PR with `pr vk-123 --url https://github.com/owner/repo/pull/17 --json`. Use `pr vk-123 --json` to inspect its recorded identity. The delivery worker verifies the merge separately.
- Keep scope current: `set vk-123 --accept "Updated acceptance" --if-version N`; `need vk-123 vk-122` for a prerequisite. `drop` withdraws work only when the user or current scope authorizes that withdrawal.
- When pausing or handing off: `checkpoint --next "Exact next step" --open "Unresolved question" --decided "Decision and basis" --json`. This releases the lease; `--keep` retains it. Omitted open/decided lists carry forward; use `--open=` or `--decided=` to clear them. An ordinary conversational reply is not necessarily yielding work.
- Ask the operator only about a decision they alone can make (product, legal, money, credentials, or something that can't be undone): `ask "Question" --clears-when "Condition" --blocks vk-123 --json`, or `--about vk-123` when work can continue. Ask once, with the options and your recommendation. Decide anything else yourself from the evidence.
- Attach document evidence with checkpoint `--proof repo-relative-path-or-url`. File proof must be inside the actual repository, committed at HEAD and unchanged. Uncommitted or external reports belong in the checkpoint text as pending evidence, not in --proof. Proof does not manufacture a receipt or replace a required check.
- Code checks: inspect the contract's approved policy, then use wrapper `check test --id vk-123` (the `check` wrapper route calls `verk-check`). Required check names come from `view`, never a guessed command. Evidence requires a committed, clean worktree. Preserve unrelated changes; if a clean tree or commit is unavailable, run appropriate raw tests, report their result separately and checkpoint the proof gap. Do not label the contract satisfied without a Verk receipt.

If a lease lapses, re-read the contract and explicitly `start` it again before editing. Do not infer a live lease from a prior successful call. Existing repository publication rules and the user's current instructions still govern commits and pushes; Verk does not add publication authority.

## Close ready work

Before implementation, identify which acceptance clauses need source checks,
installed behavior, live interaction or operator confirmation. Record evidence
as it is observed, including failures and remaining limits. Before review,
commit a concise qualification record for every non-source acceptance clause:
diagnosis and basis, source revisions/check results, installed artifact identity,
observed live results, separately labeled operator confirmations, and unresolved
limits. Do not copy raw captured content, screenshots, secrets or private paths.
The independent reviewer must receive this record at the reviewed revision;
chat-only claims and a passing unit test are insufficient for live acceptance.
Use the [qualification evidence guide](references/qualification.md) to collect it.

After committing and checking the work, run:

```sh
python3 <skill-dir>/scripts/closeout.py --repo /absolute/project/path --id vk-123 --qualification path/to/committed/qualification.md --wait 30
```

For acceptance confined to source behavior, explicitly use `--source-only`
instead, with `--proof path/to/committed/file` for review-only code. The helper
requires this choice before submitting ready work; it does not guess from prose.

The helper runs approved checks unless a current-HEAD review already covers them through `verk-check`, or attaches committed path proof when the current policy is review-only, then calls `reconcile`. An empty checks list is valid: it does not prevent independent review or a receipt. Do not invent a check, change policy, or approve your own review to close work.

Successful approved check names and the unchanged source revision are checkpointed
before reconcile so the reviewer receives their results. Existing unresolved items
remain in the checkpoint; completed checks do not clear other acceptance gates.

Codex uses its own review-completion adapter behind the same foreground command
and Stop entrypoint. It preserves a pending request and continues the model at
Stop until receipt/repair, rather than reporting pending as completed. When the
operator delegates automatic goal completion, add `--delegate-approved-goals`;
Codex records that delegated action only after a matching independent approval.
Read [Codex review completion](references/codex-review-completion.md) for scope,
authorization, report validation and the native Stop contract. Claude retains
its separate behavior. Never ask the operator to run terminal review commands: when a review is theirs to answer, the action comes from Verk's own notice.

Read the structured outcome. `receipt` names a receipt covering current HEAD. `review_pending` means the existing independent reviewer still has work; wait or inspect the review, repair findings and request closeout again. `needs_action` and command errors remain unfinished; an open review whose reviewer failed or could not assess reports `needs_action`, because no verdict is coming by itself. Exit 3 means pending/action needed, not success. Tests, commit, source publication, installation and live acceptance remain separate evidence.

The declaration and committed proof paths are recorded in Verk before checks or review.
Only the latest pending explicit request leaves a session-scoped marker in `~/.cache/verk-closeout/`. A newer pending closeout supersedes the previous hook request; Verk retains both tasks. The plugin Stop hook consumes it once, refuses changed/dirty work and reports the current result. It never runs tests at Stop, changes policy or starts a permanent service. Codex alone may complete an explicitly delegated, independently approved goal through its adapter; the other harness routes do not inherit this behavior. Codex's Stop also reads the author's brief `exceptions`, with or without a request, and relays each operator-waiting review or delivery entry's `action` verbatim once per decision or landing and state; `not_assessed` reviews in JSON are not operator work (a read only: no reconcile or closeout; a reviewer launch gets nothing). Otherwise ordinary turns with no request do nothing. Hook trust is the operator's action; if the host has not loaded/trusted the hook, use the foreground helper and report that qualification limit. The marker/result files are disposable requests and observations; Verk remains the authority.

## Reviews and rejections

A rejection is yours to resolve. Read the findings (`view vk-d123 --json` and its report), fix them in your change, commit, and prove the work again: the passing checks or proof take it back to review. Don't ask the operator to approve, answer or supersede a review, and don't hand them a rejection to judge. If the same findings keep coming back, report a measured blocker rather than an approval request.

A conflict with the integration ref is also yours. When `view` or `reconcile` reports an author-owned conflict, or a PR head behind its base, don't retry delivery or ask the operator. Release any lease you hold, then run `start vk-123 --attempt <attempt>` from the work branch to withdraw the landing. Merge the named integration ref into the branch, resolve and commit, and update a bound PR without force-pushing. Then run the approved checks (or attach committed path proof when none applies) for fresh review.

A review waits on the operator only when `brief` lists it under "waiting on the operator" (reviews the policy keeps from the reviewer agent; a reviewer that fails or can't assess the work is reported to you separately, as no verdict coming). `view` of an open review says what it waits on: the reviewer agent, the operator (and why), or nothing when it cannot be assessed. Its `responsible` field names the operator for every review, so it doesn't tell you. Tell the operator only about reviews waiting on them. Wait for a verdict only while a reviewer is working; if no verdict is coming, inspect the reason and address it if possible.

## Operator boundaries

The author wrapper refuses `answer`, `bind`, `snapshot`, `migrate`, `setup --delegate`, and unmarked `setup --apply`. Changes to existing policy (including delivery grants), review modes and standing delegation remain operator-only. The separate, explicitly authorized Codex goal-completion route is not a general `answer` command or reviewer identity. This wrapper does not serve designated reviewer sessions.

Preview with `setup` (`setup --json` returns `delegatedCommand` and `approveCommand`). When Verk offers `cd … && vk setup --delegated … --apply <plan>`, run that command as the same author session. In the wrapper, pass the printed `cd` directory as `--repo` and forward the arguments after `vk` unchanged, including the plan. Verk rechecks live delegation, first-policy eligibility and the plan before applying. If no delegated command is offered but an approval command is, give the operator that exact command. If neither is offered, there is nothing to apply; check the preview for any blockers.

Beads guidance in older AGENTS files is stale for this operator. Do not run `bd`, Dolt recovery/sync, automatic imports or a competing tracker. Preserve legacy evidence; use Verk's current binding and policy. Report actual refusals and their next step without bypassing them.
