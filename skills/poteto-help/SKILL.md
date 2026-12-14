---
name: poteto-help
description: Help users install, configure, and use pstack for Devin or choose a skill, playbook, or principle. Use for poteto-help and questions about using pstack. Requests to perform work route to the requested workflow.
---

# Poteto help

Answer the question, give a ready-to-send prompt, and link the skill that supports it. Read that skill before recommending it. A help request does not authorize starting an expensive workflow. A request to do work does.

## Setup

Install from `~/Documents/pstack-devin` with `./scripts/install.sh`. The installer backs up same-named skills and preserves unrelated skills. Start a new Devin session to load the refreshed catalog.

Run **setup-pstack** to configure Astra 6.3 efforts and bounded fan-out in `~/.config/devin/pstack/config.md`. Follow its [routing rules](../setup-pstack/SKILL.md#routing) even when the file is missing or still lists older models.

If the configuration is missing and the question concerns setup, cost, or fan-out, offer setup now or later at most once per chat. For onboarding, offer to review the current settings even when the file exists: a fresh installer seeds defaults, so file existence does not prove the user chose those settings. The once-per-chat limit covers both offers. Answer the original question either way. If the user has already asked to configure it, proceed within that request. If they defer, explain the defaults. Do not replace an existing configuration merely because upstream defaults changed.

Suggested prompt. "Use setup-pstack. Configure balanced Astra 6.3 routes and explain the efforts."

Use **poteto-mode** with a concrete goal and a check that can pass or fail. Invoke it at the start of each new task. For a persistent project preference, the user can ask to add a scoped instruction to AGENTS.md. Do not assume a Custom Mode is available.

Suggested prompt. "Use poteto-mode. Diagnose this bug, prove the cause, fix it, and verify the user-visible result."

Choose Astra 6.3 XHigh in Devin's model picker (`/model`) for the parent, or Max for `delusional`. Routes cannot switch the current chat. They select Astra 6.3 profiles by effort and tool access for new children.

## Help with a prompt

Read [references/prompting.md](references/prompting.md) before helping word a task or steer a drifting run. It covers goals, done checks, evidence, context, and constraints. Use [references/recipes.md](references/recipes.md) for a matching copyable example. Lead with the answer, give at most one adapted prompt unless the user asks for more, and link the skill or reference that supports it. Help does not start the example workflow.

## Pick a skill

| Goal | Skill |
|---|---|
| Run rigorous work with a matching playbook | poteto-mode |
| Compare three implementations and learn from measured regressions | delusional |
| Check the goal and problem before work starts | in-your-own-words |
| Rewrite a prompt around expert methods and an independent check | sharpen |
| Learn expert vocabulary and reframe a vague description | reframe |
| Understand runtime flow or ownership | how |
| Investigate design rationale or a threshold | why |
| Explain a subsystem or change plainly | teach |
| Rebuild recent scoped working context | recall |
| Catch up on this chat since the last user message | ketchup, ketchup-video |
| Find what a diff could break elsewhere | blast-radius |
| Design types and module boundaries | architect |
| Compare complete candidates and graft the best parts | arena |
| Cover independent slices or race workers | swarm |
| Challenge a diff with independent reviewers | interrogate |
| Fix test-first when explicitly requested | tdd |
| Apply schema-first TypeScript rules | typescript-best-practices |
| Review comments and expose workaround code | no-comments |
| Clean prose or write technical documents | unslop, technical-writing |
| Restate the last message plainly | bro |
| Create or maintain real-user verification | create-verification-skill, maintain-verification-skill |
| Create or update a formal check for a race or invariant | create-formal-verification-skill, maintain-formal-verification-skill |
| Check a TLA+ model or explain a Lean 4 proof as charts | statechart |
| Vet benchmark claims | benchmark-checklist |
| Design a playbook for a large migration | figure-it-out |
| Keep a reviewable decision trail | show-me-your-work |
| Choose Astra 6.3 efforts and budget | setup-pstack |
| Capture personal working conventions | automate-me |
| Propose evidence-backed skill improvements | reflect |
| Prevent repeated agent mistakes structurally | correct |
| Prune unproven agent-facing prose and encode enforceable rules | no-prose |

If a neighboring skill is absent from the table, read its frontmatter and route by its description.

Resolve these names through the installed skill catalog. Link a real local SKILL.md when available, or its source under `~/Documents/pstack-devin/skills/`. Principles live in `principle-*` skills. Read the leaf before citing a principle.

Close calls:

- `how` explains runtime behavior. `why` investigates reasons. `teach` explains their results plainly.
- `arena` compares the same brief across candidates and grafts the strongest parts. `swarm` covers slices or races and returns a report.
- `architect` continues into implementation unless the caller asks for a checkpoint.
- `interrogate` reviews the diff. `blast-radius` checks breakage elsewhere.
- `recall` rebuilds context across chats. `ketchup` covers this chat since the user's last message. Session pickup resumes one specific chat or branch.
- `figure-it-out` designs one run. Orchestrate coordinates a program across days and PRs. Autonomous run drives one task to its finish condition.

## Playbooks

Playbooks live inside poteto-mode, not separate slash commands. Read its Playbooks section for the full list.

- "Check on this PR" makes one status pass. "Babysit this PR to merge-ready" follows Babysit and stops at merge-ready.
- "Land this stack" follows Shipping and grants the stated merge scope.
- "Take over this branch" follows Session pickup. "Pause safely" writes a durable checkpoint.
- "Build and stack these, let me review" follows Autopilot-stack. Independent PRs with explicit landing authority use Autopilot-full.
- "Plan this migration" follows Multi-phase plan and returns a checked plan. Execution starts on the user's go.

An overnight task needs a checkable done predicate. Devin CLI has no built-in scheduler or wake automation: say so plainly, use event-driven waits or a watcher subagent inside the active turn, stay quiet while state is unchanged, and leave a durable checkpoint.

## Troubleshooting

A wrong skill choice starts with poteto-mode and a concrete done predicate. Missing live evidence calls for a project verification harness. Parallel writers need separate worktrees or output paths. Weak benchmark evidence calls for benchmark-checklist. Repeated corrections call for correct. Skill improvements start with reflect and stay proposals until the user authorizes edits.

This port uses Devin's `pstack-astra-*` profiles, local session history, and available verification tools. It excludes the upstream Grok Bot UI integration. It does not assume cloud VMs or a particular stacking CLI.
