---
name: verk
description: Track Verk contracts, leases, checkpoints and receipts.
---

- **Pi:** From the repository directory, run `vk brief --json`. Use `vk` directly for Verk commands; Pi's Verk integration supplies the current session identity. Do not use either Python wrapper in Pi.
- **Codex:** Run `python3 <skill-dir>/scripts/verk.py --repo <repo> brief --json` using the current session. For explicit closeout, run `python3 <skill-dir>/scripts/closeout.py --help`.
- **Claude Code:** Use the same wrapper commands as Codex, adding `--harness claude-code` immediately after the script path.
