#!/usr/bin/env bash

set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
devin_home=${DEVIN_CONFIG_HOME:-"$HOME/.config/devin"}
skills_dir="$devin_home/skills"
agents_dir="$devin_home/agents"
dry_run=false

if [[ $# -gt 1 || ( $# -eq 1 && $1 != "--dry-run" ) ]]; then
  echo "usage: install.sh [--dry-run]" >&2
  exit 2
fi
if [[ ${1:-} == "--dry-run" ]]; then
  dry_run=true
fi

python3 "$repo_root/scripts/audit.py"
if $dry_run; then
  while IFS= read -r name; do
    [[ -n "$name" ]] || continue
    if [[ -e "$skills_dir/$name" ]]; then
      echo "would back up and replace: $name"
    else
      echo "would install: $name"
    fi
  done < "$repo_root/manifest.txt"
  for file in "$repo_root"/agents/*.md; do
    name=$(basename "$file")
    if [[ -e "$agents_dir/$name" ]]; then
      echo "would back up and replace agent: $name"
    else
      echo "would install agent: $name"
    fi
  done
  exit 0
fi

mkdir -p "$devin_home"
stage_dir=$(mktemp -d "$devin_home/.pstack-stage.XXXXXX")
backup_dir=""
installed=()
replaced=()
installed_agents=()
replaced_agents=()
state_saved=false
finished=false

cleanup() {
  result=$?
  trap - EXIT
  set +e
  if ! $finished; then
    restore_failed=false
    for name in "${installed[@]-}"; do
      [[ -n "$name" ]] || continue
      rm -rf "$skills_dir/$name" || restore_failed=true
    done
    for name in "${replaced[@]-}"; do
      [[ -n "$name" ]] || continue
      mv "$backup_dir/$name" "$skills_dir/$name" || restore_failed=true
    done
    for name in "${installed_agents[@]-}"; do
      [[ -n "$name" ]] || continue
      rm -f "$agents_dir/$name" || restore_failed=true
    done
    for name in "${replaced_agents[@]-}"; do
      [[ -n "$name" ]] || continue
      mv "$backup_dir/agents/$name" "$agents_dir/$name" || restore_failed=true
    done
    if $state_saved; then
      for name in manifest.txt config.md; do
        if [[ -f "$backup_dir/.pstack-state/$name" ]]; then
          cp -p "$backup_dir/.pstack-state/$name" "$devin_home/pstack/$name" || restore_failed=true
        else
          rm -f "$devin_home/pstack/$name" || restore_failed=true
        fi
      done
    fi
    if $restore_failed; then
      echo "installation failed; rollback incomplete; recover from $backup_dir" >&2
    else
      echo "installation failed; previous catalog restored" >&2
    fi
  fi
  rm -rf "$stage_dir"
  exit "$result"
}
trap cleanup EXIT

mkdir -p "$stage_dir/skills"
while IFS= read -r name; do
  [[ -n "$name" ]] || continue
  mkdir -p "$stage_dir/skills/$name"
  tar -C "$repo_root/skills/$name" --exclude=node_modules --exclude=__pycache__ -cf - . | tar -C "$stage_dir/skills/$name" -xf -
done < "$repo_root/manifest.txt"

mkdir -p "$stage_dir/agents"
for file in "$repo_root"/agents/*.md; do
  cp "$file" "$stage_dir/agents/"
done
python3 "$repo_root/scripts/audit.py" --skills-root "$stage_dir/skills"

mkdir -p "$skills_dir" "$devin_home/backups" "$devin_home/pstack"
backup_dir=$(mktemp -d "$devin_home/backups/pstack-devin-$(date -u +%Y%m%dT%H%M%SZ).XXXXXX")
mkdir -p "$backup_dir/.pstack-state"
for name in manifest.txt config.md; do
  if [[ -f "$devin_home/pstack/$name" ]]; then
    cp -p "$devin_home/pstack/$name" "$backup_dir/.pstack-state/$name"
  fi
done
state_saved=true

while IFS= read -r name; do
  [[ -n "$name" ]] || continue
  if [[ -e "$skills_dir/$name" ]]; then
    mv "$skills_dir/$name" "$backup_dir/$name"
    replaced+=("$name")
  fi
  mv "$stage_dir/skills/$name" "$skills_dir/$name"
  installed+=("$name")
done < "$repo_root/manifest.txt"

mkdir -p "$agents_dir" "$backup_dir/agents"
for file in "$stage_dir"/agents/*.md; do
  name=$(basename "$file")
  if [[ -e "$agents_dir/$name" ]]; then
    mv "$agents_dir/$name" "$backup_dir/agents/$name"
    replaced_agents+=("$name")
  fi
  mv "$file" "$agents_dir/$name"
  installed_agents+=("$name")
done

cp "$repo_root/manifest.txt" "$devin_home/pstack/manifest.txt"
if [[ ! -f "$devin_home/pstack/config.md" ]]; then
  cp "$repo_root/config.example.md" "$devin_home/pstack/config.md"
fi
python3 "$repo_root/scripts/audit.py" --skills-root "$skills_dir"
finished=true

echo "installed pstack skills into $skills_dir and agent profiles into $agents_dir"
echo "backup: $backup_dir"
echo "start a new Devin session to load the refreshed skill catalog"
