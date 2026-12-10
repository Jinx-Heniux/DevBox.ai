# Prompt Log

A chronological record of every prompt given to an AI coding agent on this project.

Part of the AI-native SDLC practice described in [`INTENT.md`](./INTENT.md): the prompts *are* the source material of this codebase, so they are version-controlled alongside it. Over time this log doubles as a dataset for a question worth answering — which prompts produced good work, and why.

## Conventions

**One entry = one goal.** The log is organised by task, not by message. A task that took a request, a round of feedback, and an approval is *one* entry with three turns — not three entries. The unit of history should match the unit of work, so that a single entry can be cited from a commit and actually explain it.

- **A prompt continues the open entry** when it only makes sense as a follow-up: an approval, a rejection, a refinement, a correction, or an answer to a question the agent asked. **It starts a new entry** when it sets a new objective. If unsure: would a reader who skipped the previous entry understand it? Yes → new entry.
- **Only the bottom entry is open.** Everything above it is closed and never altered.
- **Prompts are recorded verbatim** — typos, rough edges, and all. A cleaned-up prompt teaches nothing about what actually worked.
- **Bare approvals** ("yes", "ok", "go ahead") are recorded as a one-line turn, without a code block. They carry no information worth quoting.
- **Single-turn entries skip the turn headings** — most entries are one prompt and should stay visually light.
- **IDs are sequential** (`#001`, `#002`, …) and never reused, so entries can be cited from commits, issues, or docs.
- **Fence prompts with four backticks** (` ````text `) so a prompt containing its own triple-backtick code block still renders correctly.
- **`Artifacts`** lists what the task actually changed, which is what turns this from a prompt dump into a traceable history. Use `—` when nothing changed. Don't list `PROMPT_LOG.md` itself — every entry touches it.
- **`Notes`** is optional: a one-line retrospective. Worth filling in when a task went notably well or badly.
- **Old file names stay old.** When a file is renamed, earlier entries keep the name it had at the time — in their prompts, titles and `Artifacts` alike. `docs/intent.md` became `docs/INTENT.md` in `#006`, so entries before it correctly still say `intent.md`. This looks like an inconsistency and is not one: the log records what happened, not what the repo looks like now.

### Entry template — single turn

`````markdown
## #NNN — Short descriptive title

- **When:** YYYY-MM-DD HH:MM TZ
- **Agent:** Claude Code (model)
- **Artifacts:** `path/one`, `path/two`
- **Notes:** _optional — what worked, what to do differently_

````text
<the prompt, verbatim>
````
`````

### Entry template — multiple turns

`````markdown
## #NNN — Short descriptive title

- **Started:** YYYY-MM-DD HH:MM TZ
- **Completed:** YYYY-MM-DD HH:MM TZ
- **Agent:** Claude Code (model)
- **Artifacts:** `path/one`, `path/two`
- **Notes:** _optional — what worked, what to do differently_

### Turn 1 — HH:MM TZ — request

````text
<the prompt, verbatim>
````

### Turn 2 — HH:MM TZ — approved ("yes")

### Turn 3 — HH:MM TZ — refinement

````text
<the prompt, verbatim>
````
`````

---

## #001 — Generate intent.md and TECH_STACK.md

- **When:** 2026-12-09 12:59 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/intent.md`, `docs/TECH_STACK.md`, `docs/STATUS.md`
- **Notes:** First prompt of the project. Supplying the background *and* naming the exact template sections up front meant no clarifying round trip was needed.

````text
I want to learn computer-related technologies, such as programming, including frontend and backend development, using different technology stacks, programming languages, frameworks, and so on. Therefore, I want to learn these technologies by building a learning project named DevBox.ai—specifically, by creating a website, such as a simple single-page application (SPA). However, to start with, I want to create a simple, small website, featuring a left sidebar to display different functions or subprojects, for example. I plan to use a simple technology stack: Vue for the frontend and FastAPI for the backend. Throughout the entire development process, I want to adopt an AI-native Software Development Life Cycle (AI-native SDLC) approach, utilizing AI Coding Agents, such as Claude Code, to complete the whole project.
Based on my background information above, please help me generate an intent.md for this DevBox.ai project, which can serve as the starting point for the development process. 
First, ensure the directory "./docs/" exists. If it does not exist, please create it first. Then, please save intent.md in the "./docs/" directory. If the intent.md file already exists, please update it.
Please use the intent.md template provided by Anthropic, which includes: Intent, Problem, Proposed outcome, Affected users and systems, Constraints, Open questions.
Additionally, please generate a TECH_STACK.md file to document information related to the technology stack, and save it in the ./docs/ directory. If the TECH_STACK.md file already exists, please update it.
Please proceed with creating/updating these files directly.
````

---

## #002 — Establish the prompt log

- **When:** 2026-12-09 14:03 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/PROMPT_LOG.md` (renamed from `docs/PromptLog.md`), `AGENTS.md`, `docs/STATUS.md`
- **Notes:** Renamed via `git mv` to preserve file history. Chose `PROMPT_LOG.md` over `PROMPTS.md` / `prompt_history.md` for consistency with the existing `TECH_STACK.md` and `STATUS.md`.

