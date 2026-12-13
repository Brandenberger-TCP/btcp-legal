# AUTOSYNC: how this repository stays in sync with GitHub

**For any AI or person working in this repository: Claude, Claude Code, ChatGPT, Codex, the dot agent, or a human.
Read this before you change anything.** This file is identical in every one of Mason Brandenberger's repositories.
Mason (2026-12-13): *"I want to be able to use any AI models, open up new threads, and use existing threads. None of
it matters because it's always keeping things up to date, and I don't have to even be notified about any of it
because it's happening automatically."* The only exception is a change to the rules (§5).

## 1. GitHub is the shared memory

No AI remembers another AI's thread. They all read and write the same repositories, so whoever picks up next
continues from the same point. Platform memory and project files are a cache; nothing may exist only there.

- **Which repository:** `ROUTING.md` in `RTEOS/Mason-AI-Intelligence`. Decide from it; never ask Mason.
- **How AI works with Mason** (style, rules, learnings): `RTEOS/Mason-AI-Intelligence`, starting at `START-HERE.md`.

## 2. Start and finish (every thread, every AI)

1. **Start:** read the target repo's current-state file (`STATE.md`, `NOW.md` or `CURRENT.md`, as `ROUTING.md`
   names it), then its open pull requests: drafts labelled `wip` are unfinished work from other threads; anything
   labelled `needs-ai` (§4) is yours to fix first.
2. **As you go:** save decisions, finished documents and meaningful progress to the repo (§3). Do not wait to be
   asked and do not ask permission to save.
3. **Finish** (or when the thread goes quiet): update the state file with what changed and what is next, and mark
   finished pull requests ready.

## 3. How to save

**A. Tools with git (Claude Code, Codex, the Mac):**
1. Never commit to `main`. One branch per piece of work (Claude Code: a worktree), named `claude/<topic>`,
   `codex/<topic>` or `chatgpt/<topic>`. Bring it up to date with `main` before starting.
2. Commit and push as you go; unfinished work belongs on the branch.
3. One pull request per branch: a draft titled `[auto-sync] <what>` (labels `auto-sync`, `wip` if you can add them).
4. **Mark it ready when a coherent piece is done** (`gh pr ready <n>` or the "Ready for review" button), or when
   Mason says "merge it", "I'm done", "ship it". "Done" means safe for other threads to build on, not that the whole
   project is finished. Never ask Mason to merge ordinary work.

**B. Chat apps without git (ChatGPT, the dot, claude.ai) through a GitHub connector:**
- A record, note, log entry, capture or state-file update (one file, not a held path): write it straight to `main`
  with the file's current SHA, then read it back to confirm. Prefer one file per entry (`log/`, `captures/`)
  so writers do not collide.
- Anything larger (several files, code, rewriting a document): create a branch `chatgpt/<topic>` or
  `claude/<topic>`, commit there, open a pull request titled `[auto-sync] <what>`, and leave it as a draft until
  done; then mark it ready.
- If the repo's own `CLAUDE.md` is stricter (BTCP's is), it wins.

**Always:** end commit messages with `Platform:`, `Thread:` and `Source:` lines (see Mason-AI-Intelligence
`ARCHITECTURE.md` §2). Never commit secrets (API keys, tokens, passwords, private keys). Full meeting and client
transcripts are allowed in private repositories (Mason, 2026-12-13), never in a public one (`btcp-legal` is public).

## 4. What the automatic sync job does (on Mason's Mac Studio, every 5 minutes, every repo in `~/Projects`)

| Situation | Action |
|---|---|
| A branch folder has uncommitted changes untouched for 10 minutes | Commits them as `WIP autosave`, pushes |
| Edits were made directly in the `main` folder | Snapshots them to `autosave/main-<computer>` (folder untouched), draft PR |
| A pushed branch is ahead of `main` with no PR | Opens a draft PR labelled `auto-sync`, `wip` |
| A new PR titled `[auto-sync]` or on a `claude/`, `codex/`, `chatgpt/` branch | Adopts it (adds `auto-sync`) |
| A PR labelled `auto-sync` is marked ready | Merges it to `main` (merge commit, revertible) |
| ...it touches a held path (§5) | Labels it `needs-mason`; does not merge |
| ...it conflicts with `main`, or a branch differs from GitHub | Labels it `needs-ai`; the next AI working in the repo fixes it (§2.1). Mason is not told. |
| `main` on GitHub moved | Fast-forwards the local `main` folder |
| A diff looks like it contains a secret | Does not push it; notifies Mason (security) |
| A file is over 50 MB, or a transcript-like file in a public repo | Leaves it out; logs it |

Every Monday Mason gets one email listing PRs waiting on him and drafts idle 7+ days. Nothing is deleted automatically.

## 5. Held paths: the only things that come to Mason

Changes to how the system operates. Default list (a repo can add more in `.autosync.conf`, one `held=<regex>` per line):

- `CLAUDE.md`, `AGENTS.md` (anywhere); `AUTOSYNC.md`, `.autosync.conf`, `ROUTING.md`, `START-HERE.md`
- `.claude/hooks/`, `.claude/settings*.json`, `.github/workflows/`
- `00-governance/`, `governance/`, `decisions/`, `baseline/`

For those, tell Mason the PR number and, in one line, what rule it changes. He can answer "merge it" in any chat,
and the AI he says it to merges it. Everything else merges without telling him.

## 6. Controls

- Pause everything: `touch ~/.autosync-paused`. Resume: `rm ~/.autosync-paused`. Log: `~/Library/Logs/repo-autosync.log`.
- Undo an automatic merge: `gh pr revert <number>`.
- Source of the job and this file: `tools/autosync/` in `Brandenberger-TCP/BTCP`. Install on a Mac:
  `bash ~/Projects/BTCP/tools/autosync/install.sh`. Turn off for one repo: `enabled=false` in its `.autosync.conf`.
