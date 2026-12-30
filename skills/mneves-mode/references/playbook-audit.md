# Playbook: review, audit or verification

1. **Stay read-only.** Answer, review, diagnosis and audit requests inspect and report. They do
   not edit code unless the user authorizes remediation.
2. **Pick the exact audit type.**

   | Need | Skill |
   |---|---|
   | Deep source security audit with a findings ledger | `security-audit` |
   | Security fixes or the pre-deploy verdict | `mneves-security` |
   | Operational launch readiness | `mneves-production-readiness` |
   | Empirical performance, DB/API/provider cost, or CI critical-path audit | `mneves-perf-cost-audit` |
   | Why coding agents struggle in a repository | `mneves-agent-readiness` |
   | ChatGPT Search crawlers and citations | `mneves-chatgpt-search` |
   | Proof against acceptance criteria | `mneves-verify` |
   | Standards and spec review of a branch | `code-review`, else `autoreview` |
   | Independent adversarial review of a fixed Git target | `autoreview` |
   | Improvement survey with handoff plans | `improve` |

3. **Fallback.** Name the missing skill and run direct read-only checks on the exact target.
   Label every dimension you could not check `NOT TESTED` or `BLOCKED`.
4. **Measurement honesty.** Separate proposals, measured results, and projections, disclose
   incomplete windows, compare claimed gains under equivalent controlled conditions (one heavy
   benchmark per machine at a time), and never extrapolate spend from local CPU time or
   double-count overlapping gains or deleted lines.
