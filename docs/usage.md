# Usage

## Requirements

- Windows, with Python 3.11 or newer
- [Ollama](https://ollama.com) installed and running
- Git, for the commit guard

## Install

Run these from the repository folder:

```
py -3.11 -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
ollama pull nomic-embed-text
git config core.hooksPath .githooks
```

The last line turns on the commit guard described in [Privacy](privacy.md). It is a per-clone
setting, so it must be run once in every fresh clone.

## Choose what to index

```
.venv\Scripts\recall init
```

This creates `%LOCALAPPDATA%\ProjectRecall\config.toml` and prints its path. Open it and add
one `[[sources]]` block per folder you want searchable:

```toml
[[sources]]
name = "MyProject"
path = "C:/Users/me/Projects/MyProject"
extensions = [".md"]
exclude = ["drafts/*"]
public = false
```

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Label shown in results and used to filter a search to one project |
| `path` | yes | Folder to index. A relative path is resolved against the config file's folder |
| `extensions` | no | File types to index. Default `[".md"]` |
| `exclude` | no | Glob patterns, matched against each file's path relative to `path` |
| `public` | no | `true` means the folder is already published, so the commit guard ignores its text. Default `false` |

Only the listed folders are read. Inside them, some things are always skipped:

- folders such as `.git`, `.venv`, `node_modules`, `__pycache__`, `dist` and `build`,
- files whose names look like secrets: `.env*`, `*secret*`, `*credential*`, `*token*`,
  `*password*`, `*.pem`, `*.key`,
- files larger than 200,000 bytes.

## Build the index

```
.venv\Scripts\recall index
```

The first run embeds every chunk, which takes the longest. Later runs only process files that
are new or changed, and drop files that were deleted or are no longer allowlisted. Run it
again whenever your notes change.

Check what is indexed:

```
.venv\Scripts\recall status
```

## Keep the index fresh automatically

Nothing watches your files. The index changes only when `recall index` runs, so new and
edited notes are invisible to search until then.

`scripts\nightly_index.ps1` is meant for a scheduled task. It starts Ollama if needed, runs
`recall index`, and appends one line per run to `%LOCALAPPDATA%\ProjectRecall\nightly_index.log`.

Register a task that wakes the computer at 03:00 every day (run once, in PowerShell):

```powershell
$script = "<repo>\scripts\nightly_index.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
$trigger = New-ScheduledTaskTrigger -Daily -At 3am
$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "ProjectRecall_NightlyIndex" -Action $action -Trigger $trigger -Settings $settings
```

### Going back to sleep afterwards

The index script only indexes. A second script, `scripts\sleep_after_wake.ps1`, puts the
computer back to sleep, and it does so for every scheduled task that wakes the computer,
not only this one. Register it once:

```
powershell -ExecutionPolicy Bypass -File scripts
egister_sleep_after_wake.ps1
```

That creates a task named `SleepAfterWakeTasks` that starts each time the computer resumes
from sleep. It sleeps the computer again only when all three of these are true:

- the wake was caused by a scheduled task's wake timer, not by a person;
- no wake-capable scheduled task is still running;
- nobody has signed in since the wake.

While the computer is still on the lock screen, keyboard and mouse activity is ignored, so a
pet walking over the keyboard does not keep it awake.

> **Fail-safe note: keep "require sign-in on wake" turned on.** Going back to sleep relies
> on Windows showing the lock screen after a wake (Settings > Accounts > Sign-in options >
> "If you've been away, when should Windows require you to sign in again?" set to "When PC
> wakes up from sleep"). If that is turned off, there is no lock screen to go by. The script
> then treats any keyboard or mouse use after the wake as a person at the desk, so a stray
> key press leaves the computer on until someone sleeps it by hand. Check the current
> setting with `powercfg /q SCHEME_CURRENT SUB_NONE CONSOLELOCK` (1 means sign-in is
> required).

| Situation at 03:00 | What happens |
| --- | --- |
| Computer asleep | It wakes, indexes, and goes back to sleep about a minute later |
| Computer awake (in use, or running a long job) | It indexes and stays awake |
| Woken by the task, then someone signs in | It indexes and stays awake |
| Woken by the task, keys pressed on the lock screen | It indexes and goes back to sleep |
| Computer off or hibernating | The run is skipped and happens at the next sign-in instead, without sleeping |

A computer that was already awake never resumes, so the sleep script does not run at all and
cannot interrupt a long job. Each decision is logged, with its reason, to
`%LOCALAPPDATA%\ProjectRecall\sleep_after_wake.log`.

Waking needs "Allow wake timers" enabled in the Windows power plan, and both tasks run only
while you are signed in (a locked screen is fine).

To see what the sleep script would decide without sleeping:

```
powershell -ExecutionPolicy Bypass -File scripts\sleep_after_wake.ps1 -DryRun -AssumeTimerWake
```

To remove the tasks: `Unregister-ScheduledTask -TaskName ProjectRecall_NightlyIndex` and
`Unregister-ScheduledTask -TaskName SleepAfterWakeTasks`.

## Search from the command line

```
.venv\Scripts\recall search "why did training crash"
.venv\Scripts\recall search "encoder drift" --project Rover -k 3
.venv\Scripts\recall search "worker_init_fn" --mode bm25
```

| Option | Meaning |
| --- | --- |
| `-k N` | Number of results. Default 5 |
| `--project NAME` | Search one source only |
| `--mode hybrid\|bm25\|vector` | Ranking method. Default `hybrid` |

Each result shows the source, the file path and line, the heading breadcrumb, and up to 500
characters of the chunk.

## Use it from Claude Code

Register the server once:

```
claude mcp add --scope user project-recall -- <repo>\.venv\Scripts\python.exe -m recall.server
```

Replace `<repo>` with the full path to this repository. After that, Claude Code can call two
tools:

| Tool | Arguments | Returns |
| --- | --- | --- |
| `search_notes` | `query`, `k` (default 6), `project` (optional) | The top chunks, each with source, path, line and breadcrumb |
| `list_projects` | none | Each source with its file and chunk counts |

You do not call these yourself. Ask a question about your projects and Claude decides when to
search.

Claude Code starts the server when a session starts. After changing the code, restart the
session so the server reloads. After changing notes, run `recall index`; no restart is needed.

## All commands

| Command | What it does |
| --- | --- |
| `recall init` | Create the config file if it does not exist, and print its path |
| `recall index` | Bring the index in line with the allowlisted folders |
| `recall status` | Show the index path and the size of each source |
| `recall search QUERY` | Search the index |
| `recall guard` | Check staged git changes for private content. The pre-commit hook runs this |

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `RECALL_HOME` | `%LOCALAPPDATA%\ProjectRecall` | Folder holding `config.toml` and `index.db` |
| `RECALL_EMBED_MODEL` | `nomic-embed-text` | Ollama model used for embeddings |
| `RECALL_OLLAMA_URL` | `http://127.0.0.1:11434` | Address of the Ollama server |

If you change the embedding model, delete `index.db` and re-index. Vectors from different
models cannot be compared.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `No config at ... Run recall init first` | The config file does not exist yet. Run `recall init` |
| `recall index` or a vector search fails with a connection error | Ollama is not running. Start it, then retry |
| Results begin with `(embedding model unavailable; keyword search only)` | The MCP server could not reach Ollama and fell back to keyword search. Start Ollama |
| A new note does not show up | Run `recall index`. Check the file's extension, size and name against the skip rules above |
| A commit is `BLOCKED` | A staged line matches a private note, or a database file is staged. See [Privacy](privacy.md) |
| Code changes have no effect in Claude Code | The server is still running the old code. Restart the Claude Code session |
