# Question log

**Status:** New → Discussing → Answered, or Parked (with a reason)

**Type:** *Requirement* = you said it must be so · *Question* = needs an answer · *Idea* = you suggested it, not yet decided

A requirement can be agreed while **how** we build it is still open. That is why its status is still New.

## Overview

| ID | Type | Topic | Section | Status | Decision |
|---|---|---|---|---|---|
| Q-001 | Requirement | Scope form | S03 (also S16) | New | DEC-008 |
| Q-002 | Requirement | Researcher's own keywords | S03 (also S16) | New | DEC-008 |
| Q-003 | Question | Getting scope and keywords into the pipeline | S03 (also S02, S20) | New | - |
| Q-004 | Question | Weight of query, scope and keywords | S03 (also S05) | New | - |
| Q-005 | Question | How the combined search runs | S03 (also S02, S05) | New | - |
| Q-006 | Question | Checking that everything was used | S03 (also S22) | New | - |
| Q-007 | Question | Other inputs beyond scope and keywords | S03 | New | - |
| Q-008 | Idea | Publication year filter | S03 (also S02) | New | - |
| Q-009 | Idea | Paper ranking filter | S03 (also S02) | New | - |
| Q-010 | Requirement | Approve the search before it is sent | S03 (also S13, S16) | New | DEC-009 |
| Q-011 | Requirement | Live view of the work | S16 (also S20) | New | DEC-010 |
| Q-012 | Requirement | What the live view shows | S16 (also S03, S20) | New | DEC-010 |
| Q-013 | Requirement | Estimated time | S16 (also S20) | New | DEC-010 |
| Q-014 | Idea | Log file and telemetry | S23 (also S20, S21) | New | - |
| Q-015 | Requirement | Paper approval checklist | S03 (also S16) | New | DEC-009 |
| Q-016 | Requirement | Short description of each paper | S03 (also S10, S16) | New | DEC-011 |
| Q-017 | Requirement | Link to the paper itself | S03 (also S02, S16) | New | DEC-011 |
| Q-018 | Requirement | Show the keywords and pairs used | S03 (also S05, S16) | New | DEC-010 |

---

## Batch 1: scope, search, live view and paper approval (2026-12-22)

### Before the search

#### Q-001: Scope form
- **Type:** Requirement
- **Section:** S03 (also S16)
- **In your words:** "researchers should be able to enter their own scope as well formatted nicely, like showing them different fields like inclusion, exclusion"
- **What I understood:** A neat form with separate fields, including what to include and what to exclude. Filling in the scope is required.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-008

#### Q-002: Researcher's own keywords
- **Type:** Requirement
- **Section:** S03 (also S16)
- **In your words:** "The scope is necessary, keywords are optional."
- **What I understood:** Researchers can add their own keywords next to the scope, but do not have to.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-008

#### Q-003: Getting scope and keywords into the pipeline
- **Type:** Question
- **Section:** S03 (also S02, S20)
- **In your words:** "how do we get the scope and new keywords accommodated in the pipeline?"
- **What I understood:** Which steps use the scope and the keywords, and how they are passed along.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-004: Weight of query, scope and keywords
- **Type:** Question
- **Section:** S03 (also S05)
- **In your words:** "how would we accommodate the weight of scope, keywords, along with the query?"
- **What I understood:** How much each of the three should count when papers are searched and ranked.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-005: How the combined search runs
- **Type:** Question
- **Section:** S03 (also S02, S05)
- **In your words:** "How would the search take place with all these included?"
- **What I understood:** The actual search, step by step, when a query, scope, keywords and filters are all present.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-006: Checking that everything was used
- **Type:** Question
- **Section:** S03 (also S22)
- **In your words:** "And how will the checks see if all of these are included? Will there be any checks for these as well?"
- **What I understood:** Whether there is a check that the scope, keywords and filters were really followed, and how it works.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-007: Other inputs beyond scope and keywords
- **Type:** Question
- **Section:** S03
- **In your words:** "And do you have anything other than scope and keywords?"
- **What I understood:** What else the researcher could set before the search.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-008: Publication year filter
- **Type:** Idea
- **Section:** S03 (also S02)
- **In your words:** "like from 2020 to 2025 only, the papers from those years only"
- **What I understood:** A from-year and a to-year.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-009: Paper ranking filter
- **Type:** Idea
- **Section:** S03 (also S02)
- **In your words:** "if they want only Q1 papers or if they want only Q2 papers, or if they are accepting all the papers"
- **What I understood:** A choice of Q1, Q2 or all papers, based on ranking.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-010: Approve the search before it is sent
- **Type:** Requirement
- **Section:** S03 (also S13, S16)
- **In your words:** "the researcher should approve everything before passing on this query. Like researchers should be approving on everything. Nothing should be just added directly."
- **What I understood:** The app may suggest, but nothing is added to the search without a yes.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-009

