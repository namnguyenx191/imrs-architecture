## Conclusions

### What the architecture achieves

| Goal | How it is met | Where |
| --- | --- | --- |
| Fast answers on one GPU (ASR-1) | Dynamic batching, answer cache, rate limiting, bounded queue, time limits for agents | Lab 5, ADR-0003, ADR-0004 |
| No data leaks (ASR-2, TC-2) | Everything on site, outbound traffic blocked, role filter inside the vector search, PII masking before the LLM, audit log | Labs 4–5, ADR-0001, ADR-0002 |
| Keeps working when the AI fails (ASR-3) | Circuit breaker with a local fallback model and visible `degraded` answers | Lab 5, ADR-0005 |
| Safe AI agents | Guardrails in code and infrastructure; the doctor confirms every write action | Lab 6, ADR-0004 |
| Stays correct after go-live | LLMOps loop with golden-set gates, canary releases, monitoring and drift detection | Lab 7, SAD section 8.2 |
| Documentation that stays consistent | SAD generated from the lab sources, traceability matrix, automated docs check on every push | Lab 7 |

### Main risks and open work

- Tail latency is close to the 1.5 s limit, and the record-summary workload is not yet included in the capacity estimate.
- A wrongly labelled document would be shown to the wrong role without any error; a second reviewer for labels is required.
- Batch times, agent limits and LLMOps thresholds are assumptions or design targets; they must be measured on the real GPU and models.
- The code-execution sandbox has not been built and tested yet.
- Delivering the multi-agent assistant within 4 months is risky; the SAD recommends releasing guideline search first and the agents after clinical testing.
- The peer review of the SAD by another group is still to be done (section 7.5.2).

### Lessons about working with AI

The AI was most useful for breadth and speed: first drafts of tables, diagrams as code, small simulation scripts, and sharp red-team questions. It was least reliable where context mattered: it turned example numbers into targets, applied generic risks that did not fit a local LLM, and wrote confident text whether or not it had a source. The architect's job was to own the context, the numbers and the priorities, and to make every decision traceable. Traceability matrices, review markers and the automated docs check turned "the AI might be wrong" into something that could actually be checked.
