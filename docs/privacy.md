# Privacy

Project notes hold things that should not become public: unfinished ideas, private plans,
details about other people. ProjectRecall indexes such notes, and its code is meant to be
shareable. This page explains how the two are kept apart, and where the protection ends.

## The rule

The repository holds code and invented sample notes. Real notes, anything derived from them,
and the list of folders being indexed stay outside it.

## What is stored where

| Thing | Location | In the repository? |
| --- | --- | --- |
| Source code, tests, docs | The repository | Yes |
| Invented sample notes and eval questions | `sample_corpus/`, `eval/` | Yes |
| Your allowlist | `%LOCALAPPDATA%\ProjectRecall\config.toml` | No |
| The index (note text, vectors, line hashes) | `%LOCALAPPDATA%\ProjectRecall\index.db` | No |
| Your notes themselves | Wherever you keep them | No. They are read, never copied or changed |

## What leaves the machine

| Step | Leaves the machine? |
| --- | --- |
| Reading and chunking notes | No |
| Computing embeddings | No. Ollama runs the model locally, at `127.0.0.1` |
| Storing and searching the index | No. It is a local SQLite file |
| Serving results to an MCP client | **Yes, for the chunks returned.** See below |

When Claude Code calls `search_notes`, the returned chunks become part of that conversation,
and the conversation is sent to the model provider like everything else in it. This is the
point of the tool, and it is the one place where note text leaves the machine. Only the few
chunks returned for a query are sent, never the whole index. To keep a folder out of
conversations entirely, leave it off the allowlist.

## Layers of protection

### 1. Allowlist-only indexing

Nothing is indexed unless its folder is listed in `config.toml`. There is no "index
everything under this drive" mode. A folder you never list is never opened.

### 2. Secret-looking files are always skipped

Inside allowlisted folders, files named like `.env*`, `*secret*`, `*credential*`, `*token*`,
`*password*`, `*.pem` or `*.key` are skipped whatever the config says. So are files over
200,000 bytes and folders such as `.git` and `node_modules`.

This check goes by file name only. A password pasted into an ordinary notes file will be
indexed like any other text.

### 3. Private state lives outside the repository

The config and index are in `%LOCALAPPDATA%`, a different folder tree from the repository.
`git add .` cannot pick them up, because they are not there.

### 4. `.gitignore`

As a second line of defense the repository ignores `*.db`, `*.sqlite`, `*.sqlite3`, `*.npy`
and a top-level `config.toml`, in case one is ever copied in.

### 5. The commit guard

A pre-commit hook runs `recall guard` before every commit and refuses the commit if either
check fails.

**File types.** Any staged file ending in `.db`, `.sqlite`, `.sqlite3` or `.npy` is blocked.

**Note text.** When a private source is indexed, every line of 40 characters or more is
normalized (lowercased, whitespace collapsed) and its hash is stored in the index. The guard
hashes each added line of the staged changes the same way and blocks the commit on any match.
This catches the realistic accident: pasting a real note into the README, a test, or an eval
question while trying something out.

Sources marked `public = true` in the config are exempt, because their text is already
published. The sample corpus is marked this way.

### 6. The server opens no port

The MCP server communicates over stdio with the process that started it. Nothing else on the
machine or network can query it.

## What the guard does not catch

The guard is a safety net, not a guarantee.

- **Reworded text.** It matches whole lines after normalizing case and spacing. A paraphrase,
  or part of a line, passes.
- **Short lines.** Lines under 40 characters are not hashed, since short lines such as
  "## Status" would cause constant false alarms.
- **Notes that are not indexed.** It only knows about text in the private index. If the index
  is missing, it says so and checks file types only.
- **Stale index.** A note written after the last `recall index` is unknown to it.
- **A clone without the hook.** `git config core.hooksPath .githooks` must be run in each
  clone. `git commit --no-verify` also bypasses it.

Reading the staged changes before committing is still worthwhile, and before the first push
of a repository especially.

## Checklist before publishing

- [ ] `git config core.hooksPath` prints `.githooks`
- [ ] `recall index` has been run recently, so the guard knows your current notes
- [ ] `git status` shows no database or config files
- [ ] The README, docs, tests and eval questions mention only the invented sample projects
- [ ] The diff has been read by a person
