---
name: setup-pstack
description: Configure pstack for Devin, including Astra 6.3 efforts, budgets, delegation limits, review panels, memory, verification and GitHub follow-through. Use for setup-pstack, "configure pstack", or changing how pstack runs in Devin.
---

# Setup pstack for Devin

Write `~/.config/devin/pstack/config.md` when asked to configure pstack. For routing only, read the next section without changing settings.

## Routing

Use Astra 6.3 only. Read `~/.config/devin/pstack/config.md` before delegation. Use the example below for missing roles or legacy entries. Match each role to its installed `pstack-astra-<effort>` profile. For read-only work use `pstack-astra-<effort>-readonly` at the same effort. Never drop a read-only restriction to get a tool. Run checks that need extra access in the parent.

Use a fresh child with only the task context. `run_subagent` accepts `profile`, not a model or effort argument. For panels, keep every comma-separated entry in order, even when repeated. Run in waves up to the smaller of the configured and live concurrency limits. The cross-judge pool supplies one judge, preferably at an effort different from the parent's.

Verify that the profile is loaded and its pin matches `devin models`. Never substitute another model. If the host cannot override the child model, inherit only when the parent is confirmed as Astra 6.3 and the child has the requested access. Report the actual effort. Otherwise report the unavailable route. Do not persist a one-task adjustment.

## 1. Inspect the runtime

Check the capabilities available in the current Devin session:

- the `run_subagent` tool, available profiles under `.devin/agents/` and `~/.config/devin/agents/`, and the maximum number of parallel subagents
- browser MCPs (playwright, chrome-devtools)
- GitHub or `gh` access
- Bun when the user wants bundled PR monitoring
- the `skill-creator` and verification skills

Do not invent capabilities. Devin subagent facts that shape configuration:

- Subagents cannot see the parent conversation; every brief must front-load its context.
- `ask_user_question` is unavailable inside subagents.
- Background subagents (`is_background: true`) run in parallel but auto-deny tools that are not pre-approved; writers that need new approvals run in the foreground or after the tools are pre-approved.

## 2. Load current configuration

Preserve runtime preferences and compatible Astra effort overrides. When upgrading, replace other models and inheritance aliases with the matching role defaults. Identify retired routes before dropping them.

## 3. Recommend settings

Balanced keeps distinct efforts per role. For an explicit budget, apply its target to every child, including every panel seat. Choose the highest supported Astra effort at or below that target. Keep the access suffix and report unsupported choices. The parent recommendation never changes the current session.

Show proposed changes and the reason for each. Use the smallest useful fan-out. Three independent candidates or reviewers is the default when parallel judgment matters. Use one subagent for narrow work and no subagent when delegation would add no independent value.

If the user already asked to apply your recommendations, write them without another confirmation. Ask only when a preference would materially change behavior and cannot be inferred.

## 4. Write the configuration

Use this shape, adjusted to the capabilities you verified:

```md
# pstack configuration for Devin

## Parent task

- recommendation: Astra 6.3 XHigh for daily coding and Max for delusional
- boundary: select the parent in the model picker. Routes only control new children.

## Budget

- profile: balanced
- policy: balanced preserves each role's effort. Unlimited, large, medium and small target max, xhigh, high and medium respectively.

## Model routes

- default child: pstack-astra-medium
- routine work: pstack-astra-medium
- complex work: pstack-astra-xhigh
- bug-fix: pstack-astra-high
- perf-issue: pstack-astra-xhigh
- hillclimb: pstack-astra-high
- hardest tasks: pstack-astra-max
- how explorers: pstack-astra-medium-readonly
- how explainer: pstack-astra-high-readonly
- why investigators: pstack-astra-medium-readonly
- why synthesizer: pstack-astra-high-readonly
- arena runners: pstack-astra-medium, pstack-astra-high, pstack-astra-xhigh
- architect runners: pstack-astra-high, pstack-astra-xhigh, pstack-astra-max
- interrogate reviewers: pstack-astra-high-readonly, pstack-astra-xhigh-readonly, pstack-astra-max-readonly
- arena cross-judge pool: pstack-astra-max-readonly, pstack-astra-xhigh-readonly, pstack-astra-high-readonly
- reflect tooling: pstack-astra-low-readonly
- reflect judgment: pstack-astra-high-readonly
- reflect divergent: pstack-astra-xhigh-readonly
- reflect synthesizer: pstack-astra-high-readonly
- swarm workers: pstack-astra-medium

## Runtime policy

- model routing: Astra 6.3 only. Follow setup-pstack's Routing section. Never substitute another model.
- maximum parallel children: 3
- default arena candidates: 3
- default review panel: 3
- simple investigations: main agent
- complex investigations: up to 3 parallel explorers, then parent synthesis
- read-only delegation: use the matching -readonly profile at the same effort
- swarm: use bounded parallel workers for coverage, races, and exploration; use arena for design bakeoffs
- subagent isolation: separate output paths or worktrees for writers
- memory source: local Devin session history (~/.local/share/devin/cli/sessions.db, transcripts, summaries), scoped to the active workspace
- verification: real artifact plus focused automated checks
- browser verification: installed browser MCP (playwright, chrome-devtools) or project verification skill
- pull request creation: only when the user or active workflow authorizes publication
- pull request follow-through: inspect checks and review feedback until the requested terminal state
- PR monitoring: bundled watch-pr with Bun and authenticated gh
- merge authority: require an explicit request to merge, land, ship, or enable merge when ready
- external writes: stay inside the user's request and existing authority
- prose: unslop
```

Check `devin doctor` and `devin models` before writing. Keep role names stable. Omit unavailable integrations. From the port checkout, run `./scripts/audit.py --skills-root ~/.config/devin/skills --config ~/.config/devin/pstack/config.md --live-models` to check the installed files.

## 5. Confirm and offer verification

Report the path written and the effective settings. Check whether the active project already has `.devin/skills/verify-*` or another real-user verification harness. If none exists, mention `create-verification-skill` once. For a race or state machine, mention `create-formal-verification-skill`. Create a skill only when asked.
