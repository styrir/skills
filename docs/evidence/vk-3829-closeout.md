# vk-3829 closeout qualification

The original docs-only change had no applicable checks. The foreground helper
still invoked the producer and stopped on `not required`. On a replacement
commit, the same refusal could recur because the first policy view described
an older submission. With committed path proof, the helper binds it to the new
revision and refreshes applicability. A check-backed retry can proceed without
path proof. Until current scope is visible, the helper accepts only the
producer's exact preflight refusal, which occurs before a skipped command can
run. A check that actually runs still has to pass and be admitted at HEAD.

Built the Codex plugin with `scripts/package-codex-plugin.py` from Verk commit
`a70c85a83ada8b1a4a43b4d6a4ae688be34d9fe3`, using this checkout's `verk/` as
`--skill` and a fresh scratch directory as `--output`. The native manifest
reports version `0.2.6` and points to `./hooks/closeout.json`.

| Artifact | SHA-256 |
|---|---|
| `skills/verk/scripts/closeout.py` | `c03cbd10c3ec9dab6ed8c5d1366d573066f3bfc806c8b4fa6de9e888ed152369` |
| `skills/verk/scripts/test_closeout.py` | `a0ffd43251386e1b548ec05a0a6e4a6834dbcf80748e64fbe7e23cada132231c` |
| `.codex-plugin/plugin.json` | `e689f445669adbd92a80a1b1e9be3df1f1a3ac39de45b928b6ab33411f0832be` |
| Sorted file manifest (20 files) | `0e4ef91ecc1bac2b8a7f5a05dc205e829b4c82e07b9c9f1a947b8a88c6f531d1` |

The file manifest has one `sha256`, two spaces, and a package-relative POSIX path
per line, sorted by path with an LF after every line. The packaged helper and
regression file matched the source files byte for byte.

Ran five `unittest` cases from the generated package's `skills/verk/scripts`
directory. All passed. The scoped fixture used the installed Verk executable
with an isolated repository and disposable store.

- `test_scoped_checks_submit_docs_only_and_mixed_changes_for_review` covered a
  fresh docs-only submission, a docs-only retry, and a mixed retry. Both retries
  started with the prior revision's applicability and reached review at the
  new HEAD with only the required producer calls.
- `test_scoped_retry_without_path_proof_uses_current_producer_applicability`
  started with one admitted check and one failed check on the prior revision.
  The replacement reached review without path proof only after both required
  checks were admitted at HEAD. The skipped command's marker was absent.
- `test_scope_refusal_does_not_mask_an_executed_check_failure` confirmed that a
  failure containing scope-like output still stops closeout.
- `test_scoped_skip_for_an_older_revision_does_not_skip_the_current_check`
  confirmed an older skip cannot suppress a current obligation.
- `test_required_checks_use_only_the_approved_producer` covered admitted
  evidence at HEAD and confirmed a required producer failure stops closeout.

This verifies the generated package and its foreground closeout. Desktop
installation and Stop-hook dispatch were outside this qualification.
