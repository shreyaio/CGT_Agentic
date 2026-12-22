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
| Q-019 | Question | How a mind map gets built | S15 (also S08, S25) | New | - |
| Q-020 | Question | Framework for finding themes | S25 | New | - |
| Q-021 | Question | Protocol for finding themes | S25 (also S11) | New | - |
| Q-022 | Question | Validating the themes | S22 (also S25) | New | - |
| Q-023 | Requirement | Our own experiments on themes | S22 (also S25) | New | DEC-012 |
| Q-024 | Question | Length of a theme | S25 (also S15) | New | - |
| Q-025 | Question | What goes inside a theme | S25 (also S15) | New | - |
| Q-026 | Requirement | Citations and evidence for every theme | S25 (also S07) | New | DEC-013 |
| Q-027 | Question | How the map is shown | S15 (also S16) | New | - |
| Q-028 | Requirement | Click or zoom in to open | S15 (also S16) | New | DEC-013 |
| Q-029 | Question | How relationships are made | S08 (also S11) | New | - |
| Q-030 | Question | When there is no theme or no relationship | S08 (also S14, S25) | New | - |
| Q-031 | Requirement | Never fill the gap | S14 (also S08, S13) | New | DEC-014 |
| Q-032 | Requirement | Test that it does not fill the gap | S22 (also S14) | New | DEC-014 |
| Q-033 | Requirement | Edit relationships and remove themes | S15 (also S08) | New | DEC-015 |
| Q-034 | Requirement | Fork the original map | S15 (also S19) | New | DEC-015 |
| Q-035 | Requirement | Polite flag, researcher decides | S14 (also S09, S15) | New | DEC-015 |
| Q-036 | Requirement | Ask why something was wrong | S26 (also S16) | New | DEC-016 |
| Q-037 | Requirement | Show what it understood | S26 (also S14) | New | DEC-016 |
| Q-038 | Requirement | Save only after approval | S26 (also S17) | New | DEC-016 |
| Q-039 | Idea | RL logs | S26 | Parked (you will explain later) | - |
| Q-040 | Requirement | Protocols and rules for every AI task | S11 (also S13, S14) | New | DEC-017 |
| Q-041 | Question | One base or separate lanes | S20 (also S05, S12, S15) | New | - |
| Q-042 | Question | RAG for mind maps | S05 (also S15) | New | - |
| Q-043 | Requirement | What the details section shows | S16 (also S07, S12) | New | DEC-018 |
| Q-044 | Requirement | Form for a new relationship | S09 | New | DEC-019 |
| Q-045 | Requirement | The AI repeats the definition | S09 (also S14) | New | DEC-019 |
| Q-046 | Question | Format of the AI's reply | S09 (also S11) | New | - |
| Q-047 | Idea | Pydantic AI instead of LangGraph | S20 (also S09, S11) | New | - |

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

## Batch 2: mind maps, themes, relationships, corrections and details (2026-12-22)

### Finding the main themes

#### Q-019: How a mind map gets built
- **Type:** Question
- **Section:** S15 (also S08, S25)
- **In your words:** "how does a mind map get built?"
- **What I understood:** The steps from approved papers to a finished map.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-020: Framework for finding themes
- **Type:** Question
- **Section:** S25
- **In your words:** "What is the framework that we're using for it to identify the main themes?"
- **What I understood:** Which method or framework finds the main themes.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-021: Protocol for finding themes
- **Type:** Question
- **Section:** S25 (also S11)
- **In your words:** "Then what will be the protocol for it to identify the main Main themes."
- **What I understood:** The exact rules and steps the app must follow when it picks themes.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-022: Validating the themes
- **Type:** Question
- **Section:** S22 (also S25)
- **In your words:** "how do we validate that these are the main themes?"
- **What I understood:** How we show the themes are correct.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-023: Our own experiments on themes
- **Type:** Requirement
- **Section:** S22 (also S25)
- **In your words:** "we will have to run some experiments on our own as well to see that our app is working correctly and it is identifying the main themes. It is not missing out on many of the main themes."
- **What I understood:** We test two things ourselves: the themes are right, and important ones are not missed.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-012

#### Q-024: Length of a theme
- **Type:** Question
- **Section:** S25 (also S15)
- **In your words:** "the main themes be one or two words or full sentences"
- **What I understood:** Whether a theme is a short name or a full sentence.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-025: What goes inside a theme
- **Type:** Question
- **Section:** S25 (also S15)
- **In your words:** "So we need to decide on that also, what goes in the main themes."
- **What I understood:** What a theme contains, besides its relationships and citations.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-026: Citations and evidence for every theme
- **Type:** Requirement
- **Section:** S25 (also S07)
- **In your words:** "we need to have citations for each of the main themes with evidence"
- **What I understood:** No theme without citations and the evidence behind them.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-013

