# Sections of the project

The project is divided into **27 sections**: the foundation, one on scope, then 25 in 6 groups. Each lists what we must settle. This is a first version: your questions may add, split or merge sections.

All sections are **Not started** unless marked otherwise in the overview.

S25 and S26 were added after your second batch of questions. They have the highest numbers, but sit in the group where they belong.

## Overview

| Section | Name | Group | Status |
|---|---|---|---|
| S00 | [Foundation](sections/S00-foundation.md) | Start | In discussion |
| S01 | Product scope | Start | Not started |
| S02 | Paper sources and connections | A | Not started |
| S03 | Understanding the question and choosing papers | A | Collecting questions |
| S04 | Reading papers and splitting them up | A | Collecting questions |
| S05 | Search and retrieval | A | Collecting questions |
| S06 | Finding the claims | B | Not started |
| S07 | Checking claims and giving labels | B | Not started |
| S25 | Main themes | B | Collecting questions |
| S08 | Knowledge graph | B | Collecting questions |
| S09 | Custom relationships | B | Collecting questions |
| S10 | AI models and keys | C | Not started |
| S11 | Prompts and custom instructions | C | Collecting questions |
| S12 | Asking, checking claims and checking drafts | C | Collecting questions |
| S13 | AI safety | C | Not started |
| S14 | AI alignment and honesty | C | Collecting questions |
| S26 | Learning from the researcher's corrections | C | Collecting questions |
| S15 | Mind maps | D | Collecting questions |
| S16 | Screens and user journey | D | Collecting questions |
| S17 | Notes, pins, history and feedback | D | Collecting questions |
| S18 | Taking work out | D | Collecting questions |
| S19 | Data storage and versions | E | Not started |
| S20 | App engine and background work | E | Collecting questions |
| S21 | Accounts, privacy and keys | E | Not started |
| S22 | Testing and the public trust page | F | Collecting questions |
| S23 | Putting it online and running it | F | Not started |
| S24 | Reusing or dropping old code, and build order | F | Not started |

## How the parts connect

```
Building the map
  S02 sources ─► S03 choose papers ─► S04 read and split ─► S06 find claims
      ─► S07 check claims ─► S25 find themes ─► S08 link themes ─► S15 mind maps

Asking for details
  question ─► S05 search ─► S12 answer ─► S07 check the answer ─► details section (S16)

S05 search is also used when claims are checked.
S09 custom relationships and S26 learning from corrections shape S08.

Behind all of it
  S10 models · S11 prompts · S13 safety · S14 honesty · S19 storage
  S20 engine · S21 privacy · S22 testing · S23 running it
```

This picture is a first sketch. Whether maps and details share one base is still open *(Q-041)*.

---

## Start

### S00: Foundation
The base for everything else: the framework, the tools and the new repository. Details are in [its own file](sections/S00-foundation.md).

**To settle:**
- Whether the old framework is good enough *(Q-070, answered: no)*
- Which better methods exist, and which work for us *(Q-071, Q-074)*
- What we carry over from the old project *(Q-075)*
- Moving to a new repository *(Q-072, Q-077)*

**Connects to:** S05, S20, S22, S24

### S01: Product scope
What we build, for whom, and what we leave out.

**To settle:**
- What is in Version 1, Version 2 and later
- Who the first users are
- What "general, for any field" means in practice
- Project size limits
- How we know Version 1 is good enough

**Connects to:** all sections

---

## A. Getting the evidence

### S02: Paper sources and connections
Where papers come from, and how people connect their own accounts and files.

**To settle:**
- OpenAlex, DOAJ, uploaded PDFs and imported reference lists
- What works with no key, a free key and a paid key
- Spotting the same paper arriving from two sources
- Getting full papers legally, and publisher rules on AI use
- Withdrawn papers
- What happens when a source is down or its limit is reached

**Connects to:** S10, S21

### S03: Understanding the question and choosing papers
Turns a typed question into a clear scope and an approved list of papers.

**To settle:**
- Rewriting one question into several good searches
- The scope form (required) and the researcher's own keywords (optional) *(Q-001, Q-002)*
- Combining the query, scope and keywords in one search, and how much each counts *(Q-003 to Q-005)*
- Checking that scope, keywords and filters were followed *(Q-006)*
- Filters, such as year and journal ranking *(Q-007 to Q-009)*
- Approving the search before it is sent *(Q-010)*
- Ranking papers, with 4 to 5 lines and a link for each *(Q-016, Q-017)*
- The approval checklist, and adding or removing papers later *(Q-015)*
- Showing the keywords and pairs that were used *(Q-018)*
- How many papers per project
- How to avoid collecting papers from only one side

