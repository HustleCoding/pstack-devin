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