### Showing the map

#### Q-027: How the map is shown
- **Type:** Question
- **Section:** S15 (also S16)
- **In your words:** "How are we going to show the mind map?"
- **What I understood:** The visual design: points (nodes), lines (edges) and how evidence appears on them.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-028: Click or zoom in to open
- **Type:** Requirement
- **Section:** S15 (also S16)
- **In your words:** "you can click on one of the edges or you can scroll into the edges and it expands and it lets you see what inside there is in the main theme"
- **What I understood:** Clicking or zooming in opens a part of the map to show its relationships and citations.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-013

### Relationships between themes

#### Q-029: How relationships are made
- **Type:** Question
- **Section:** S08 (also S11)
- **In your words:** "how will it establish relationship between each theme? So what are the protocols for the model to do so?"
- **What I understood:** The rules and steps for deciding that two themes are linked.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-030: When there is no theme or no relationship
- **Type:** Question
- **Section:** S08 (also S14, S25)
- **In your words:** "What happens when there is no theme or no relation between two main themes? What will the model do then? How to get the model aligned with it?"
- **What I understood:** What the app does and shows when it finds nothing, and how we make the model behave that way.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-031: Never fill the gap
- **Type:** Requirement
- **Section:** S14 (also S08, S13)
- **In your words:** "If there is no theme, then I want it kept separate. The model need not fill the void just because it is asked to."
- **What I understood:** If there is no real link, the themes stay separate. The app does not make one up.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-014

#### Q-032: Test that it does not fill the gap
- **Type:** Requirement
- **Section:** S22 (also S14)
- **In your words:** "And we will need to validate this behavior as well."
- **What I understood:** We test that the app really leaves unrelated themes separate.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-014

### Changes by the researcher

#### Q-033: Edit relationships and remove themes
- **Type:** Requirement
- **Section:** S15 (also S08)
- **In your words:** "they can make their edits to the relation as well and remove the required themes as well"
- **What I understood:** The researcher can change links and remove themes.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-015

#### Q-034: Fork the original map
- **Type:** Requirement
- **Section:** S15 (also S19)
- **In your words:** "they should be able to fork the original mind map and then they can make their own changes in it"
- **What I understood:** The researcher makes a copy (a fork) and changes that. The original remains.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-015

#### Q-035: Polite flag, researcher decides
- **Type:** Requirement
- **Section:** S14 (also S09, S15)
- **In your words:** "polite flag to point out if the researcher is making a wrong suggestion. But yeah, the researcher has the authority to approve or not approve of a change."
- **What I understood:** If the papers say otherwise, the app says so politely. The researcher has the final say. You repeated this for the case "A supports B, but papers say otherwise".
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-015

### Learning from corrections

#### Q-036: Ask why something was wrong
- **Type:** Requirement
- **Section:** S26 (also S16)
- **In your words:** "I want the system to pop up a box saying that why did you think that the above relation or the above thing was wrong"
- **What I understood:** When the researcher corrects something, a box asks what was wrong and what was expected.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-016

#### Q-037: Show what it understood
- **Type:** Requirement
- **Section:** S26 (also S14)
- **In your words:** "I want the model to basically show its understanding of it"
- **What I understood:** The app repeats the correction in its own words, with an example, and asks if that is right.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-016

#### Q-038: Save only after approval
- **Type:** Requirement
- **Section:** S26 (also S17)
- **In your words:** "if the researcher approves, then the model can add this new behavior"
- **What I understood:** The new behaviour is saved to that researcher's log only after a yes.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-016

#### Q-039: RL logs
- **Type:** Idea
- **Section:** S26
- **In your words:** "I will talk about these RL logs later."
- **What I understood:** You will explain these logs later.
- **Status:** Parked (you will explain later)
- **Answer:** not yet
- **Decision:** -

### Rules for the AI

#### Q-040: Protocols and rules for every AI task
- **Type:** Requirement
- **Section:** S11 (also S13, S14)
- **In your words:** "every set of LLM actions or even different tasks which does not even involve actions, they should require protocols and rules"
- **What I understood:** Every job given to an AI model has a written protocol and rules, whether or not it takes an action.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-017

### The details section

