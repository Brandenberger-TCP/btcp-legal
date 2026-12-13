# AUTOSYNC: how this repository stays in sync with GitHub

**For any AI or person working in this repository: Claude, ChatGPT/Codex, Cursor, or a human. Read this before
you change anything.** This file is the same in every one of Mason Brandenberger's repositories. The rule, in
Mason's words (2026-12-13): keep GitHub up to date even when work is unfinished; automate everything; come to
Mason only when a change would alter the rules the repository operates by.

## 1. The model in one picture

```
main  ............ finished work only. Always matches GitHub.
 ├─ <your-branch>  one branch per piece of work (one per session/thread). Pushed continuously.
 │    └─ draft PR, label "wip"      = the item is OPEN / PENDING
 │    └─ PR marked ready            = the item is DONE  -> merged to main automatically
 └─ autosave/main-<computer>        unsaved edits made directly in the main folder (safety net only)
```

The list of open **draft** pull requests on GitHub is the open/pending items board.

## 2. What you (the AI or person doing the work) must do

1. **Never work on `main` directly.** Start a branch for each piece of work (in Claude Code: a worktree). Before
   starting, bring your branch up to date with `main`.
2. **Commit and push as you go.** You do not have to finish first. Unfinished work is expected on a branch.
3. **Keep one pull request per branch.** If none exists, open it as a draft with labels `auto-sync` and `wip`:
   `gh pr create --draft --label auto-sync,wip --title "WIP: <what>" --body "<what and why>"`.
   **If your tool cannot add labels or open drafts** (Codex, ChatGPT, a web UI): put `[auto-sync]` in the PR title,
   or name the branch `codex/...` or `claude/...`; the job adopts it. Open it as a draft if you can; if you can
   only open a normal PR, open it only when the work is done (a normal PR means "ready").
4. **Mark it ready when the work is done:** `gh pr ready <number>`. Use judgment: "done" means a coherent piece
   is complete and safe for other threads to build on, not that the whole project is finished. Mark it ready
   also whenever Mason says so ("merge it", "I'm done", "ship it"). Do not ask Mason to merge it himself.
5. **Do not merge rule changes yourself.** If the branch touches a held path (§4), leave it for Mason and tell him
   the PR number and, in one line, what rule it changes.
6. **Never commit secrets** (API keys, tokens, passwords, private keys). Use the password manager or a git-ignored
   `.env`. Full meeting and client transcripts **are** allowed in private repositories (Mason, 2026-12-13); never
   in a public one.

## 3. What the automatic sync job does (so nothing depends on Mason)

On Mason's Mac, `repo-autosync.sh` runs every 5 minutes over every repository in `~/Projects`:

| Situation | Action |
|---|---|
| A branch folder has uncommitted changes untouched for 10 minutes | Commits them as `WIP autosave` and pushes |
| Edits were made directly in the `main` folder | Snapshots them to branch `autosave/main-<computer>` (folder untouched), draft PR |
| A pushed branch is ahead of `main` and has no PR | Opens a draft PR labelled `auto-sync`, `wip` |
| A new PR titled `[auto-sync]` or on a `codex/`/`claude/` branch | Adds the `auto-sync` label (adopts it) |
| A PR labelled `auto-sync` is marked ready | Merges it to `main` (merge commit, revertible) |
| ...and it touches a held path (§4) | Labels it `needs-mason`, notifies Mason, does not merge |
| `main` on GitHub moved | Fast-forwards the local `main` folder |
| A diff looks like it contains a secret | Does not commit or push it; notifies Mason |
| A file is over 50 MB | Leaves it out; notifies Mason |
| Public repository and a transcript-like file | Leaves it out; notifies Mason |

Every Monday Mason gets one email listing draft PRs idle 7+ days and PRs waiting on him. Nothing is ever
deleted automatically.

**Working somewhere the job does not run** (Codex, a cloud session, another computer): do §2 yourself (commit,
push, PR as in §2.3, mark ready when done). The job merges it the next time it runs on Mason's Mac.
**ChatGPT chat (not Codex) usually cannot push to GitHub.** It can read this file; for changes, use Codex or
Claude, or give the change to one of them.

## 4. Held paths: the only things Mason merges

The default list (a repository can extend it in `.autosync.conf`, one `held=<regular expression>` per line):

- `CLAUDE.md` and `AGENTS.md`, anywhere: standing rules for AI agents
- `AUTOSYNC.md` and `.autosync.conf`: this rule itself
- `.claude/hooks/`, `.claude/settings*.json`: what enforces the rules
- `.github/workflows/`: automation that runs on GitHub
- `00-governance/`, `governance/`, `decisions/`: authority and decision records

Everything else merges automatically once marked ready.

## 5. Controls

- Pause everything: `touch ~/.autosync-paused`. Resume: `rm ~/.autosync-paused`.
- Log: `~/Library/Logs/repo-autosync.log`.
- Undo an automatic merge: `gh pr revert <number>`.
- The job's source: `tools/autosync/` in the BTCP repository (`Brandenberger-TCP/BTCP`). Install or update on a
  Mac: `bash ~/Projects/BTCP/tools/autosync/install.sh`.
- Turn the job off for one repository: add a line `enabled=false` to its `.autosync.conf`.
