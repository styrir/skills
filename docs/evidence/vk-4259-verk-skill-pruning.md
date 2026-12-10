# Verk skill text and installed-package qualification

Both blinded ablations selected the empty repository root. In the harder study all three operational workers offered the skill alone read all 12,971 bytes; they tied the empty-root workers at 10/10. The optional skill catalog added 79 initial tokens in that controlled Sol 6.2 medium runner. The studies tested two coding tasks in the first round and one coding and one operations task in the second.

## Text removed from the shipped skill

| Path | Before bytes | After bytes | Disposition |
|---|---:|---:|---|
| SKILL.md | 12,971 | 326 | Kept discovery metadata, session wrapper entry point, closeout help and Claude harness selection. |
| references/check-result-handoff.md | 897 | 0 | Moved original validation record to docs/evidence/verk-skill-history. |
| references/claude-helper-validation.md | 1,115 | 0 | Moved original validation record to docs/evidence/verk-skill-history. |
| references/closeout-validation.md | 2,200 | 0 | Moved original validation record to docs/evidence/verk-skill-history. |
| references/codex-review-completion.md | 5,421 | 0 | Moved to docs/agent-guidance for maintainers. |
| references/codex-review-validation.md | 5,380 | 0 | Moved original validation record to docs/evidence/verk-skill-history. |
| references/desktop.md | 7,127 | 119 | Retained the required package member with the hook entry point and operator trust boundary. |
| references/final-qualification.md | 1,463 | 0 | Moved original validation record to docs/evidence/verk-skill-history. |
| references/qualification.md | 1,451 | 0 | Moved to docs/agent-guidance for maintainers. |

Total skill Markdown fell from 38,025 to 445 bytes. The old entrypoint sections covered desktop identity, contract lifecycle, closeout, review/rejection and operator boundaries. The shorter entrypoint delegates command behavior to the existing executable wrappers. Seven documents moved out of the shipped skill; five historical records retain their exact file contents.

## Matched context measurement

Fresh Sol 6.2 medium sessions received the same prompt and tool schemas. The first accepted provider request carried no catalog, only a catalog entry, or that catalog entry plus the entire skill at the same path. Counts include cache-read tokens. The full-text condition measures first-input text under controlled injection; actual sessions can read partial bodies or repeat content later. Reference-file bytes are on-demand disk size.

| Snapshot | Catalog increment | Further increment for full entry | Combined increment |
|---|---:|---:|---:|
| owner | 79 | 2718 | 2797 |
| linked | 79 | 3735 | 3814 |
| claude | 79 | 1923 | 2002 |
| new | 23 | 92 | 115 |

Owner is the 0.5.8 source and original Codex cache. Linked is the pre-existing working skill. Claude is its older same-version cache. New is the rebuilt source. The UI metadata and all wrapper scripts are byte-identical to their owning release sources.

## Qualification

Built with the installed Verk source b855bf181dd346495bdab6217e1fc406c3736cf8 and the pruned skill tree. Verified both marketplace and host-cache skill directories against the owner byte for byte. All 117 installed Python wrapper and closeout tests passed. Dispatched both installed Codex Stop commands and the installed Claude SessionStart and Stop commands in a disposable, bound Verk store. Codex app-server discovery listed the two enabled handlers; its trust status at initial verification was modified. Host trust is an operator action.

No production workflow or hook implementation was removed. The staged skill tree is `b2da76d4d8dacedb0734f9f3782788e0bc8e3c81`.
