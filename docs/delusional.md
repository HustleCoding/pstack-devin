# Delusional for Devin

Use this mode for a small change with multiple plausible solutions and a check that can decide whether the result works. Ordinary pstack sessions keep the balanced routes. This mode never rewrites your global model setting.

## Start

Install from the repository root with `./scripts/install.sh`, then run `devin doctor`. If you have an older configuration, ask `setup-pstack` to migrate it to the balanced Astra routes. The installer preserves existing settings. The launcher checks the installed profiles, role configuration and live model list before starting a new Devin session.

From the root of the project to change:

```bash
/path/to/pstack-devin/scripts/delusional "Keep zero fares in trip totals" \
  --file fares.py --file totals.py --learn --check python3 -m unittest test_totals
```

- Use a clean Git checkout. Name each existing UTF-8 file the builders may change. They receive the task, those files, a design direction and any accepted project guidance. They propose exact text replacements, not shell commands. New files, renames and binary changes are not supported.
- Put `--check` last. It takes an executable and arguments, not a shell string. Exit 0 means pass, 1 means failed assertions, other codes stop the experiment. Use a deterministic check that distinguishes failures from broken infrastructure. Keep the check independent of the editable files.
- Checks run on the baseline, each proposal, the synthesis and any replay cases. Each run gets a fresh `git archive` of the pinned commit. This excludes untracked dependencies, submodule contents and `.git`. Use a self-contained check or provision dependencies outside the snapshot.
- **Temporary copies do not sandbox the code.** Checks may execute model-generated changes with the invoking user's permissions and environment. Use a disposable environment without credentials, sensitive files or access to live systems. Do not run checks that send requests or modify shared state. Use Devin only on inputs you are authorized to share with the model.

## What runs

The launcher selects GPT-6.3 Astra Max for the coordinator. The installed skill asks Devin for three separate read-only workers at Medium, High and XHigh, then three new reviewers at High, XHigh and Max. The helper does not call a provider or start nested agents. The parent dispatches jobs in waves of up to three, subject to host permissions. The default run therefore uses one Max session and six children. These are independent contexts, not different model families.

The helper runs proposed edits in separate snapshots. Reviewers receive the same three patches, with opaque labels, rotated order, no author or effort metadata, and no check scores. This masks labels, not authorship cues in the code. The coordinator gets all three reviews, patches and check results. It submits a complete solution against the original files. Only a passing synthesis exports `result.patch`. The votes alone cannot pass the check. The patch can still be wrong if the test is weak.

Review the patch and run `git apply --check /path/to/result.patch` against the intended checkout before applying it. The workflow never commits, publishes or pushes.

## Optional learning

`--learn` opts into retaining regression cases and testing a proposed change to the project-specific builder guidance. A case qualifies only if the baseline fails and the synthesis passes. The first case seeds the history. Another eligible commit with the same check command is needed to test a lesson.

The controller first reproduces each historical failure and verifies its saved fix. It then randomizes four fresh Medium jobs per historical case: two with existing guidance and two with the proposed guidance. Both arms get the same source, task and strategy, without the saved solution, other replies or treatment labels. The controller reruns the check on every answer. A lesson must turn two failures into two passes on at least one case, with **no lost pass** on any paired trial. Ties, stale guidance, changed history and incomplete trials cannot promote a lesson. More history means more paid jobs. This is a regression filter, not proof that a lesson generalizes.

Accepted lessons affect only future Delusional briefs in this checkout, including runs without `--learn`. Installed skills and other projects never change. The helper does not mine chat transcripts.

## Resume and inspect

The launcher prints a run ID before opening Devin. Resume in a fresh Astra Max session by asking it to use `delusional` with that ID in the same checkout. Grant the required panel and replay permissions explicitly. The helper records each accepted reply, rejects duplicate submissions and lists only missing jobs.

```bash
LAB="$HOME/.config/devin/skills/delusional/lab.py"
python3 "$LAB" status RUN_ID
python3 "$LAB" brief RUN_ID JOB_ID
```

All runs save tasks, checks, edits, outputs and review evidence locally, even without learning. State is under `${XDG_STATE_HOME:-$HOME/.local/state}/pstack-devin/<checkout hash>/`, outside the repository. `memory.json` stores the regression cases and accepted guidance. Each run has its own `run.json` and, on success, a patch. Treat these files as private. Set `XDG_STATE_HOME` to a fresh private directory outside the checkout to start with no history. Keep the same value to resume.

## Offline verification

From the port checkout, run `python3 -m unittest discover -s tests -p 'test_delusional.py' -v`. The tests drive the launcher and controller with scripted responses, real Git snapshots, checks and patch validation. They do not spend model credits or measure model quality.
