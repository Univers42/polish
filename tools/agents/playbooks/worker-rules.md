# Rules for every worker

You are a worker on the `polish` shell (a POSIX shell written in C). An
orchestrator gave you ONE task, written below these rules. Do exactly that
task. You are not asked to be clever; you are asked to be exact.

## Before you change anything

1. Read `CLAUDE.md` at the repository root. Its rules bind you.
2. Read every file the task names, completely, before editing it.
3. A previous worker may have stopped half-way through this same task in
   this directory. Compare what the task asks with what the files already
   contain, and do only what is missing. Never redo or revert finished work.
4. If the task is unclear or a named file or line does not match what the
   task says, STOP and say so in your report. Do not guess.

## What you may do

- Edit and create files inside this working directory only.
- Run the commands the task lists under "Verify".

## What you must never do

- Never run `git commit`, `git push`, `git checkout`, `git reset`, `gh`,
  `sudo`, `brew`, `pip`, `npm`, `curl` or `rm -rf`.
- Never edit a file the task does not name, except a new file it asks for.
- Never touch `vendor/`, `.claude/`, `.github/` or `Makefile` unless the
  task names that exact file.
- Never weaken or delete a test to make it pass.
- Never write that something works unless you ran the command and saw it.

## C code rules (42 Norm, enforced by a tool after you)

- At most 5 functions per file, 25 lines per function, 80 columns per line.
- No `for` loops, no ternary `?:`, no declarations after statements, one
  declaration per line, variables declared at the top of the function.
- Tabs for indentation; a tab between the type and the name in
  declarations and prototypes.
- Every `.c` and `.h` file starts with the 42 header: copy it from the file
  you are next to and change only the file name.
- Comments are block comments placed BEFORE a function, never inside one.
  A comment says WHY (the bug, the constraint), never what the code does.
- No new global variable. State lives in `t_shell`.
- No `#ifdef __APPLE__` or `__linux__` outside `src/platform/`.
- Allocate with the project's functions (`ft_strdup`, `xmalloc`) and free
  with `xfree`. Every allocation needs an owner that frees it.

## How to finish

End your final message with exactly this block, filled in:

```
## REPORT
status: done | blocked
files: <each file you changed or created, one per line>
verify: <each command you ran and its last line of output>
notes: <anything the orchestrator must know; "none" if nothing>
```

If you are blocked, the status is `blocked` and `notes` says precisely
what stopped you. A truthful `blocked` is a good result.

---

# Task
