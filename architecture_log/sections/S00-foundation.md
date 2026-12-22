# S00: Foundation

**Status:** In discussion · **Last updated:** 2026-12-22

This section comes before all others. It answers three things: is the old framework good enough, where do we build, and what must we research before choosing our tools?

**Questions:** Q-070 to Q-077 · **Decisions:** DEC-027 to DEC-030

---

## 1. Is the old framework good enough for retrieval?

**No. Its ideas are good, but its retrieval is not enough for Evidence Atlas.**

The main reason is that it was built for a different job. The old project **grouped** passages into themes. It never had to find the best passages for a question somebody typed. That is the heart of Evidence Atlas, and it does not exist there.

The four biggest gaps:

1. **No real question search.** It has no word search inside papers and no careful second ranking. The file meant for this (`retrieval/rag.py`) is empty.
2. **It throws text away before searching.** It keeps at most 15 passages from a full paper, then drops every passage that scores below a cut-off. Evidence that was dropped can never be found.
3. **Its search for opposing evidence looks in the wrong place.** It looks for passages that are only slightly similar to a claim. But a paper that disagrees usually talks about the same thing in the same words, so it is very similar. The old plan admits this weakness.
4. **Its checking step reads the wrong score.** See defect B-44 in [UNDERSTANDING.md](../../UNDERSTANDING.md).

**The later proposal in [PRODUCT_DIRECTION_V2.md](../../PRODUCT_DIRECTION_V2.md) is much better.** It adds word search, a second ranking and a separate search for opposing evidence. But its tools were picked by reasoning, and nothing was tested on our kind of papers. So we treat it as a list of candidates, not as the answer.

---

## 2. How the options compare

| Step | Old project | Later proposal (V2) | What a first look at current evidence says |
|---|---|---|---|
| **Find papers** | One word search per topic, first 50 results | OpenAlex and DOAJ, then a relevance filter | OpenAlex now also offers search by meaning. It is still in beta, with at most 50 results per search [1]. On a test with AI papers, the best meaning-based search found far more of the right papers than word search did [2]. |
| **Read papers** | Plain text only, no sections | Find sections such as Methods and Results | In a 2023 test of tools, only GROBID did well at finding sections (score 0.74 of 1). The old tool, PyMuPDF, could not find them at all [3]. OpenAlex says it offers ready-parsed text for many open papers [1], which could save us this work. |
| **Split into passages** | Fixed size, may cut mid-sentence | Compare five methods | A large 2026 test found that simple fixed-size cutting did poorly, and grouping whole paragraphs did best [4]. Another found that the best method depends on the task [5]. |
| **Search by meaning** | SPECTER2 on passages | bge-small, with SPECTER2 as a comparison | SPECTER2 was made for whole papers (title and summary), not for passages. For short questions it needs a special add-on [6], which the old project did not use. Newer small models exist and should be tested. |
| **Search by words** | None inside papers | Yes, merged with search by meaning | Worth keeping as a partner, since it catches exact terms and names. To be tested on our papers. |
| **Second ranking** | None | Small ranking model | Ai2 ScholarQA and OpenScholar, two leading research assistants, both use one [7][8]. |
| **Follow citations** | None | Yes, through OpenAlex | PaperQA2, another strong system, uses citations to find extra papers [9]. |
| **Find opposing evidence** | Slightly similar passages | Search for the opposite of the claim | Still hard for everyone. Systems that did well on a small test lost at least 15 points on a larger, more realistic one [10]. We must measure this honestly. |
| **Use the graph in search** | No, the graph is only an output | Partly | Studies find that graph search and normal search are good at **different** things: graphs for broad questions, normal search for exact facts [11]. This matters for Q-041 and Q-042. |
| **Measure quality** | Grouping quality only | Test each step on and off | Nothing measured whether the right evidence was found. This comes first in the new project. |

This was a **first look, not full research**. Most points come from summaries of the sources, and none has been tested by us.

---

## 3. What we need to research

*Plan approved on 2026-12-22 (DEC-030). Not started yet.*

**The most important rule: build the test before choosing the tools.** Otherwise we are only guessing.

