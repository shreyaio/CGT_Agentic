# Architecture log

This folder records how we design Evidence Atlas: every question, every decision, and every change of mind.

| File | What it holds |
|---|---|
| [QUESTIONS.md](QUESTIONS.md) | Every question you ask, in your own words, with its status |
| [DECISIONS.md](DECISIONS.md) | What we agreed, why, and what it replaced. Also the choices still waiting for you. |
| [SECTIONS.md](SECTIONS.md) | The project divided into sections, and what each must settle |
| `sections/` | One detailed file per section, created when we start on it, from [the template](sections/_TEMPLATE.md) |

The product itself is described in [EVIDENCE_ATLAS_SPEC.md](../EVIDENCE_ATLAS_SPEC.md). That file says **what** we build. This folder says **how**.

**New here? Read in this order:** the spec, then [S00](sections/S00-foundation.md), then [DECISIONS.md](DECISIONS.md).

## Rules for keeping it up to date

1. **Log first, answer second.** A new question gets a number before it is discussed.
2. **Your words stay as you wrote them.** Any interpretation goes in a separate line.
3. **Only you make a decision "Agreed".** A recommendation stays "Proposed" until you say yes.
4. **Nothing is deleted.** When a decision changes, the old one is marked "Replaced by DEC-xxx" and the new one says why.
5. **Everything is linked.** A question points to its section and decision, and a decision points back.
6. **Every change updates all affected files in the same commit**: the question, the decision, the section, and the product spec if the product changes.
7. **Simple language.** A technical term is explained the first time it appears in a file.

## How one section gets finished

1. Collect all questions for the section.
2. Lay out the realistic options, with one recommendation.
3. You choose, and the decision is logged.
4. Check it against the sections it touches.
5. Mark the section "Settled". It can be reopened later.

## Numbering

`S05` section · `Q-001` your question · `DEC-001` decision · `OPEN-01` a choice waiting for you · `ASK-01` a question from me to you · `RISK-01` a problem to watch

## Moving to the new repository

Copy these, keeping the same folder layout so the links between them still work:

| Copy | What it is |
|---|---|
| `EVIDENCE_ATLAS_SPEC.md` | What we are building |
| `UNDERSTANDING.md` | Part A: what we carry over. Part B: how the old project worked. |
| `PRODUCT_DIRECTION_V2.md` | Background: why this idea was chosen |
| `architecture_log/` (the whole folder) | Questions, decisions, sections, and the `sections/` folder inside it |

**Do not copy:** the old code, the old `README.md`, `CGT_V2_Fixes.md` or `PRODUCT_DIRECTION.md`. What matters from them is already in Part A.

**Do not delete the old repository.** The original plans exist only in its history.

The new repository needs its own short `README.md`. We write it after the first research results, so it only claims what is true.
