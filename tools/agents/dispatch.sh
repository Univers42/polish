#!/bin/bash
# dispatch.sh -- hand one written task to a worker agent running on a free
# model, in its own git worktree, and fall through the model list when a
# model is rate-limited.
#
# The orchestrator (a person, or the main assistant) writes the task brief,
# reviews the diff the worker leaves, runs the gates and commits. Workers
# never commit, push or talk to GitHub (playbooks/worker-rules.md).
#
# Usage: dispatch.sh <agent> <task.md> [name] [base-ref]
#   agent     one of .opencode/agent/*.md (mac-porter, mac-test-porter, ...)
#   task.md   the brief; see playbooks/task-template.md
#   name      worktree and branch suffix (default: the task file name)
#   base-ref  what the worktree starts from (default: HEAD)
#
# Results: .cache/agents/<name>/{log.txt,model,status}; the worktree is
# ../polish-agents/<name> on branch agent/<name>.
#
# Exit: 0 a worker finished and wrote its report
#       75 every model was rate-limited or failed, or the key's daily
#          free-model quota is spent -> use another worker
#       69 not enough memory to start (see memwatch.sh)
#       2 usage
#
# Caveat: "finished" means the run exited 0 and printed the report marker;
# it says nothing about the work being right. Rate limiting is recognised
# by matching the run's output (429, "rate limit", "quota"...), so a model
# that fails for another reason is also skipped, and a model that mentions
# those words while succeeding is still accepted because the marker wins.
# Runs under bash 3.2 (stock macOS).
set -u

here=$(cd "$(dirname "$0")" && pwd)
root=$(git -C "$here" rev-parse --show-toplevel) || exit 2
[ $# -ge 2 ] || { sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
agent=$1
task=$2
name=${3:-$(basename "$task" .md)}
base=${4:-HEAD}
limit=${AGENT_TIMEOUT:-1200}
models=${AGENT_MODELS:-$here/models.txt}
marker='## REPORT'
limited='429|rate.?limit|quota|too many requests|overloaded|temporarily unavailable'
# OpenRouter's free tier allows 50 free-model requests a day for the whole
# key (1000 once credits were bought); one opencode run spends dozens. Once
# it is spent every model refuses, so walking the list only burns time.
daily='free-models-per-day'

[ -f "$task" ] || { echo "dispatch: no such task file: $task" >&2; exit 2; }
[ -f "$root/.opencode/agent/$agent.md" ] ||
	{ echo "dispatch: unknown agent: $agent" >&2; exit 2; }

"$here/memwatch.sh" --check || {
	echo "dispatch: not starting '$name' under memory pressure" >&2
	exit 69
}

out=$root/.cache/agents/$name
tree=$(dirname "$root")/polish-agents/$name
mkdir -p "$out" "$(dirname "$tree")"
if [ ! -d "$tree" ]; then
	git -C "$root" worktree add -q -b "agent/$name" "$tree" "$base" || exit 2
	git -C "$tree" submodule update --init -q vendor/libft vendor/scripts ||
		echo "dispatch: submodules missing in $tree; builds will fail" >&2
fi
# The agent definitions must exist in the worktree, whatever ref it started
# from; they are excluded there so they never show up in the worker's diff.
if [ ! -f "$tree/.opencode/agent/$agent.md" ]; then
	mkdir -p "$tree/.opencode/agent"
	cp "$root/.opencode/agent/$agent.md" "$tree/.opencode/agent/"
	exclude=$(git -C "$root" rev-parse --git-common-dir)/info/exclude
	grep -qx '.opencode/' "$exclude" 2>/dev/null || echo '.opencode/' >>"$exclude"
fi

# Run "$@" for at most $limit seconds and kill its whole process group on
# expiry; same reason and same shape as the limit in tests/tester.
bounded() {
	perl -e '
		my $limit = shift;
		my $pid = fork();
		die "fork: $!" unless defined $pid;
		if (!$pid) { setpgrp(0, 0); exec @ARGV; exit 127; }
		setpgrp($pid, $pid);
		local $SIG{ALRM} = sub {
			kill "TERM", -$pid; sleep 2; kill "KILL", -$pid;
			waitpid($pid, 0); exit 124;
		};
		alarm $limit; waitpid($pid, 0); alarm 0;
		exit(($? & 127) ? 128 + ($? & 127) : $? >> 8);
	' "$limit" "$@"
}

brief=$(cat "$root/tools/agents/playbooks/worker-rules.md" "$task")
: >"$out/log.txt"
while IFS= read -r model; do
	case "$model" in '' | \#*) continue ;; esac
	echo "dispatch: $name -> $agent on $model" | tee -a "$out/log.txt"
	(cd "$tree" && bounded opencode run --agent "$agent" \
		--model "openrouter/$model" --auto --archived \
		--title "$name" "$brief") >"$out/run.txt" 2>&1
	rc=$?
	cat "$out/run.txt" >>"$out/log.txt"
	if [ "$rc" -eq 0 ] && grep -q "$marker" "$out/run.txt"; then
		echo "$model" >"$out/model"
		echo "done" >"$out/status"
		echo "dispatch: $name finished on $model; review $tree"
		exit 0
	fi
	if grep -q "$daily" "$out/run.txt"; then
		echo "dispatch: the account's daily free-model quota is spent;" \
			"every model will refuse until 00:00 UTC" | tee -a "$out/log.txt"
		break
	fi
	if grep -qiE "$limited" "$out/run.txt"; then
		echo "dispatch: $model is rate-limited, trying the next" |
			tee -a "$out/log.txt"
	else
		echo "dispatch: $model failed (exit $rc), trying the next" |
			tee -a "$out/log.txt"
	fi
done <"$models"
echo exhausted >"$out/status"
echo "dispatch: no model completed '$name'; log in $out/log.txt" >&2
exit 75