### While the search runs

#### Q-011: Live view of the work
- **Type:** Requirement
- **Section:** S16 (also S20)
- **In your words:** "show the working of this entire thing in live, like in logs, like how Claude does"
- **What I understood:** A live activity area. It updates in place in one bar and does not pile up new lines.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-010

#### Q-012: What the live view shows
- **Type:** Requirement
- **Section:** S16 (also S03, S20)
- **In your words:** "So how the keywords are breaking down, what all keyword pairs there is, it is searching for the expanded keywords"
- **What I understood:** It shows how keywords break down, the keyword pairs, the expanded keywords, and the query being sent at that moment.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-010

#### Q-013: Estimated time
- **Type:** Requirement
- **Section:** S16 (also S20)
- **In your words:** "showing them all the live process with estimated time"
- **What I understood:** An estimate of the time, next to the live activity.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-010

#### Q-014: Log file and telemetry
- **Type:** Idea
- **Section:** S23 (also S20, S21)
- **In your words:** "So we can set up log file telemetry also if you want."
- **What I understood:** Possibly record the activity in a log file as well as showing it live.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

### After the papers arrive

#### Q-015: Paper approval checklist
- **Type:** Requirement
- **Section:** S03 (also S16)
- **In your words:** "it needs to definitely be a checklist form so that the researcher can approve"
- **What I understood:** Found papers appear as a checklist. Only approved papers can enter the map.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-009

#### Q-016: Short description of each paper
- **Type:** Requirement
- **Section:** S03 (also S10, S16)
- **In your words:** "So like a 4 to 5 line information, or why was this paper relevant, that needs to be provided for the researcher to see."
- **What I understood:** Each paper has 4 to 5 lines on what it is about or why it is relevant.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-011

#### Q-017: Link to the paper itself
- **Type:** Requirement
- **Section:** S03 (also S02, S16)
- **In your words:** "And then the researcher can click on the link and see the paper on itself, and then see if it is approved or not."
- **What I understood:** Each paper has a link, so the researcher can read it before deciding.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-011

#### Q-018: Show the keywords and pairs used
- **Type:** Requirement
- **Section:** S03 (also S05, S16)
- **In your words:** "The researcher should also be able to see the keywords that were used, the keyword pairs that were used, like in the final thing, so that everything is exposed to the researcher"
- **What I understood:** The results show which keywords and pairs were used, so the decision is an informed one.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-010

---

## My questions for you

Logged only. No need to answer now. The ones marked "Yes" shape the rest, so they are best answered first.

