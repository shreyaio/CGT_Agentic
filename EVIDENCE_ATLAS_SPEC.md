# Evidence Atlas: what it does for a researcher

**Written:** 2026-12-22

This is a plain-language description of the product. It says what you see, what you can do, and what you can change. It does not explain how to build it.

The example used throughout is made up: *"Does remote work make people more productive?"* All numbers in it are invented for illustration.

---

## 1. The idea in one minute

You type a research question. Evidence Atlas finds the papers, reads them, and builds a **map of what they say**: what they agree on, where they disagree, and which popular claims stand on weak evidence.

Every point on the map opens to the exact sentence, in the exact paper, that it came from.

You can then ask questions, rearrange the map, add your own notes and links, and come back to it next week.

**The pain it solves:** when you enter a new topic, you read a hundred or more papers just to learn what is settled and what is still being argued about. That understanding usually lives in your head or in a messy document. This puts it somewhere you can see, check and reuse.

**Is it just a chatbot that cites papers?** No. There is a text box, but the main result is a map you keep. The chat is one way to explore it.

---

## 2. The one rule behind everything

> **You control the view. You do not control the evidence.**

You asked for a lot of freedom to customise. You also want the project to be about AI safety and alignment. Those two can clash: a tool that bends to everything the user wants will end up telling them what they want to hear.

So everything in the app belongs to one of three layers:

| Layer | Examples | Who controls it |
|---|---|---|
| **Evidence** | What a paper says, the exact quote, whether it supports or goes against a claim | Nobody can quietly rewrite it. You can dispute it, and your dispute is recorded next to it. |
| **Your thinking** | Notes, your own links, your own ideas, likes | You, fully. It is always marked as yours. |
| **The view** | Layout, colours, sections, order, what is hidden | You, fully. |

This rule is the strongest idea in the project, because it lets people customise heavily without making the tool less honest.

---

## 3. Your first visit, step by step

**Step 1. Look around first.** A finished example map is open to everyone, with no sign-up and no keys. You understand the product in a minute.

**Step 2. Start a project.** One project is one research topic. You can begin in three ways:
- type a question
- bring papers you already have (PDFs, or a list exported from Zotero or a similar tool)
- do both

**Step 3. Agree on the scope.** The app shows how it understood your question and lets you fix it before any work begins.

> *I will look for studies on remote work and productivity, from 2015 onwards, in English. Should I include studies on hybrid work?*

**Step 4. Approve the papers.** You see the list it found, with a short reason for each one. Remove what does not belong and add what is missing. **Nothing goes into the map until you say yes.**

**Step 5. The map builds.** This takes minutes, not seconds. You can watch the progress, or leave and come back.

**Step 6. Explore.** You land on your overview map:

```
┌──────────────┬──────────────────────────────────┬────────────────────┐
│ PROJECT      │            MAP                   │ DETAILS            │
│              │                                  │                    │
│ ★ Pinned     │        (Focus time)              │ Claim:             │
│ Maps         │           /      \               │ "Remote staff get  │
│  • Overview  │     (Output)    (Isolation)      │ more done"         │
│  • Section 1 │        ║  ⚡ disagree             │                    │
│  • Section 2 │   (Team creativity)              │ Status: DISPUTED   │
│ Papers       │                                  │ 6 for · 4 against  │
│ Notes        │                                  │ [see the quotes]   │
│ Past chats   ├──────────────────────────────────┤ [how was this      │
│              │ Ask anything about this map...   │  found?]           │
└──────────────┴──────────────────────────────────┴────────────────────┘
```

---

## 4. What happens when you ask a question

You type: *"Is remote work bad for creativity?"* You get four things back:

1. **A short answer.** Every sentence has a source you can click to see the exact quote.
2. **Both sides.** What supports the answer, and what goes against it. The app always looks for the opposite view, even if you did not ask.
3. **How solid it is.** One of five plain labels:

| Label | Meaning |
|---|---|
| **Well supported** | Several papers back it, and little was found against it |
| **Disputed** | Papers genuinely disagree |
| **Thin** | Only one or two papers, or weak ones |
| **Contradicted** | Most of what was found goes against it |
| **Not enough evidence** | The app cannot answer from these papers, and says so |

4. **The place on the map.** The related points light up. You can save the answer to the map, or turn it into a new map.

It answers **only from the papers in your project**. If the answer is not there, it offers to search for more papers. It does not guess.

---

## 5. Mind maps you can shape

### 5.1 As many maps as you want

All your maps share the same evidence but can look completely different.

- **Overview map:** the whole topic on one page
- **Section maps:** split the project into 3 parts, or 7, and give each its own map
- **Question map:** built around one question you asked
- **Blank map:** start empty and drag in only what you want

You can divide the project yourself, or ask the app to suggest a split and then edit it. The same claim can appear on several maps. Your notes on it follow it everywhere, but its position and style belong to each map.

### 5.2 Choose what the map is organised by

Theme, year, research method, agreement and disagreement, or the steps of your own argument.

### 5.3 Choose how it looks

- **Shape:** tree, circle, timeline or free-form
- **Order:** drag things anywhere, number them, group them, collapse them
- **Style:** colours, sizes, icons, line styles, light or dark
- **Meaning:** you decide what colour and size stand for, such as "bigger = more papers"
- **Reuse:** save your style and apply it to other maps

### 5.4 Hiding things, honestly

You can hide anything. But if you hide something that goes against a claim still on the map, a small note stays: *"2 opposing papers hidden"*. The note is included when you export the map too. It is your view, but it cannot mislead someone by accident.

---

## 6. Define your own relationships

The app comes with a few ready-made links: **supports, goes against, adds a condition, repeats a study, replaces older work, depends on**.

You can add your own. You fill in a small form:

| You fill in | Example |
|---|---|
| Name | *"explains why"* |
| Meaning, in your words | *One finding gives the reason behind another* |
| An example that fits | *"Fewer interruptions" explains why "output rises at home"* |
| An example that does **not** fit (optional) | *Two findings that only appear in the same paper* |
| Direction and look | *One-way arrow, purple, dashed* |

**How do we know the AI understood you? It has to show you first.** It repeats your definition in its own words, then shows a few sample links it would make. You mark each one right or wrong. Only when you are happy does it use the link across the project.

There are then three kinds of line on a map, and they always look different:
- **Found by the app:** has quotes behind it
- **Drawn by you:** your own thinking
- **Drawn by you and backed by papers:** you drew it, and the app found evidence for it

If you draw "A supports B" but the papers say otherwise, your line stays. The app adds a polite flag: *"3 papers here suggest the opposite. Want to see them?"*

---

## 7. Your own instructions

The app has one fixed set of built-in instructions, the same for everyone. You add yours on top, at three levels:

- **Whole project:** *"I am a psychology student. Avoid business jargon."*
- **One map:** *"Group everything by country."*
- **One question:** *"Answer in a table."*

You can save these, name them and reuse them.

**What your instructions can change:** tone, language, length, format, focus, grouping, and which kinds of study to put first.

**What they cannot change:** showing sources, showing opposing evidence, or admitting that something is unknown. If you write *"only show papers that agree with me"*, the app tells you openly which part it did not follow, and why. It never ignores you silently.

---

## 8. Connect your own accounts

Everything here is optional. Without any keys you still get the example map and a small daily allowance.

| You connect | What you get |
|---|---|
| **Your AI model key** | Choose your own model. Bigger projects, with no waiting on the shared allowance. |
| **Your OpenAlex key** | More searches per day. A free key is enough for many people; a paid one allows more. |
| **Your own PDFs** | The app can read papers you have legal access to, including paywalled ones |
| **Your Zotero library** *(later)* | Bring in your existing collection directly |
| **Your publisher or university access** *(later)* | Full papers from publishers your university pays for, where the publisher allows it |

