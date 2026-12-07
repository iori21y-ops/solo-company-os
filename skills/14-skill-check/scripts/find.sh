#!/bin/bash
# Search public agent skills (skills.sh) without the interactive prompt.
# Prints only "owner/repo@skill  N installs" lines, highest installs first,
# 1K+ installs only (MIN_INSTALLS), top 15 (TOP).
# Never installs anything.
# Usage: find.sh <keyword> [more keywords...]
set -u
[ $# -ge 1 ] || { echo "usage: find.sh <keyword>" >&2; exit 2; }
q="$*"
# macOS has no `timeout`; perl alarm kills npx after 40s.
perl -e 'alarm shift; exec @ARGV' 40 npx -y skills find "$q" </dev/null 2>&1 \
  | sed -E 's/\x1b\[[0-9;?]*[a-zA-Z]//g' \
  | grep -E '^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+@[^ ]+ +[0-9.]+K? installs' \
  | awk '{n=$2; m=(n ~ /K$/)?1000:1; sub(/K$/,"",n); printf "%d\t%s\n", n*m, $0}' \
  | sort -rn | awk -F'\t' -v min="${MIN_INSTALLS:-1000}" '$1>=min' | cut -f2- | head -n "${TOP:-15}"
