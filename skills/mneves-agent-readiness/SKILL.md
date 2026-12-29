---
name: mneves-agent-readiness
description: Assess a codebase for AI-agent readiness. Use for repository onboarding, agent friction, or infrastructure priorities.
license: Apache-2.0
---

# Agent Readiness Evaluation

## Choose the assessment

Assess the requested repository or subsystem; report findings without implementing remediation
unless asked. Inspect its instructions, documented commands, and relevant configuration once.
Use an existing current report when its source and scope still match; rerun only for changed
inputs, missing evidence, or a requested fresh assessment.

For a quick manual triage, answer:

1. Does CLAUDE.md (or .cursorrules, AGENTS.md) exist with build/test commands? (CONTEXT)
2. Is strict typing enabled with linting? (ACTION)
3. Can tests run without manual setup? (VERIFICATION)
4. Does CI provide clear pass/fail feedback? (ITERATION)
5. Is the feedback loop under 5 minutes? (AUTONOMOUS)

These five questions identify friction, not the assessor's pillar-by-pillar maturity score (its pillars are listed in the report and README). Mark
unrun build/test checks as unverified; configuration alone does not prove a passing command.

## Automated Assessment

Run the readiness-check tool. It assesses the current directory, so `cd` into the target
project first (`SKILLS` is the absolute clone root, two directories above this `SKILL.md`).
The tool ships only in a full clone; without it, use the manual assessment and label that limit.
Choose one output/mode for the requested deliverable; use `--help` for other flags.
Start it with `readiness-check.sh`, never with Bun on the `.ts` file: Bun would first load the
project's own settings, which can run code. The tool also runs the project's own toolchain,
which can execute code the repository controls. The
skip flags skip only the test-run and build-verification checks; lint, type, dependency and
task-listing checks still run (`mvn compile`, `./gradlew`, `cargo check`, `cargo clippy`), so
assess only a repository you trust, or use a sandbox.

```bash
cd /path/to/your/project
"$SKILLS/tools/readiness-check.sh"

# Quick mode (skips test-run and build checks; lint and dependency checks still run)
"$SKILLS/tools/readiness-check.sh" --skip-tests --skip-build

# Static-only mode (skips every subprocess check: lint, build, test, git, task listing; alias: --no-exec)
"$SKILLS/tools/readiness-check.sh" --static-only

# HTML dashboard
"$SKILLS/tools/readiness-check.sh" --format=html --output=readiness-report.html

# CI gate (fail if below level 3)
"$SKILLS/tools/readiness-check.sh" --min-level=3
```

## Four Phases to Evaluate

| Phase | Question | Key Checks |
|-------|----------|------------|
| **CONTEXT** | Can the agent understand? | Context file is concise, has commands, structure is recognizable |
| **ACTION** | Can the agent change things? | No `any`, strict types, linting and formatting configured |
| **VERIFICATION** | Can the agent check work? | Tests pass, build works, lockfile committed |
| **ITERATION** | Can the agent improve? | CI, PR template, required checks, CODEOWNERS, PR evidence/integrity gates, JIT skill hooks, recurrence-gated mistake promotion, deployment documented |

## Maturity Levels

| Level | Name | Description |
|-------|------|-------------|
| **L1** | Functional | Not ready for agents |
| **L2** | Documented | Agents struggle but can contribute |
| **L3** | Standardized | Agents need some guidance |
| **L4** | Optimized | Agents can work with minimal supervision |
| **L5** | Autonomous | Full agent delegation possible |

**Target**: Level 3 minimum for productive AI development.

## Deliver

Report assessed scope/source, mode, evidence, blocking gaps, and ranked smallest fixes. Include
the report path and exit status when the tool ran. A report run with the skip flags is not runtime proof.
Stop when each requested assessment area has evidence or a precise blocker.

For recurring agent tool or workflow failures, propose editable synthetic regression cases in the report. Only when remediation and execution are explicitly authorized, implement them with synthetic inputs, mocked responses, expected behavior, and scoring criteria: reproduce the original failure first, change one variable at a time, and retest held-out cases while leaving live prompts, accounts, and tools untouched.

When context-file guidance is a proposed fix, read
[references/context-file-template.md](references/context-file-template.md).

## Reference

- **Tool**: `tools/readiness-check.sh`, in the collection repository — present in a full clone,
  not in a single-skill install. Without it, use the manual pass above.
- **Sample report**: https://mneves75.github.io/skills/fastapi.html
- **Inspired by**: [Factory.ai Agent Readiness](https://factory.ai/agent-readiness)