**Connects to:** S02, S10

### S04: Reading papers and splitting them up
Turns a PDF into clean text, then into small passages that can be searched.

**To settle:**
- Two-column pages, tables, scanned pages and broken files
- Finding the parts of a paper: introduction, methods, results
- Remembering the exact page and place of every passage, so quotes can open
- Passage size and splitting method (chunking)
- Badges that show how much was read: full text, abstract only, or certain parts such as results or figures *(Q-057)*
- Detecting hidden text inside a PDF

**Connects to:** S02, S13

### S05: Search and retrieval
Finds the right passages for a question or claim. **Main theme: retrieval quality.**

**To settle:**
- Turning text into numbers that capture meaning (embeddings), and which model to use
- Searching by exact words and by meaning, then merging the two
- A second, more careful ranking of the best results (reranking)
- Two separate searches: for a claim and against it
- Results count more than background remarks in a paper
- Using the graph and citations to find more
- Whether mind maps also use retrieval, and how *(Q-042)*
- The "How was this found?" and "What might be missing?" records
- Learning from "not relevant" and "you missed this"

**Connects to:** S04, S08, S22

---

## B. Making sense of the evidence

### S06: Finding the claims
Pulls out what the papers actually say, as short clear statements.

**To settle:**
- What counts as one claim
- Grouping similar passages first, to save AI calls
- Merging the same claim worded differently, without losing important differences
- Keeping conditions such as "only in small teams"
- Telling a paper's own finding apart from something it only quotes
- Linking every claim to its exact quotes

**Connects to:** S04, S10

### S07: Checking claims and giving labels
Tests whether quotes really back a claim, then labels how solid it is. **Main theme: alignment.**

**To settle:**
- The separate checker, and its known weak points
- Exact rules for the five labels: well supported, disputed, thin, contradicted, not enough evidence
- Counting papers, not repeated passages from one paper
- Real disagreement compared with studies of different situations
- When the checker is unsure
- Finding "shaky ground" claims

**Connects to:** S05, S06

### S25: Main themes
Finds the main themes across the approved papers and shows the evidence for each.

**To settle:**
- The framework and the exact protocol for finding themes *(Q-020, Q-021)*
- Whether a theme is a short name or a sentence *(Q-024)*
- What goes inside a theme, always with citations and evidence *(Q-025, Q-026)*
- What to do with papers or claims that fit no theme *(Q-030)*
- Small but important themes, and getting the same themes each time
- Whether the researcher approves the themes first

**Connects to:** S06, S07, S08, S15, S22

### S08: Knowledge graph
Stores claims, papers, quotes and the links between them. Every map is drawn from it.

**To settle:**
- What the points and links are, and what each one stores
- The ready-made relationship types and their exact meanings
- How links between themes are found and checked *(Q-029)*
- What happens when there is no link: themes stay separate *(Q-030, Q-031)*
- Keeping evidence, the researcher's thinking and the view separate
- Useful graph questions: what depends on this, where are the conflicts
- Neo4j or Postgres

**Connects to:** S06, S07, S19

### S09: Custom relationships
Lets researchers define their own links and makes sure the AI understood them.

**To settle:**
- The fixed form: label, definition, what it is, what it is not, examples, direction *(Q-044)*
- The AI repeats the meaning in its own words with an example, in a fixed format *(Q-045, Q-046)*
- Trying it on real samples before use, and how many
- Vague, overlapping or contradictory definitions
- Applying a new type to the project without huge cost
- Changing or deleting a type later
- Lines drawn by the app, by the person, or backed by both

**Connects to:** S08, S11

---

## C. How the AI behaves

### S10: AI models and keys
Chooses which AI model does which job, and works within limits.

**To settle:**
- Which AI companies to support, and one common way to talk to them
- Small and large models for different jobs
- The shared free allowance, and people's own keys
- Showing the expected use before a big job
- Limits, failures and switching model
- Models that behave differently: a minimum quality test

**Connects to:** S21

### S11: Prompts and custom instructions
The fixed built-in prompt, plus the researcher's own instructions on top.

**To settle:**
- A written protocol for every AI task, with rules, do's, don'ts and example scenarios *(Q-040, Q-048)*
- Adding the researcher's saved feedback to the prompts *(Q-055)*
- The layers and which one wins: built-in, project, map, question
- Which jobs custom instructions reach, and which they never reach, such as checking
- Detecting a conflict and explaining it openly
- Saved and reusable instructions
- Keeping versions of prompts, so old answers can be explained
- Testing prompts when they change