#### Q-041: One base or separate lanes
- **Type:** Question
- **Section:** S20 (also S05, S12, S15)
- **In your words:** "are we having different architecture lanes for mind maps and the detail section, or are we going to have a base architecture and then two arms"
- **What I understood:** Whether maps and details are two separate systems, or two arms of one shared base.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-042: RAG for mind maps
- **Type:** Question
- **Section:** S05 (also S15)
- **In your words:** "is there rag for mind maps as well? How will it be?"
- **What I understood:** Whether maps also use RAG (finding passages first, then having the AI answer from them), as the details section probably does.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-043: What the details section shows
- **Type:** Requirement
- **Section:** S16 (also S07, S12)
- **In your words:** "the claim, whatever the claim is, disputes found, findings, paper citations, evidence based"
- **What I understood:** The claim, the disputes found, the findings, the paper citations and the evidence.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-018

### Adding a new relationship

#### Q-044: Form for a new relationship
- **Type:** Requirement
- **Section:** S09
- **In your words:** "Specify the label and its definition, what it is, what it is not, so that the model understands better. Can give some sample examples as well."
- **What I understood:** A fixed set of fields: label, definition, what it is, what it is not, and sample examples if wanted. The built-in relationships are defined in the same way.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-019

#### Q-045: The AI repeats the definition
- **Type:** Requirement
- **Section:** S09 (also S14)
- **In your words:** "it will repeat the definition what the researcher gave, gives you the meaning, like in its own words"
- **What I understood:** The AI gives the meaning in its own words with a sample example, so the researcher can see if it understood.
- **Status:** New
- **Answer:** not yet
- **Decision:** DEC-019

#### Q-046: Format of the AI's reply
- **Type:** Question
- **Section:** S09 (also S11)
- **In your words:** "there will be some protocol for AI here as well, format on how to show the answer, fields of what is needed to be asked"
- **What I understood:** The fixed format for how the AI shows its understanding, and what it must ask.
- **Status:** New
- **Answer:** not yet
- **Decision:** -

#### Q-047: Pydantic AI instead of LangGraph
- **Type:** Idea
- **Section:** S20 (also S09, S11)
- **In your words:** "I think Pydantic AI is good"
- **What I understood:** You prefer Pydantic AI over LangGraph, because it is better at checking that answers fit a fixed structure (schema validation).
- **Status:** New
- **Answer:** not yet
- **Decision:** -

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
| ASK-17 | Name of a theme | Short name, full sentence, or a short name with a sentence below it? | Q-024 | Yes | Waiting |
| ASK-18 | Approving themes | Should the researcher approve the themes before the app looks for relationships? You said nothing goes in without approval. | Q-019, Q-021 | Yes | Waiting |
| ASK-19 | The "why was this wrong?" box | Should it appear for every change, or only for changes to themes and relationships, and not for colour or position? Can the researcher skip it? | Q-036 | Yes | Waiting |
| ASK-20 | How far a correction reaches | Does it apply to that one link, that map, the whole project, or all future projects? | Q-038 | Yes | Waiting |
| ASK-21 | What "reinforcement learning" means here | Do you mean saving approved corrections as rules and examples the model must follow? Or training the model itself? We only use outside AI services for now. | Q-036 to Q-039 | Yes | Waiting |
| ASK-22 | Pydantic AI | Should it replace LangGraph completely, including long jobs that pause for approval? Or only be used for structured answers? | Q-047 | Yes | Waiting |
| ASK-23 | Click or zoom | You mentioned opening the edges to see inside a theme. Should both open: a theme (node) and a relationship (edge)? What does each show? | Q-028 |  | Waiting |
| ASK-24 | Number of themes | Does the app decide how many, or can the researcher choose, for example "about 8"? Are there sub-themes? | Q-020, Q-021 |  | Waiting |
| ASK-25 | Showing "no relationship" | Should the app only leave themes apart, or also say "we checked, and found no link"? | Q-030 |  | Waiting |
| ASK-26 | Forks | When new papers are approved, should they update the original only, or the forks too? | Q-034 |  | Waiting |
| ASK-27 | Details section | Is it a panel beside the map, a full page, or both? | Q-043 |  | Waiting |
| ASK-28 | Judges for our experiments | Who can say whether the themes are right: you, other researchers, or published review papers? How many topics should we test? | Q-022, Q-023 |  | Waiting |
| ASK-29 | If the AI keeps misunderstanding | After how many tries should it stop, and what happens then? | Q-037, Q-045 |  | Waiting |

---

## Problems to watch

My own thoughts on what could go wrong. Each one needs an answer when we design its section.

