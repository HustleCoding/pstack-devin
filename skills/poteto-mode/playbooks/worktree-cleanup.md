### Worktree and simulator cleanup

Follow the [Astra 6.3 routing rules](../../setup-pstack/SKILL.md#routing) and the Subagents section.

**Audit first. Delete only confirmed targets.** Use to reclaim disk from stale worktrees, simulators, and caches.

1. Record `df -h /`. Run `scripts/worktree-audit.sh [-b <pr-base-ref>] [repo-path]`. Without `-b`, it resolves the remote default branch before main or master. Pass `-b origin/<branch>` when PRs target another branch. It discovers paths from `git worktree list` and reports size, age, merge state, dirty state, remote state, and PR state. It never deletes.
2. Treat the suggested bucket as evidence, not permission. Check active Devin sessions or ask the user for the active set when session-history tools are unavailable.
3. Inspect every uncertain worktree. A read-only worker may inspect one bounded session or worktree. An active session can own sibling arena or repro worktrees that do not appear in its title.
4. Pause for tracked uncommitted work or an active session. Show the diff before any destructive decision. Name untracked files before treating them as disposable.
5. Remove only the confirmed set with explicit paths. Prefer `git worktree remove <path>`. Use `--force` only when the user approved deletion of the remaining state. Then run `git worktree prune` and re-list.
6. For simulators, inspect before deleting unavailable or testing clones. Treat Xcode data and package caches as separate confirmed targets. Never broaden a cleanup target through an unresolved variable, glob, home directory, or workspace root.
7. Record `df -h /` again and verify every removed path is absent.

**Reply:** disk before and after, space reclaimed, removed targets, recoverability, and held targets with reasons.
