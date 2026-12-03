# Worker agents

How routine port work is handed to free models, one written task at a time,
while one orchestrator keeps the decisions, the review and the commits.

## The loop

1. The orchestrator writes a brief from `playbooks/task-template.md`: the
   ticket, the exact edit, what not to do, the expected output, the commands
   to verify. A brief that needs judgement is not ready to hand over.
2. `dispatch.sh <agent> <task.md>` runs a worker on the first free model that
   answers, in its own worktree (`../polish-agents/<name>`, branch
   `agent/<name>`), in its own conversation.
3. The worker ends with a `## REPORT` block. It never commits or pushes.
4. The orchestrator reads the diff, runs the gates (`make re`, the golden
   category, `norminette`), fixes or rejects, and commits.

## Pieces

| File | Role |
|---|---|
| `dispatch.sh` | worktree, memory gate, model fallback, time limit |
| `models.txt` | free tool-capable OpenRouter models, in fallback order |
| `refresh_models.sh` | regenerates `models.txt` from the public price list |
| `memwatch.sh` | `--check` gates a launch; `--watch` reports level changes |
| `playbooks/worker-rules.md` | prepended to every brief |
| `playbooks/task-template.md` | the shape of a brief |
| `.opencode/agent/mac-porter.md` | one C change under the 42 Norm |
| `.opencode/agent/mac-test-porter.md` | one script off GNU-only tools |
| `.opencode/agent/mac-scribe.md` | one knowledge-base note |

## When a model is rate-limited

`dispatch.sh` tries the next line of `models.txt`. When every model fails it
exits 75; the task then goes to another worker (a paid model) and can be
re-dispatched later. Free models come and go: run `refresh_models.sh`.

## Memory

Workers and a compiler share one machine. `dispatch.sh` refuses to start
(exit 69) when `memwatch.sh --check` is not OK. Keep `memwatch.sh --watch`
running during a session: on WARN start nothing new, on CRITICAL stop the
running workers.

## What this does not give you

- **Not a sandbox.** Workers run with auto-approved tools. The agents deny
  `git push`, `git commit`, `gh`, `sudo`, `curl`, reads of `*.env` and
  anything outside the worktree, but a shell pattern list can be worked
  around (`sh -c '…'`). Do not run workers on a machine whose credentials
  you would not show the model.
- **Not privacy.** Briefs and the files a worker reads are sent to the model
  provider; free tiers may keep them for training.
- **Not correctness.** "Finished" means the run exited 0 and printed the
  report marker. Every diff is reviewed and gated before it is committed.
- **A failed run may have done the work.** On the first real task the
  model made every edit and built the tree, then its provider returned
  errors before it could print the report, so the run counted as failed
  and the next model was started on the same worktree. Look at the
  worktree before waiting for a second model.
- `freebuff` cannot be driven by `dispatch.sh`: version 0.2.38 has no
  non-interactive mode. The same briefs can be pasted into it by hand.