| ID | Problem | Why it matters | About |
|---|---|---|---|
| RISK-01 | There is no single correct list of themes | Two experts can group the same papers differently. "Accuracy" needs something to compare with. | Q-022, Q-023 |
| RISK-02 | Different results each time | The same papers could give different themes on a second run. Researchers would stop trusting the map. | Q-020, Q-023 |
| RISK-03 | Small but important themes get lost | Grouping favours big topics. A theme found in only two papers may matter most. | Q-023 |
| RISK-04 | One-sided papers give one-sided themes | Theme finding can be perfect and the map still misleading, if the approved papers lean one way. | Q-022, Q-015 |
| RISK-05 | Similar is not the same as related | Two themes can share words, or appear in the same papers, without any real link. | Q-029 |
| RISK-06 | "No link" can mean three things | There is really none, there are too few papers to tell, or our search missed it. These must not look the same. | Q-030, Q-031 |
| RISK-07 | Too careful is also a failure | If we push hard against invented links, the app may miss real ones. We must measure both mistakes. | Q-031, Q-032 |
| RISK-08 | A real citation can still be the wrong one | The paper exists, but the quote does not back the theme. Each one needs a check. | Q-026 |
| RISK-09 | Correct shape is not correct content | Schema validation proves an answer has the right fields. It does not prove that it is true. | Q-044, Q-047 |
| RISK-10 | Repeating is not understanding | The AI may explain a definition nicely and still apply it wrongly. It has to be tried on real cases, including ones that do not fit. | Q-037, Q-045 |
| RISK-11 | Corrections can teach it to agree with everything | If it learns from every correction, it may slowly learn to flatter. Corrections must not be able to change what the papers say. | Q-035, Q-038 |
| RISK-12 | One correction applied too widely | A fix meant for one link could quietly change many others. | Q-038 |
| RISK-13 | Saved rules pile up and clash | After months, a new rule may contradict an old one, or the built-in rules. | Q-038, Q-040 |
| RISK-14 | A definition can be used to get around the rules | Someone could define a relationship as "always choose this one". Custom text must never override the safety rules. | Q-044 |
| RISK-15 | Too many boxes | If every small change opens a box, people will click through without reading. Then the approvals mean nothing. | Q-036, Q-010 |
| RISK-16 | The map and the details could disagree | If they use separate lanes, they may say different things about the same claim. | Q-041, Q-042 |
| RISK-17 | Forks drift apart | An old fork may keep showing a claim that newer papers have changed. | Q-034 |

---

## Your original messages

### Batch 1 (2026-12-22)

> Okay, so now the questions are: or some of my suggestions are, first, researchers should be able to enter their own scope as well formatted nicely, like showing them different fields like inclusion, exclusion, and if they want to enter their own keywords too along with it, they should be able to do that. The scope is necessary, keywords are optional. Building on this, how do we get the scope and new keywords accommodated in the pipeline? Like for searching, how would we accommodate the weight of scope, keywords, along with the query? How would the search take place with all these included? And how will the checks see if all of these are included? Will there be any checks for these as well? So, this is something related to search. So, we need to get this together as well. And do you have anything other than scope and keywords? Maybe we can add some filters as well that the user can set in before passing the query on, like publication year, how much time difference they want, like from 2020 to 2025 only, the papers from those years only, like, and also rankings of different papers, like if they want only Q1 papers or if they want only Q2 papers, or if they are accepting all the papers. That is also nice. So like filters, we can put some filters in there. Second thing, the researcher should approve everything before passing on this query. Like researchers should be approving on everything. Nothing should be just added directly. Then, after the researcher has passed on the query, show live the working show the working of this entire thing in live, like in logs, like how Claude does. What it is doing, it is running a command. So there you can show something like the keywords breaking down, how the keywords are breaking down, what query is being sent, like being updated every time. It doesn't have to be new logs every time, it just has to be updated in that bar every time. So how the keywords are breaking down, what all keyword pairs there is, it is searching for the expanded keywords, taking all the live process in, showing them all the live process with estimated time, showing all the live activity. So we can set up log file telemetry also if you want. Now, after approving the paper, so yes, the researcher will definitely approve the papers first, before entering the map. Nothing goes without the approval of researcher. And also, there should be a thing like after the papers has have come, okay, it needs to definitely be a checklist form so that the researcher can approve. But also, the researcher should get an idea about what the paper is before approving. So like a 4 to 5 line information, or why was this paper relevant, that needs to be provided for the researcher to see. And then the researcher can click on the link and see the paper on itself, and then see if it is approved or not. The researcher should also be able to see the keywords that were used, the keyword pairs that were used, like in the final thing, so that everything is exposed to the researcher, and they can make an informed decision about the process. So can you log this section first? You don't have to give any answer right now. Just log it in proper point wise manner. If you have any questions of your own, you can log it there as well.