**Connects to:** S10, S13, S14

### S12: Asking, checking claims and checking drafts
The three ways to get an answer: chat, check a claim, check my draft.

**To settle:**
- Working out what kind of request it is
- Building an answer where each sentence has a source
- Showing both sides fairly
- Follow-up questions and chat memory
- Splitting a draft into sentences that can be checked
- "I don't know", and offering to look for more papers
- Saving an answer to the map

**Connects to:** S05, S07, S11

### S13: AI safety
Stops the app from causing harm or being tricked. **Main theme: safety.**

**To settle:**
- Listing what could go wrong, and who might cause it
- Hidden orders inside papers, uploads and imported lists
- Limits on what the AI can do without approval
- Health and other sensitive topics
- Misuse and overuse of the shared allowance
- What the researcher sees when something is blocked

**Connects to:** All of groups A to C

### S14: AI alignment and honesty
Keeps the app truthful even when that is unwelcome. **Main theme: alignment.**

**To settle:**
- The rule: you control the view, not the evidence
- Not flattering, and noticing loaded questions
- Keeping the writer and the checker separate
- Making sure likes never change evidence labels
- Never filling a gap just because it was asked to *(Q-031)*
- Disagreeing politely, while the researcher decides *(Q-035)*
- Showing how sure it is, without fake precision
- The "hidden papers" note

**Connects to:** S07, S11, S15, S17

### S26: Learning from the researcher's corrections
Turns a correction into a behaviour the app follows from then on, but only after the researcher approves it.

**To settle:**
- The box that asks what was wrong and what was expected *(Q-036)*
- How the AI shows what it understood, with an example *(Q-037)*
- What is saved, where, and how far it reaches *(Q-038)*
- A required reason for approving or disapproving *(Q-049)*
- Repeating the understanding step until it is final, then logging it *(Q-050 to Q-052)*
- How saved feedback changes later maps and answers *(Q-053)*
- The side panel that shows the feedback log *(Q-054)*
- Testing that a corrected mistake really stays corrected
- Rules that clash, and undoing or deleting a saved behaviour
- Making sure corrections never change what the papers say

**Connects to:** S09, S11, S14, S17

---

## D. What the researcher sees and uses

### S15: Mind maps
Overview, section, question and blank maps, and everything people can change on them.

**To settle:**
- How a map gets built, step by step *(Q-019)*
- How it is shown, and what opens on click or zoom *(Q-027, Q-028)*
- Forking a map, editing links and removing themes *(Q-033, Q-034)*
- What belongs to one map and what is shared by all
- Splitting a project into sections, by hand or by suggestion
- Shapes, order, groups, colours, sizes and saved styles
- Keeping maps readable and fast with many points
- Keeping the person's layout when new evidence arrives
- Undo and earlier versions

**Connects to:** S08, S14

### S16: Screens and user journey
Every screen from first visit to daily use.

**To settle:**
- The example map, starting a project, approving papers, waiting, exploring
- The main screen: list, map, details, question box
- One tab or several, also for *Check a claim* and *Check my draft* *(Q-059, Q-064)*
- What to borrow from Notion *(Q-063)*
- The details section: claim, disputes, findings, citations, evidence *(Q-043)*
- The live activity view, updated in place, with estimated time *(Q-011 to Q-013)*
- The settings page for keys and instructions
- Empty, loading and error screens
- Phones, keyboard use, and colours that colour-blind people can tell apart

**Connects to:** S12, S15

### S17: Notes, pins, history and feedback
Everything that helps people come back and continue.

**To settle:**
- Pins, notes, comments, marks and saved chats: how each one looks and works on screen *(Q-058)*
- Notes inside the item, or in their own section *(Q-062)*
- A symbol on liked items *(Q-061)*
- How likes, notes and changes are logged *(Q-060)*
- Likes and dislikes with reasons, and exactly what they change
- Suggest a fix, with before, after and undo
- Pick up where you left off
- Search across chats, notes, papers and maps
- How everything links together

**Connects to:** S14, S19

### S18: Taking work out
Exports that stay honest outside the app.

**To settle:**
- Map alone, as PDF or PNG *(Q-065, Q-066)*
- The layout and order of the full project export *(Q-067)*
- Its contents: map, details, notes, citations, findings and logged changes *(Q-068)*
- AI model and settings at the start of each export *(Q-069)*
- Whether to drop the reference file for citation tools for now *(ASK-42)*
- Keeping sources, labels and the "hidden papers" note in exports
- A full copy of one's own project
- Read-only sharing, later