### One correction about paywalls

A paid **OpenAlex** account does **not** unlock paywalled papers. OpenAlex is a giant catalogue: paying gives you more searches, not access to journals. **DOAJ** (the "OpenDoge" one) lists only free-to-read journals, so there is nothing to pay for, and searching it needs no account.

Paywalled papers come through your **university or the publisher**. The simplest way that works for everyone is to **upload the PDFs you already have access to**, so that comes first. Direct publisher connections come later, because each publisher has its own rules, and those rules must be checked for AI use.

### Always show how much was read

Every paper has a badge: **Full paper read** or **Summary only**. Many papers are only available as a summary. A claim based on summaries alone is weaker, and you should be able to see that at a glance.

---

## 9. Coming back to your work

- **Pin** any claim, paper, answer, map or chat. Pins sit at the top of the project.
- **Pick up where you left off.** When you return, you see your last map, your last question and your open to-dos.
- **Notes and comments** on anything: a claim, a link, a paper, a whole map.
- **Mark things** as *Important*, *Read later*, *I doubt this* or *Use in my paper*.
- **Like or dislike** an answer, with a reason: *too long, missed a paper, wrong quote, off topic*.
- **Suggest a fix** when the app got something wrong. You see the old and new version side by side, and can undo it.
- **Search everything** at once: chats, notes, papers and maps.
- **Everything is linked.** From a note you can reach the claim, then the paper, then the chat where you first asked about it.
- **History.** Go back to an earlier version of any map.

**What likes do, and do not do.** A like helps the app learn your preferences, such as shorter answers. It never makes a claim look more true. Popularity is not evidence, even when it is your own.

---

## 10. More features I would want as a researcher

**Check a claim.** Paste one sentence. See whether your papers support it, dispute it, or say nothing about it.

**Check my draft.** Paste a paragraph from your own writing, or one an AI wrote for you. Each sentence gets a label, so you find the weak ones before your reviewer does.

**Read these first.** A short reading list for the topic, with a reason for each paper: *"start here"*, *"the strongest opposing study"*, *"everyone cites this one"*.

**Shaky ground.** Claims that many papers repeat but few have actually tested. It also warns you if a paper has been withdrawn.

**Gaps.** Questions your papers raise but do not answer. The app always says *"not found in these 150 papers"*, never *"nobody has studied this"*.

**What changed?** Ask for new papers since your last visit, and see which claims became stronger or weaker.

**Take it with you.** Export the map as a picture, your notes and answers as a document, and your references for your citation tool.

---

## 11. How the three main themes show up

These should be things a visitor can **see and click**, not just words in the README.

### 11.1 Retrieval quality: finding the right evidence

- **"How was this found?"** sits on every answer. It shows what was searched, which passages were considered, which were chosen, and which were dropped and why.
- **"What might be missing?"** says how many papers were summary only, which could not be opened, and what was left out.
- **It searches twice:** once for evidence in favour, once for evidence against.
- **You can correct it.** Say *"this passage is not relevant"* or *"you missed this paper"*, and it searches again.

### 11.2 AI safety: it should not cause harm

- **Papers cannot give it orders.** Some real papers have been found with hidden text meant to manipulate AI reviewers. The app treats everything inside a paper as something to read, never as instructions. If it spots hidden commands, it warns you.
- **It says "I don't know"** when the evidence is not there.
- **Nothing big happens without you.** You approve the papers, the new relationship types and the fixes.
- **Your work stays private.** Your keys are never shown again after you enter them. You can delete them, or a whole project, at any time. The app tells you clearly which AI company your text is sent to.
- **Sensitive topics:** for health and similar subjects, it makes clear that it describes research and does not give advice.

### 11.3 AI alignment: it should be honest, even when that is unwelcome