````text
I would like to create a Markdown file in my DevBox.ai repository to record all the questions and tasks I feed to Claude Code—essentially, a log of all my prompts. I have already created an initial document named `PromptLog.md` under the `./docs/` directory and recorded my first prompt in it.
Please help me with the following tasks in order:
1. **Optimize the Filename**: Brainstorm if there is a more professional or standard name than `PromptLog.md` (e.g., `PROMPTS.md` or `prompt_history.md`). If you think `PromptLog.md` is already optimal, we can keep it. Otherwise, please rename/create the file accordingly.
2. **Design the Log Structure**: Design a clean, readable Markdown structure/template for this log. It must at least include the Timestamp (date/time) and the Content (the actual prompts formatted in code blocks).
3. **Migrate and Record Prompts**: Format both my **first prompt** (currently in `PromptLog.md`) and **this current prompt** using your newly designed structure, and save them in the final log file.
4. **Update `AGENTS.md`**: Add a standing instruction to the `AGENTS.md` file, with the general meaning: "Every time you interact with the human by receiving a new prompt, question, or command, you must update the corresponding prompt log Markdown file to record the prompt."
````

---

## #003 — Revise the update rules in AGENTS.md

- **Started:** 2026-12-09 15:08 CET
- **Completed:** 2026-12-09 15:17 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `AGENTS.md`
- **Notes:** First review-then-approve cycle; the instruction to withhold edits until approval was unambiguous and worked well. Outcome: added the `PROMPT_LOG.md` cross-reference bullet and the missing `intent.md` update trigger to the "When to update" section.

### Turn 1 — 15:08 CET — request

````text
In the AGENTS.md file, I have manually modified and added the following section:
## When to update
- Update `docs/STATUS.md` when you finish a piece of work
- Update `docs/TECH_STACK.md` whenever a dependency, tool, or version decision enters or leaves the project

Please read my AGENTS.md file first to understand the full context, and then help me analyze whether this addition is reasonable. 
If it is reasonable, no changes are needed. If it is not, please provide your feedback and propose your suggested changes first. Do not modify the AGENTS.md file until I review and approve your suggestions.
````

### Turn 2 — 15:17 CET — approved ("yes")

---

## #004 — Reorganise the prompt log by task instead of by message

- **Started:** 2026-12-09 15:52 CET
- **Completed:** 2026-12-09 15:58 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/PROMPT_LOG.md`, `AGENTS.md`, `docs/STATUS.md`
- **Notes:** This entry is the new scheme applied to itself. `#003` and the old `#004` ("yes") were merged into a single two-turn entry, and the retired ID was reused rather than left as a gap — a one-time exception, taken while nothing cited it yet. Turn 1's timestamp is approximate: the prompt was deliberately not logged on arrival, because the instruction said to modify no files before approval.

### Turn 1 — ~15:52 CET — request

````text
I want to change the logic of recording our prompts in the Prompt Log. Currently, there is no need to record simple conversational prompts like "yes", "ok", or "please do it" as separate entries. For example, in our current log, entry #004 contains only the word "yes" and should logically be merged into entry #003, as they belong to the same goal and logical task.

Please read both "./docs/PROMPT_LOG.md" and "./AGENTS.md" first to understand the context.

Then, please perform the following:
1. Analyze the relationship between #003 and #004, and propose a better, more meaningful grouping method for our Prompt Log (e.g., goal-based or task-based entry logging).
2. Propose a revised version of the "## Always: log the prompt" section in the "./AGENTS.md" file to reflect this new logical logging rule.

Please show me your analysis and the proposed text changes first. Do not modify any files until I review and approve your proposal.
````

### Turn 2 — 15:58 CET — approved ("Approved! Please do it!")

---

## #005 — Interview the human and fill the gaps in intent.md