### Batch 2 (2026-12-22)

> The next set of questions is related to the tech behind mind maps as well. So, how does a mind map get built? Like, how does it identify the main themes? What is the framework that we're using for it to identify the main themes? And how do we validate that these are the main themes? Right, because we will have to run some experiments on our own as well to see that our app is working correctly and it is identifying the main themes. It is not missing out on many of the main themes. The accuracy is rightly so. So we have to look into that as well. Then what will be the protocol for it to identify the main Main themes. Well, the main themes be one or two words or full sentences, and then we need to have citations for each of the main themes with evidence. So, how will we design that in the mind map? Like, there is this map, there are edges, there are nodes, and then you can click on one of the edges or you can scroll into the edges and it expands and it lets you see what inside there is in the main theme. Like, you can see the relationships of this main theme with other main themes. Or you can see the citations for this as well. Evidence based, obviously. So we need to decide on that also, what goes in the main themes. How are we going to show this? How are we going to show the mind map? How are we going to identify the main themes, validate them? For accuracy? Then next is, how will it establish relationship between each theme? So what are the protocols for the model to do so? What happens when there is no theme or no relation between two main themes? What will the model do then? How to get the model aligned with it? To prevent any hallucination. If there is no theme, then I want it kept separate. The model need not fill the void just because it is asked to. That leads to a hallucination problem. So we need to keep the model aligned this points towards AI safety and AI alignment. So we need to see how we will do this. And we will need to validate this behavior as well. Also, the researcher is at the full ability they can make their edits to the relation as well and remove the required themes as well. Like, they should be able to fork the original mind map and then they can make their own changes in it. But there will be suggestions as well. Like was said in the V2MD, there can be suggestions as well. To the researcher, like polite flag to point out if the researcher is making a wrong suggestion. But yeah, the researcher has the authority to approve or not approve of a change. Just like in Claude Code, also, if like a researcher makes a change, I want the system to pop up a box saying that why did you think that the above relation or the above thing was wrong, so that the model gets An explanation of what it was doing wrong, and what was expected. Instead, so this is kind of like reinforcement learning. So that the model understands and I need the model to double check it with the researcher. Like if suppose a researcher says that this relation was wrong because so and so, then I want the model to basically show its understanding of it, that okay, so you want okay, so this behavior should actually be like this according to what you said, using an example, show it so that the model is showing a perfect example, and if the researcher approves, then the model can add this new behavior add this new customizability from the researcher in their logs. I will talk about these RL logs later. So this is also a reinforcement learning type of AI safety. Very important for AI safety. And AI alignment is every set of LLM actions or even different tasks which does not even involve actions, they should require protocols and rules. Every of those should require protocol and rules. Protocols and rules are very important. Then I wanted to talk about the details side of the project. Like where which will probably be more rack based if I'm right. Retrieval augmented generation. So are we having different architecture lanes for mind maps and the detail section, or are we going to have a base architecture and then two arms, um, so like is there rag for mind maps as well? How will it be? And like in details section, I wanted like this, that the claim, whatever the claim is, disputes found, findings, paper citations, evidence based. To fill in a relationship, like if they want, the researcher wants to add a new relationship, so they need to specify the label and its definition as it is done for each of the relationships. So there will be a fixed schema, and also note, I think pedantic AI would be very good use here. Rather than landgraph. Ha. Because it is better for schema validation as well. So I think Pydantic AI is good. Specify the label and its definition, what it is, what it is not, so that the model understands better. Can give some sample examples as well. So this is all need to be done by the researcher. So these will be some fields that can be filled out so that the model understands well of what that label is supposed to function as and can make more informed judgments about the relations. Then for AI alignment, it repeats definition. So now the AI will check if it is, getting it. So it will show the researcher that it will repeat the definition what the researcher gave, gives you the meaning, like in its own words, in its own reasoning. The AI will give you the meaning and sample example to showcase what it has understood. So this, so there will be some protocol for AI here as well, format on how to show the answer, fields of what is needed to be asked. And also I like the idea that you said, that A supports B but papers say otherwise, so like a polite flag, as I mentioned before, so the researcher can approve or not approve. So you can add this section as well, and yeah, you can add your thoughts as well. Thoughts as in more problems if you think there are any.
