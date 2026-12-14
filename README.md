# pstack for Devin

This repository ports [pstack](https://github.com/cursor/plugins/tree/main/pstack) to the Devin CLI, derived from the [pstack-codex](https://github.com/HustleCoding/pstack-codex) port.

The engineering principles and playbooks remain pstack's. The runtime integration is native Devin:

- GPT-6.3 Astra profiles for Devin's `run_subagent`, with separate read-only and writer profiles at five efforts
- local Devin session history (`~/.local/share/devin/cli/sessions.db`, transcripts, summaries) instead of Cursor transcript paths
- browser MCPs (playwright, chrome-devtools), GitHub, and verification skills
- `.devin/skills` for project-local skills and `~/.config/devin/skills` for personal skills

The port tracks upstream **0.15.51** at [`aa9d1df`](https://github.com/cursor/plugins/commit/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb). It includes the 59 skills and 20 role assignments from [pstack-codex `395eb99`](https://github.com/HustleCoding/pstack-codex/commit/395eb99721d05f815f2a991f05ec3fc92d1f1e84) plus [Delusional](docs/delusional.md), an opt-in workflow for three competing implementations, three blind reviews and a Max synthesis. Its learning loop tests changes to project guidance before adopting them. See the [port record](docs/upstream-port.md).

## Install

Use macOS or Linux, Python 3.12+, Bash, Git and an authenticated Devin CLI with the five GPT-6.3 Astra efforts available. The source is MIT licensed. Model access is separate and can incur charges.

```bash
git clone https://github.com/HustleCoding/pstack-devin.git
cd pstack-devin
./scripts/install.sh
./scripts/audit.py --live-models
devin doctor
```

The installer validates the source, then backs up any same-named global skills before writing to `~/.config/devin/skills`. It preserves unrelated skills and existing pstack configuration, and it does not modify `~/.config/devin/config.json`. `./scripts/install.sh --dry-run` shows the changes without writing files. Local dependency caches are excluded.

Start a new Devin session after installation so the refreshed skill catalog loads.

## Try Delusional

From a clean project, use the launcher in this checkout. Example for a trusted Python project with a self-contained offline test:

```bash
/path/to/pstack-devin/scripts/delusional "Handle an empty cart" \
  --file cart.py --check python3 -m unittest test_cart
```

The launcher selects Max for this session only. Three builders propose changes, three reviewers rank the patches without author labels, and the coordinator synthesizes a patch. Tests run on generated code in temporary copies, **not a sandbox**. Use a disposable, isolated environment without private data or service access. No patch is applied to your checkout. [How it works, costs, replay and privacy](docs/delusional.md).

## Configure

Ask Devin:

```text
Use setup-pstack and configure pstack with your recommended Devin settings.
```

The setup skill writes `~/.config/devin/pstack/config.md`. The balanced preset assigns work by effort, including Medium for routine work, High for fixes, XHigh for performance and Max for the hardest tasks. Read-only roles use restricted tools. A missing effort never selects another model family.

Choose the parent model in Devin's model picker. Fan-out is capped by the live parallel-subagent limit and the configured maximum, with three subagents as the example cap.

After upgrading an existing installation, rerun `setup-pstack` to review setting changes. Installation preserves your existing configuration.

## Use

Start rigorous work with:

```text
Use poteto-mode. Diagnose this bug, prove the root cause, fix it, and verify on the real surface.
```

You can also invoke focused skills such as `how`, `why`, `architect`, `arena`, `swarm`, `interrogate`, `blast-radius`, `tdd`, and `teach`. Use `ketchup` to catch up on a long chat, `in-your-own-words` to check the agent understands the goal, `sharpen` to rewrite a prompt before sending it, and `reframe` to learn the expert words for a vague description. Use `no-prose` to prune agent-facing prose that executable checks or blinded ablations do not justify.

PR monitoring uses the bundled `poteto-mode` watcher. It requires Bun and an authenticated GitHub CLI:

```bash
bun --version
gh auth status
```

The watcher installs its pinned dependencies on first use and reads GitHub state without granting merge authority. Babysit stops at merge-ready. Shipping requires an explicit request to merge, land, or enable merge when ready.

Read the [Devin usage guide](docs/usage.md) for prompting, verification, longer runs, and repeated mistakes. Ask `Use poteto-help` for one prompt tailored to your task. Help answers the question without starting that workflow.

Devin CLI has no built-in scheduler or wake automation. Playbooks that need later or recurring checks use in-turn polling or a watcher subagent and say so plainly. Installation preserves your existing configuration; rerun setup only when you want to change it.

## Check upstream

```bash
./scripts/check-upstream.sh
```

The script compares this port's recorded upstream commit with the current `cursor/plugins` main branch. It reports pstack changes without modifying the port.

After porting an upstream update, replace `UPSTREAM_COMMIT` with the reviewed upstream commit and run:

```bash
./scripts/audit.py
```

## Validate

```bash
./scripts/audit.py
python3 -m unittest discover -s tests -v
```

The audit checks skill discovery, frontmatter, references, runtime dependencies, and forbidden upstream-runtime tokens. Tests exercise the audit, the plan checker, and installation with backup and config preservation. GitHub Actions also runs the bundled PR watcher tests and strict typecheck.

The Multi-phase plan playbook includes a complete checklist template. Check a filled plan with:

```bash
node skills/poteto-mode/scripts/check-plan.mjs /path/to/plan.md
```

The checker accepts a stated positive lane count and screenshots or terminal receipts. Choose lanes by the behavior being proved and run them within the runtime's capacity.

## Attribution

pstack was created by [Lauren Tan](https://github.com/poteto) and is published in the [Cursor plugins repository](https://github.com/cursor/plugins/tree/main/pstack) under the MIT License. This repository is an independent Devin port, derived from the pstack-codex port by HustleCoding, and is not affiliated with Cursor, OpenAI, or Cognition.