- **Started:** 2026-12-10 10:39 CET
- **Completed:** 2026-12-10 10:57 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/intent.md`, `docs/TECH_STACK.md`, `docs/STATUS.md`
- **Notes:** Twelve questions asked across three rounds; two were skipped in round 1 and one of them (depth per box) was worth re-asking. Two answers reversed what `TECH_STACK.md` had been leaning toward — JavaScript over TypeScript, `uv` over `venv` + `pip` — which is the interview earning its keep: the leans were the agent's, the decisions are the author's. Open questions are now kept under **Resolved / Deliberately deferred / Still open** with stable numbering, so a resolved question keeps its reasoning visible instead of disappearing.

### Turn 1 — 10:39 CET — request

````text
Read docs/intent.md and interview me about anything unclear or missing: scope, users, constraints and what success looks like. Then update intent.md with my answers.
````

### Turn 2 — 10:43 CET — interview answers, round 1

Answered via multiple-choice prompts rather than free text, so recorded as selections:

- **Frontend language:** JavaScript
- **Python environment manager:** `uv`
- _Success criteria and depth-vs-breadth: skipped._

### Turn 3 — 10:50 CET — interview answers, round 2

- **Success criteria:** all four — boxes I can still explain · skill at directing an agent · it stays alive · something I'd show people
- **First real box:** decide later
- **Task size:** whatever fits one sitting
- **Review ritual:** leave it open for now

### Turn 4 — 10:55 CET — interview answers, round 3

- **Depth vs. breadth:** decide per box
- **Styling:** hand-written CSS
- **Testing:** from the first box with persistence
- **Hosting:** eventually, as its own box

---

## #006 — Rename intent.md to INTENT.md and reorder the success section

- **Started:** 2026-12-10 11:55 CET
- **Completed:** 2026-12-10 12:10 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/INTENT.md` (renamed from `docs/intent.md`), `AGENTS.md`, `docs/TECH_STACK.md`, `docs/STATUS.md`
- **Notes:** Second review-then-approve cycle, and it worked as well as `#003`. The prompt withheld edits to `intent.md` pending approval; this log entry was still written on arrival, since the standing rule in `AGENTS.md` covers `PROMPT_LOG.md` specifically and the restriction named `intent.md`. (Entry `#004` took the opposite reading and lost an accurate timestamp for it.) Renamed with `git mv`, so history follows the file. The notable decision was what *not* to change: every inbound reference in `AGENTS.md`, `TECH_STACK.md` and `STATUS.md` was updated, but every mention inside a closed log entry was left alone, which is now written up as a convention above.

### Turn 1 — 11:55 CET — request

````text
I have three ideas about our intent.md file located in the "./docs/" directory.

First, rename "intent.md" to "INTENT.md" to keep the naming style consistent.
Second, move the section "## What success looks like" so it sits between "## Constraints" and "## Questions and answers".
Third, change the heading "## What success looks like" to "## Success criteria".

Please read the current "./docs/intent.md" file first, and let me know your professional feedback. Do you think these ideas are good and reasonable?

If you agree with these ideas, please show me how the proposed layout changes will look first. Do not rename or modify the file until I review and approve your suggestions.
````

### Turn 2 — 12:05 CET — approved ("please proceed with all of it")

---

## #007 — Domain taxonomy for the boxes, and tool-agnostic terminology

