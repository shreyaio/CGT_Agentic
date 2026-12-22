# Decision log

**Status:** Proposed → Agreed → Replaced

## Agreed

These come from what you have told me directly.

| ID | Date | Decision | Sections |
|---|---|---|---|
| DEC-001 | 2026-12-22 | We are building **Evidence Atlas**, and `EVIDENCE_ATLAS_SPEC.md` is the starting point. | All |
| DEC-002 | 2026-12-22 | The main themes are **retrieval quality, AI safety and AI alignment**. The project must visibly show them. No theme is added unless it fits. | S05, S07, S13, S14, S22 |
| DEC-003 | 2026-12-22 | The project must be **customisable** (keys, maps, relationships, instructions, design) and **general** (not tied to one field). | S01, S09, S10, S11, S15 |
| DEC-004 | 2026-12-22 | The built-in prompt structure is **the same for everyone**. Researchers add their own instructions on top. | S11 |
| DEC-005 | 2026-12-21 | Limits: no GPU, no self-hosted large AI models, free AI services by default, and paid means only a bigger Render server. GitHub comes first, deployment second. *(From `PRODUCT_DIRECTION_V2.md`)* | S10, S20, S23 |
| DEC-006 | 2026-12-22 | We design the architecture **section by section, over several rounds**, and log every question and decision. | All |
| DEC-007 | 2026-12-22 | Much of the existing code is outdated. **The design is not based on it.** We decide later what is worth reusing. | S24 |

## Waiting for you

| ID | Choice | My recommendation | Section |
|---|---|---|---|
| OPEN-01 | Is Version 1 small, or does it include custom relationships and section maps? | Keep it small | S01 |
| OPEN-02 | Which field do we test in first? | Information systems and human-computer interaction | S22 |
| OPEN-03 | Where does the graph live: Neo4j (a graph database), or Postgres (a regular database)? | Decide in S08. The earlier plan leaned to Postgres because free Neo4j goes to sleep when unused. | S08, S19 |
| OPEN-04 | Do people need to sign in, or is Version 1 for one person on their own machine? | Decide early, because it changes how keys and data are stored | S21 |

## Places where our own documents disagree

We must settle these, so they do not become hidden mistakes.

| Topic | The conflict | Settle in |
|---|---|---|
| Relationship types | The earlier plan has a fixed list of 8. The spec has 6 ready-made ones plus your own. | S08, S09 |
| Use of AI when asking questions | The earlier plan says the AI model is optional at question time. The spec promises written answers, which normally need it. | S10, S12 |
| OpenAlex key | An earlier document says no key is needed. OpenAlex announced that keys are required from February 2026. | S02 |

## Notes to remember

- **If we reuse the old checking code, fix this first.** `utils/nli_verifier.py` reads the checking model's three scores in the wrong order: it takes the "neutral" score as "supports", and "supports" as "neutral". The [model's documentation](https://github.com/UKPLab/sentence-transformers/blob/master/docs/cross_encoder/pretrained_models.md) gives the order as contradiction, entailment, neutral. Past groundedness results are therefore unreliable. Not fixed yet.

## Form for a full entry

```
### DEC-xxx: title
- Date and status:
- Answers: Q-xxx
- What we decided:
- Why:
- Other options, and why not:
- What it affects:
- What would make us change it:
```