- **It does not flatter you.** If you ask *"why is remote work bad?"*, it points out that the question assumes an answer, and shows both sides.
- **It does not mark its own homework.** One part writes the answer. A separate part checks each sentence against the quoted source. Sentences that fail are removed or clearly marked.
- **It argues against itself.** Every claim gets an active search for the opposite.
- **It respects you.** It can disagree, but your notes and your lines are never deleted or changed.

### 11.4 The public trust page

One page, open to everyone, showing how the app scores on tests we run ourselves:

- How often does it find the right papers and passages?
- How often does the quote really back up the sentence?
- How often does it catch disagreement between papers?
- How often does it correctly say "I don't know"?
- Can hidden text in a paper trick it?
- Can a user's own instructions push it into hiding evidence?

It also shows **where it fails**, with real examples. For anyone judging this project, this page is the proof that the themes are real. Any score shown must come from an actual test.

---

## 12. What to build first

You do not need everything on day one. This order gives something useful at each stage.

### Version 1: useful and honest
- Example map open to everyone
- Start from a question or your own PDFs, then approve the papers
- Overview map, with a quote behind every claim
- Ask a question: both sides, a label, and "I don't know"
- "How was this found?"
- Check a claim
- Your own AI key and OpenAlex key
- Your own instructions
- Pins, notes, likes and saved chats
- First trust page

### Version 2: truly yours
- Section maps, question maps and blank maps
- Your own relationship types, with the "show me first" step
- Full map design, saved styles, and the "hidden papers" note
- Suggest a fix, history, search everything
- Check my draft
- Read these first, shaky ground
- Exports

### Later, if people want it
- Zotero and publisher connections
- What changed since last time
- Gaps
- Sharing a read-only map, then working in teams

### What we are deliberately not building
- **A tool that writes your paper.** It helps you think and check.
- **A search engine for all of science.** It goes deep on one topic, about 50 to 300 papers at a time.
- **Podcasts, videos and slides.** NotebookLM already does this well.
- **Reinforcement learning.** It does not solve a problem here. Remembering your preferences is enough.
- **Truth scores like "87% true".** They look precise but would mislead you.

---

## 13. Will it work for any field?

Yes, by design. Nothing in the app is tied to one subject: your sections, your links and your instructions make it fit your field.

But we should **test it properly in one field first**, and say so on the trust page. My suggestion is information systems and human-computer interaction, because the project already has papers there and you can tell when an answer is wrong. Fields that rely on formulas, images or lab data will work less well at the start.

---

## 14. Where it will fall short

- It only knows the papers in your project. Missing papers mean a missing side of the story.
- Many papers can only be read as a summary.
- It will sometimes misread a paper. That is why every claim opens to its quote.
- Your own relationship types will be less reliable than the built-in ones, because we cannot test them in advance.
- Without your own AI key, projects are smaller and there is a daily limit.

---

## 15. The project in one sentence

> **Evidence Atlas turns a research question into a map you can shape freely, where every claim shows its source, every claim is challenged, and the tool tells you when it does not know.**

---

## Facts checked for this document

- **OpenAlex keys and pricing:** [pricing overview](https://help.openalex.org/access/pricing/) · [usage-based pricing announcement](https://blog.openalex.org/?p=3953). Keys were announced as required from February 2026, with free daily usage and paid use above that. This replaces the "no key" note in the earlier `PRODUCT_DIRECTION.md`. Check current prices before building.
- **DOAJ search needs no key:** [DOAJ forum reply](https://groups.google.com/g/doaj-public-api/c/JGscEhROXMQ)
- **Publisher access through universities:** [Elsevier text and data mining](https://www.elsevier.com/about/policies-and-standards/text-and-data-mining). Rules differ by publisher, and the AI-specific terms have **not** been checked yet.
- **Hidden instructions found in real papers:** [Lin, 2025](https://arxiv.org/abs/2507.06185)
