# vk-3829 closeout qualification

The original docs-only change had no applicable checks. The foreground helper
still invoked the producer and stopped on `not required`. On a replacement
commit, the same refusal could recur because the first policy view described
an older submission. The helper now submits the committed path proof and reads
the replacement revision's applicability before dispatching any check.

Built the Codex plugin with `scripts/package-codex-plugin.py` from Verk commit
`a70c85a83ada8b1a4a43b4d6a4ae688be34d9fe3`, using this checkout's `verk/` as
`--skill` and a fresh scratch directory as `--output`. The native manifest
reports version `0.2.6` and points to `./hooks/closeout.json`.

| Artifact | SHA-256 |
|---|---|
| `skills/verk/scripts/closeout.py` | `28048cc674f74d159377f8153cb49733ee8a5db1f3a5fd3c2b49f8ae0e27b67b` |
| `skills/verk/scripts/test_closeout.py` | `707e484a71e158aff62438fd25d585226c39718bc2b19fd5cbb6592ee56fd52f` |
| `.codex-plugin/plugin.json` | `e689f445669adbd92a80a1b1e9be3df1f1a3ac39de45b928b6ab33411f0832be` |
| Sorted file manifest (20 files) | `810621eebbf8c2bb46cdbcf91a8cbfec2c04a801076bb09370d8123ad007564a` |

The file manifest has one `sha256`, two spaces, and a package-relative POSIX path
per line, sorted by path with an LF after every line. The packaged helper and
regression file matched the source files byte for byte.

Ran three `unittest` cases from the generated package's `skills/verk/scripts`
directory. All passed. The scoped fixture used the installed Verk executable
with an isolated repository and disposable store.

- `test_scoped_checks_submit_docs_only_and_mixed_changes_for_review` covered a
  fresh docs-only submission, a docs-only retry, and a mixed retry. Both retries
  started with the prior revision's applicability and reached review at the
  new HEAD with only the required producer calls.
- `test_scoped_skip_for_an_older_revision_does_not_skip_the_current_check`
  confirmed an older skip cannot suppress a current obligation.
- `test_required_checks_use_only_the_approved_producer` covered admitted
  evidence at HEAD and confirmed a required producer failure stops closeout.

This verifies the generated package and its foreground closeout. Desktop
installation and Stop-hook dispatch were outside this qualification.
