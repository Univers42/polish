#!/bin/bash
# memwatch.sh -- say when this machine is short of memory, so agent work
# can be slowed down before it starts swapping.
#
# Several worker agents plus a compiler on a 16 GB Mac is enough to push
# the system into swap, and a swapping machine makes every timing-sensitive
# pty test fail for reasons that have nothing to do with the shell.
#
# Usage: memwatch.sh --check            one line, exit 0 OK / 1 WARN / 2 CRITICAL
#        memwatch.sh --watch [seconds]  print a line only when the level changes
#
# Levels (override with MEMWATCH_* variables):
#   WARN      free memory < 25%  or swap used > 1024 MB  -> start no new agent
#   CRITICAL  free memory < 12%  or swap used > 4096 MB  -> stop running agents
#
# Caveat: "free" is the system-wide free percentage from memory_pressure(1)
# on macOS and MemAvailable/MemTotal on Linux. Both count reclaimable cache
# as free, so the number reacts late: by the time it says WARN the machine
# may already be compressing. Swap used is the sharper signal; neither sees
# a single process about to allocate a lot. On an OS with neither source the
# level is UNKNOWN (exit 3), never OK.
# Runs under bash 3.2 (stock macOS).
set -u

WARN_FREE=${MEMWATCH_WARN_FREE:-25}
CRIT_FREE=${MEMWATCH_CRIT_FREE:-12}
WARN_SWAP=${MEMWATCH_WARN_SWAP_MB:-1024}
CRIT_SWAP=${MEMWATCH_CRIT_SWAP_MB:-4096}

# Prints "<free-percent> <swap-used-MB>", or nothing when unknown.
sample() {
	case "$(uname -s)" in
	Darwin)
		free=$(memory_pressure 2>/dev/null |
			sed -n 's/.*free percentage: \([0-9]*\)%.*/\1/p')
		swap=$(sysctl -n vm.swapusage 2>/dev/null |
			sed -n 's/.*used = \([0-9]*\)[.,][0-9]*M.*/\1/p')
		;;
	Linux)
		free=$(awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2}
			END{if (t) printf "%d", a * 100 / t}' /proc/meminfo)
		swap=$(awk '/^SwapTotal:/{t=$2} /^SwapFree:/{f=$2}
			END{printf "%d", (t - f) / 1024}' /proc/meminfo)
		;;
	*) return 1 ;;
	esac
	[ -n "${free:-}" ] && [ -n "${swap:-}" ] || return 1
	echo "$free $swap"
}

level() {
	if [ "$1" -lt "$CRIT_FREE" ] || [ "$2" -gt "$CRIT_SWAP" ]; then
		echo CRITICAL
	elif [ "$1" -lt "$WARN_FREE" ] || [ "$2" -gt "$WARN_SWAP" ]; then
		echo WARN
	else
		echo OK
	fi
}

check() {
	s=$(sample) || { echo "memwatch UNKNOWN: no memory source on this OS"; return 3; }
	# shellcheck disable=SC2086 # sample prints two words on purpose
	set -- $s
	l=$(level "$1" "$2")
	echo "memwatch $l: free=$1% swap_used=$2MB"
	case "$l" in OK) return 0 ;; WARN) return 1 ;; *) return 2 ;; esac
}

case "${1:-}" in
--check)
	check
	;;
--watch)
	every=${2:-15}
	last=""
	while :; do
		line=$(check)
		now=${line%%:*}
		if [ "$now" != "$last" ]; then
			echo "$line"
			last=$now
		fi
		sleep "$every"
	done
	;;
*)
	sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
	exit 2
	;;
esac