| Step | What we find out | How |
|---|---|---|
| **R1. Build the test set** | What "good retrieval" means for us | Our own questions, with the right papers and passages marked by a person. Public tests too: LitSearch for finding papers, SciFact for checking claims. |
| **R2. Finding papers** | Word search, meaning search, or both? | Count how many of the right papers each one finds |
| **R3. Reading and splitting** | Can we use OpenAlex's parsed text? Which splitting method? | Compare on the same papers |
| **R4. Search and second ranking** | Which small models work best without a GPU? | Test candidates on quality, speed and memory |
| **R5. Opposing evidence and checking** | Which method finds real disagreement, and which checker can we trust? | SciFact, plus our own marked examples |
| **R6. Finding themes** | Is the old grouping method (BERTopic) good, or is there a better one? | Compare with themes marked by people |
| **R7. Using the graph** | Does it improve answers, and for which questions? | Same questions, with and without the graph |
| **R8. App framework** | Pydantic AI, LangGraph, both or neither? | Build one small task that pauses for approval and survives a restart |

**How we choose:**
- Change one thing at a time.
- It must run on a normal laptop without a GPU.
- If two options are nearly equal, take the simpler one.
- Write down what failed, not only what won. This becomes part of the public trust page.

**On Pydantic AI and LangGraph (Q-047):** they overlap less than it seems. Pydantic AI is strongest at making sure answers fit a fixed form. LangGraph is strongest at running long steps that pause and continue. According to several comparisons, both now support pausing for approval and surviving a restart [12]. So Pydantic AI looks possible as the only one, but R8 should prove it.

---

## 4. Same repository or a new one?

**A new one (DEC-027).**

- The product is different: a tool for researchers, not a pipeline for one study.
- The core has to be rebuilt anyway.
- All three AI models set in the old code have been shut down by Groq [13], at least for free accounts, so it cannot run as it is.
- The old README describes a different project and would confuse visitors.
- A clean start lets every decision in this log lead to the code.

**Keep the old repository. Do not delete it.** Mark it as archived. The old plans now exist only in its history.

---

## 5. How to proceed

1. Create the new repository and copy the files listed in the [log README](../README.md#moving-to-the-new-repository).
2. Settle S01 (what is in Version 1). The carry-over list and the research plan are already approved (DEC-029, DEC-030).
3. Do R1, then R2 to R5. These decide the base.
4. Then design the other sections in the order given in [SECTIONS.md](../SECTIONS.md). R6 goes with S25, R7 with S08, and R8 with S20.

---

## Still open
- ASK-43 to ASK-46
- What score is good enough for each test?

## Sources
1. OpenAlex: [semantic search](https://developers.openalex.org/guides/semantic-search), [announcements](https://blog.openalex.org)
2. [LitSearch](https://arxiv.org/abs/2407.18940) (2024)
3. [Benchmark of PDF extraction tools for academic papers](https://arxiv.org/abs/2303.09957) (2023)
4. [Study of 36 splitting methods](https://arxiv.org/abs/2603.06976) (2026)
5. [Study on repeating chunking results](https://arxiv.org/abs/2602.16974) (2026)
6. [SPECTER2](https://github.com/allenai/SPECTER2)
7. [Ai2 ScholarQA](https://arxiv.org/abs/2504.10861) (2025)
8. [OpenScholar](https://arxiv.org/abs/2411.14199) (2024)
9. [PaperQA2](https://arxiv.org/abs/2409.13740) (2024)
10. [SciFact-Open](https://arxiv.org/abs/2210.13777) (2022)
11. [RAG vs. GraphRAG](https://arxiv.org/abs/2502.11371) and [When to use Graphs in RAG](https://arxiv.org/abs/2506.05690) (2025)
12. [Pydantic's own comparison](https://pydantic.dev/docs/ai/comparisons/vs-langchain-langgraph/) and [ZenML's](https://www.zenml.io/blog/pydantic-ai-vs-langgraph). The first is written by the makers of Pydantic AI.
13. [Groq's list of retired models](https://console.groq.com/docs/deprecations)

## Change history
| Date | Change |
|---|---|
| 2026-12-22 | Created: first answer on the old framework, first look at the evidence, research plan |
| 2026-12-22 | Carry-over list and research plan approved |