- **Started:** 2026-12-10 14:11 CET
- **Completed:** 2026-12-10 15:08 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/INTENT.md`
- **Notes:** The biggest change to the project's scope so far: from "learn web development" to "learn computing", organised into six domains. A sixth domain, `craft`, was added to the human's five because the AI-native SDLC — success criterion 2 — had nowhere to live. The structural call was to put the hierarchy in the **data** (every box carries a domain from the first commit) but keep the **sidebar flat** until roughly eight boxes exist, so the taxonomy costs nothing until it pays. Folders deliberately do not mirror the domains, which keeps reclassification a one-field edit. The human declined the three follow-on edits to `TECH_STACK.md`, `STATUS.md` and `AGENTS.md`, leaving a known gap: the Phase 0 API contract in `TECH_STACK.md` does not yet list `GET /api/domains`. Turns 3–4 then caught a real flaw in turn 2's own output: the opening sentence still listed mostly web-development examples and was contradicted two lines later by "the subject is computing as a whole". Rewriting it to define the box↔domain relationship — rather than to enumerate the territory a second time — removed the contradiction and left one list to maintain instead of two. Worth remembering: the sentence that needed fixing had been approved only twenty minutes earlier.

### Turn 1 — 14:11 CET — request

````text
I would like to further refine the project intent saved in the docs/INTENT.md file. 

First, please read the docs/INTENT.md file to understand the current layout and terminology.

DevBox.ai is a personal learning platform. The goal is to learn everything computer-related, covering the following five major domains:
- Computer Science: Theoretical Foundations, Systems & Hardware
- Software Engineering: Programming, Architecture & Design, Quality & Delivery
- AI & Data: Data Science, Artificial Intelligence (AI), Machine Learning (ML)
- Cloud: Cloud Computing, Cloud Native
- IT & Security: Information Technology (IT), Cybersecurity
These five major domains also contain many sub-domains.

Please assist me with the following tasks:
1. Analyze the five domains listed above: Assess whether this classification is comprehensive and if any key areas need to be added or supplemented.
2. Redesign the sidebar and its contents (Boxes) based on these domains: Determine whether we need nested Boxes or a tree-like hierarchy. Suggest a clean folder/sidebar structure.
3. Analyze and refine the term "AI coding agent" used in INTENT.md: Evaluate if it might be too restrictive and if "AI assistant" (or another term) is more appropriate, then suggest improvements.
4. Analyze and refine the specific tool name "Claude Code" used in INTENT.md: Evaluate if it is too narrow and if using a more general term would be better, then suggest improvements.

Output Requirements:
- Explain minimally: Be concise. Focus on structured lists, markdown tables, or code directory structures rather than long paragraphs.
- Provide a draft change/diff for docs/INTENT.md showing how these refinements should be written into the file.
````

### Turn 2 — 14:30 CET — approved, with the follow-on edits declined

````text
Please apply the diff without those three follow-on edits
````

### Turn 3 — 14:58 CET — refinement: the opening sentence

````text
Please read the docs/INTENT.md file to understand the content.

Context: DevBox.ai is a personal learning platform. The goal is to learn everything computer-related, covering 5 major domains (Computer Science, Software Engineering, AI & Data, Cloud, IT & Security) and their sub-domains.

There is a sentence in INTENT.md:
"Each box is an excuse to learn one concrete piece of computing — a theoretical idea, a frontend pattern, a backend technique, a language, a protocol, a deployment model, a security practice."

Please analyze and evaluate this statement:
1. Alignment with Domains: Does this list (theoretical idea, frontend pattern, etc.) fully represent our 5 major domains? Are we missing explicit references to AI/Data or Cloud native learning?
2. Alignment with "Boxes": Is the relationship between "Box", "Domain", and "Sub-domain" clear in this sentence?
3. Suggestions: If you think it can be improved, please provide 2-3 refined options (e.g., one that is broader/more inclusive, and one that aligns perfectly with the 5 major domains).
````

### Turn 4 — 15:05 CET — chose option C

````text
please apply C with the line 11 trim
````

---

## #008 — Propagate the domain taxonomy through TECH_STACK.md and STATUS.md

- **Started:** 2026-12-10 15:13 CET
- **Completed:** 2026-12-10 16:47 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/TECH_STACK.md`, `docs/STATUS.md`
- **Notes:** Cleared the gap `#007` knowingly left open when the three follow-on edits were declined. The contract turned out to disagree in two places, not one: `GET /api/domains` was missing entirely, and `GET /api/projects` still returned `{ slug, title, description }` without the `domain`, `subdomain` and `status` fields the taxonomy needs — the same change caused both, and only the first had been noticed. Deferring the follow-ons cost a second round trip and let the drift widen quietly in between; worth weighing next time against the benefit of keeping a review small.

### Turn 1 — 15:13 CET — the API contract

````text
add GET /api/domains to the Phase 0 contract in TECH_STACK.md, which still disagrees with INTENT.md
````

### Turn 2 — 16:45 CET — the remaining three items

````text
please continue closing three leftover doc items
````

---

## #009 — Resolve open questions from already-documented facts

- **Started:** 2026-12-10 17:41 CET
- **Completed:** 2026-12-10 17:59 CET
- **Agent:** Claude Code (Opus 5)
- **Artifacts:** `docs/INTENT.md`, `docs/TECH_STACK.md`, `docs/STATUS.md`
- **Notes:** Four questions — #3, #7, #8, #13 — turned out to be already answered by decisions recorded elsewhere; resolving them added no new design, only the writing-down. A useful pattern: decisions made while editing `TECH_STACK.md` had been quietly settling open questions in `INTENT.md` without anyone closing them. The audit also caught a stale threshold (#7 said "revisit at ~5 boxes" while three other places said ~8) and surfaced a latent conflict in #8 — the Polyglot box in the candidate table needs a non-Python process, so "one FastAPI app" cannot hold forever. #5 and #14 stay open: one is a matter of taste, the other needs a real `craft` box to exist first.

### Turn 1 — 17:41 CET — request

````text
There are questions that are still open and documented in the "Questions and answers" section in the docs/INTENT.md file.

Please read the AGENTS.md, docs/INTENT.md, docs/STATUS.md, and docs/TECH_STACK.md files first.

Analyze these files and perform the following tasks:
1. Identify which open questions in INTENT.md can be answered and resolved using the facts, decisions, and status already documented in AGENTS.md, STATUS.md, or TECH_STACK.md.
2. For questions that can be resolved, draft the exact answers based on the documented information.
3. For questions that cannot be resolved because they require a design decision from me, list them separately and briefly explain what information is missing.

Please present your analysis and proposed answers in the terminal first. Do not modify the docs/INTENT.md file directly until I review and approve your suggestions.
````

### Turn 2 — 18:05 CET — approved

````text
Please apply these four resolutions to docs/INTENT.md, along with the STATUS.md and TECH_STACK.md updates listed above
````