**Connects to:** S14, S15

---

## E. Holding it all together

### S19: Data storage and versions
Where everything is kept, and how it changes safely over time.

**To settle:**
- The list of things we store and how they connect
- One paper used by several projects without mixing them up
- Main database, search index, graph and files: how many separate systems we really need
- What must be redone when a paper, model or prompt changes
- History, deletion and backups

**Connects to:** S08, S21

### S20: App engine and background work
The server, the order of steps, and long jobs.

**To settle:**
- The overall picture: how all the parts talk to each other
- One shared base with two arms, or separate lanes for maps and details *(Q-041)*
- Pydantic AI, LangGraph or something simpler, and whether we need "agents" at all *(Q-047)*
- Map building as a background job, with live progress
- Pausing for approval, and resuming after a crash
- Adding papers without rebuilding everything
- Remembering past results to save time

**Connects to:** S10, S19, S23

### S21: Accounts, privacy and keys
Who can see what, and how private things stay private.

**To settle:**
- Sign-in or single user
- Storing and deleting people's keys safely
- Keeping projects apart
- Which text is sent to which AI company, shown clearly
- Unpublished drafts and copyrighted PDFs
- Deleting everything on request

**Connects to:** S10, S19

---

## F. Proving it and shipping it

### S22: Testing and the public trust page
Proves the themes with real numbers.

**To settle:**
- Test sets: public ones, such as SciFact (claims matched with evidence), and our own
- Measuring search, claims, labels, answers and "I don't know"
- Our own experiments on themes: are they right, and is anything missed? *(Q-022, Q-023)*
- Testing that unrelated themes stay separate *(Q-032)*
- Attack tests: hidden orders, and instructions that try to hide evidence
- Switching one part off at a time to see what truly helps (ablation)
- Comparing with simple alternatives
- Showing failures as well as scores

**Connects to:** S05, S07, S13, S14

### S23: Putting it online and running it
Deployment, speed, cost and watching for problems.

**To settle:**
- Running it from GitHub on a personal laptop
- Render, memory limits and slow first starts
- Making AI helper models small enough for a normal processor
- Automatic tests on each change
- Logs and telemetry that help us but never contain keys or private text *(Q-014)*
- Cost limits

**Connects to:** S20, S21

### S24: Reusing or dropping old code, and build order
What we carry over, and in which order we build.

**To settle:**
- Keep or drop: a first list is in Part A of [UNDERSTANDING.md](../UNDERSTANDING.md) *(Q-075)*. No old code moves over (DEC-027).
- Folder structure of the new project
- Build order, with something usable at each stage
- The README and how the project is presented on GitHub

**Connects to:** All

---

## Does this cover the whole spec?

| Spec part | Sections |
|---|---|
| 1. The idea | S01 |
| 2. The one rule | S08, S14 |
| 3. First visit | S03, S16, S20 |
| 4. Asking a question | S05, S07, S12 |
| 5. Mind maps | S14, S15, S25 |
| 6. Own relationships | S08, S09, S26 |
| 7. Own instructions | S11 |
| 8. Own accounts | S02, S10, S21 |
| 9. Coming back | S17, S19, S26 |
| 10. Extra features | S02, S03, S05, S07, S12, S18 |
| 11. Main themes and trust page | S05, S13, S14, S22 |
| 12. Build order | S01, S24 |
| 13. Any field | S01, S22 |
| 14. Limits | S04, S07, S09, S10 |

For the extra features: *Read these first* belongs to S03, *Shaky ground* to S07, *Gaps* to S05, and *What changed?* to S02 and S20.

## Suggested order of work

1. **S00** foundation: move to the new repository. The carry-over list and the research plan are approved.
2. **S01** scope, and the sign-in question from **S21**
3. **Research R1 to R5** from S00: build the test set, then compare methods for finding evidence
4. **S20 and S19**, first pass only: the overall picture and what we store. Includes R8, the test of Pydantic AI and LangGraph.
5. **S02 to S05**: getting and finding evidence, using the research results
6. **S06, S07, S25, S08**: claims, labels, themes and graph. Includes R6 and R7.
7. **S10, S11, S12**: how the AI works and answers
8. **S13 and S14**: a full review. Each earlier section also has its own safety and honesty check.
9. **S09, S26, S15 to S18**: customising, learning from corrections and daily use
10. **S19 to S21**, second pass: final details
11. **S22 to S24**: testing, running and build order

Testing is designed along the way: no section is settled until we know how to test it.