| ID | Topic | Question | About | Answer first? | Status |
|---|---|---|---|---|---|
| ASK-01 | Inclusion and exclusion | Are these strict rules (a paper that breaks one is removed) or preferences (it is ranked lower)? | Q-001, Q-004 | Yes | Waiting |
| ASK-02 | Your keywords | Should the app search them exactly as typed, or may it also suggest similar words for approval? | Q-002, Q-012 | Yes | Waiting |
| ASK-03 | Approving everything | One review screen for the whole search, or a yes at each step? And do later searches need approval too, such as looking for opposing evidence? | Q-010 | Yes | Waiting |
| ASK-04 | Keyword pairs | Do you mean two keywords searched together, such as "remote work" + "productivity"? Can it be three or more? | Q-012, Q-018 | Yes | Waiting |
| ASK-05 | Weights | Should the app set them, or can the researcher change them, for example with a slider? | Q-004 |  | Waiting |
| ASK-06 | Conflicts | If the question, scope and keywords disagree, which one wins? Or should the app stop and ask? | Q-003, Q-004 |  | Waiting |
| ASK-07 | Too few or too many papers | May the app suggest a wider or narrower search, for the researcher to approve? | Q-005, Q-010 |  | Waiting |
| ASK-08 | Source of rankings | Q1 and Q2 describe a journal, not a single paper. They can differ by ranking list, field and year. Which list do we trust, and are we allowed to use it? | Q-009 |  | Waiting |
| ASK-09 | Unranked work | What happens to conference papers, preprints and journals with no ranking when someone picks "Q1 only"? | Q-009 |  | Waiting |
| ASK-10 | Filters and fairness | A strict filter or a one-sided keyword can hide opposing evidence. Should the app warn the researcher before searching? | Q-006, Q-008, Q-009 |  | Waiting |
| ASK-11 | More filters | Which of these are useful: study type, language, country, full paper available, peer reviewed, number of citations? | Q-007 |  | Waiting |
| ASK-12 | The 4 to 5 lines | Should they say what the paper is about, why it is relevant, or both? Should AI write them, or should they come from the paper's own summary? What if a paper has no summary? | Q-016 |  | Waiting |
| ASK-13 | Checklist | Do papers start ticked or unticked? With 150 papers, can the researcher approve several at once? Should a rejection ask for a reason? | Q-015 |  | Waiting |
| ASK-14 | Live view afterwards | The bar updates in place. Should the full history still be there to open later? | Q-011, Q-014 |  | Waiting |
| ASK-15 | Log file | Is it for the researcher, for us as builders, or both? May any of it leave the researcher's machine? | Q-014 |  | Waiting |
| ASK-16 | Changing the scope later | If the scope changes after the map is built, what happens to papers already approved? | Q-001, Q-015 |  | Waiting |

---

## Your original messages

### Batch 1 (2026-12-22)

> Okay, so now the questions are: or some of my suggestions are, first, researchers should be able to enter their own scope as well formatted nicely, like showing them different fields like inclusion, exclusion, and if they want to enter their own keywords too along with it, they should be able to do that. The scope is necessary, keywords are optional. Building on this, how do we get the scope and new keywords accommodated in the pipeline? Like for searching, how would we accommodate the weight of scope, keywords, along with the query? How would the search take place with all these included? And how will the checks see if all of these are included? Will there be any checks for these as well? So, this is something related to search. So, we need to get this together as well. And do you have anything other than scope and keywords? Maybe we can add some filters as well that the user can set in before passing the query on, like publication year, how much time difference they want, like from 2020 to 2025 only, the papers from those years only, like, and also rankings of different papers, like if they want only Q1 papers or if they want only Q2 papers, or if they are accepting all the papers. That is also nice. So like filters, we can put some filters in there. Second thing, the researcher should approve everything before passing on this query. Like researchers should be approving on everything. Nothing should be just added directly. Then, after the researcher has passed on the query, show live the working show the working of this entire thing in live, like in logs, like how Claude does. What it is doing, it is running a command. So there you can show something like the keywords breaking down, how the keywords are breaking down, what query is being sent, like being updated every time. It doesn't have to be new logs every time, it just has to be updated in that bar every time. So how the keywords are breaking down, what all keyword pairs there is, it is searching for the expanded keywords, taking all the live process in, showing them all the live process with estimated time, showing all the live activity. So we can set up log file telemetry also if you want. Now, after approving the paper, so yes, the researcher will definitely approve the papers first, before entering the map. Nothing goes without the approval of researcher. And also, there should be a thing like after the papers has have come, okay, it needs to definitely be a checklist form so that the researcher can approve. But also, the researcher should get an idea about what the paper is before approving. So like a 4 to 5 line information, or why was this paper relevant, that needs to be provided for the researcher to see. And then the researcher can click on the link and see the paper on itself, and then see if it is approved or not. The researcher should also be able to see the keywords that were used, the keyword pairs that were used, like in the final thing, so that everything is exposed to the researcher, and they can make an informed decision about the process. So can you log this section first? You don't have to give any answer right now. Just log it in proper point wise manner. If you have any questions of your own, you can log it there as well.
