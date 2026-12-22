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
| DEC-008 | 2026-12-22 | **Scope is required**, entered in a clear form with inclusion and exclusion fields. **Keywords are optional.** *(Q-001, Q-002)* | S03, S16 |
| DEC-009 | 2026-12-22 | **Nothing goes in without the researcher's approval**: not the search before it is sent, and not the papers before they enter the map. Papers are approved in a checklist. *(Q-010, Q-015)* | S03, S13, S16 |
| DEC-010 | 2026-12-22 | **The search is fully open to the researcher**: a live view that updates in place with estimated time, and the keywords and pairs used shown with the results. *(Q-011 to Q-013, Q-018)* | S03, S16, S20 |
| DEC-011 | 2026-12-22 | **Each paper shows 4 to 5 lines of information and a link** before the researcher decides on it. *(Q-016, Q-017)* | S03, S16 |
| DEC-012 | 2026-12-22 | **We run our own experiments on themes**: are they right, and are important ones missed? *(Q-023)* | S22, S25 |
| DEC-013 | 2026-12-22 | **Every main theme has citations and evidence**, and opens to show its relationships and citations. *(Q-026, Q-028)* | S15, S25 |
| DEC-014 | 2026-12-22 | **The app never invents a relationship.** Without a real link, themes stay separate. We test this behaviour. *(Q-031, Q-032)* | S08, S13, S14, S22 |
| DEC-015 | 2026-12-22 | **Researchers can fork a map, edit relationships and remove themes.** The app may politely point out that papers disagree, but the researcher decides. *(Q-033 to Q-035)* | S09, S14, S15 |
| DEC-016 | 2026-12-22 | **When corrected, the app asks why, shows what it understood with an example, and saves it only after approval.** *(Q-036 to Q-038)* | S26 |
| DEC-017 | 2026-12-22 | **Every AI task has a written protocol and rules.** *(Q-040)* | S11, S13, S14 |
| DEC-018 | 2026-12-22 | **The details section shows** the claim, disputes, findings, paper citations and evidence. *(Q-043)* | S12, S16 |
| DEC-019 | 2026-12-22 | **New relationships use a fixed form**: label, definition, what it is, what it is not, and examples if wanted. The AI then repeats the meaning in its own words with an example. *(Q-044, Q-045)* | S09 |
| DEC-020 | 2026-12-22 | **Every protocol contains rules, do's, don'ts and example scenarios** that show the reasoning. Adds to DEC-017. *(Q-048)* | S11, S13, S14 |
| DEC-021 | 2026-12-22 | **Feedback needs a reason, for approving and disapproving.** The AI shows its understanding, reasoning and an example. The researcher can correct it until it is final, and only then is it logged. Adds to DEC-016. *(Q-049 to Q-052)* | S26 |
| DEC-022 | 2026-12-22 | **Saved feedback shapes later work.** It is passed to the AI in its prompts, and the researcher can see it. *(Q-053 to Q-055)* | S11, S16, S26 |
| DEC-023 | 2026-12-22 | **Always show how much of a paper was read**: full text, abstract only, or only certain parts. *(Q-057)* | S04, S16 |
| DEC-024 | 2026-12-22 | **Liked items carry a visible symbol.** *(Q-061)* | S16, S17 |
| DEC-025 | 2026-12-22 | **Exports are PDF or PNG only for now.** The map can be exported alone, in either one. *(Q-065, Q-066)* | S18 |
| DEC-026 | 2026-12-22 | **The project export holds** the map, details, notes, citations, findings and the researcher's logged changes. **Each export starts with the AI model used and its settings.** *(Q-068, Q-069)* | S10, S18 |

## Waiting for you

My smaller questions are in [QUESTIONS.md](QUESTIONS.md), numbered `ASK-01` onwards.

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
| Reinforcement learning | The spec leaves it out, but you want the app to learn from feedback. **Meaning now settled (DEC-022):** feedback is saved and passed to the AI in its prompts, and the model is not retrained. The spec wording still needs updating. | S26 |
| Export formats | The spec promises notes as a document and a reference file for citation tools. You now want PDF or PNG only (DEC-025, ASK-42). | S18 |

## Notes to remember

- **The product spec needs an update once S03 is settled.** Its steps 3 and 4 do not yet include the scope form, keywords, filters or the live view (DEC-008 to DEC-011).
- **It also needs an update once S15, S25 and S26 are settled**, for forking maps and learning from corrections (DEC-015, DEC-016). The same goes for S04, S17 and S18: the reading badge, likes and exports (DEC-023 to DEC-026).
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
