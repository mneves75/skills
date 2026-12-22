# Playbook: plan or high-stakes decision

1. **Separate facts from guesses.** Gather primary evidence: code, logs, official docs and specs.
   Cut any citation that does not support the exact claim.
2. **Bounded redundancy scan** before proposing new modules, schemas or abstractions in an
   existing codebase. Extract up to 5 specific domain keywords from the scope (identifiers or
   entity names), run one literal search per keyword excluding generated and vendor dirs, stop
   collecting a keyword at its 11th match as too generic, and do not recursively expand new
   keywords from hits. Reuse existing patterns before adding parallel ones.
3. **Stress-test.**
   - `mneves-expert-review` for memos, architecture and strategy.
   - `grilling` when the user wants to be questioned on the plan.
   - `interrogate` for an adversarial multi-model read.
   - `council` when the user asks for independent multi-CLI deliberation.
   - Fallback: write the strongest objection to the preferred option, compare at least two viable
     alternatives, and record reversibility and failure modes.
4. **Settle empirical forks locally.** Run a small benchmark or prototype before escalating a
   reversible technical question. Leave product and preference calls to the owner.
5. **Record terms when the domain is new.** `domain-modeling` when the user allows file edits;
   otherwise put the proposed terms in the report. Fallback: a short glossary with one line per
   term.
6. **Report.** A planning or review request stays read-only.
