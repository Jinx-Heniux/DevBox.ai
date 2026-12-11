# DevBox.ai

SIDENOTE: this repo is for a personal learning project.

## Where to find things

- `docs/INTENT.md`: what we're building
- `docs/TECH_STACK.md`: the stack
- `docs/SPEC.md`: MVP requirements and design
- `docs/STATUS.md`: what's done so far
- `docs/PROMPT_LOG.md`: every prompt the human has given an agent on this project

## When to update
- Update `docs/PROMPT_LOG.md` on **every** prompt — see "Always: log the prompt" below
- Update `docs/STATUS.md` when you finish a piece of work
- Update `docs/TECH_STACK.md` whenever a dependency, tool, or version decision enters or leaves the project
- Update `docs/INTENT.md` when the intent, scope, or constraints change, or when an open question is resolved — not when code changes

## Always: log the prompt

Every prompt the human sends must reach `docs/PROMPT_LOG.md` before you finish your turn. This is not optional and does not wait to be asked.

The log is organised **by task, not by message**: one entry = one goal, however many prompts it took to get there.

**Where does this prompt go?**

- **Continue the entry at the bottom of the log** if the prompt only makes sense as a follow-up to it — an approval or rejection, a refinement of what you just produced, a correction, or an answer to a question you asked.
- **Start a new entry** if the prompt sets a new objective: a different deliverable, a different part of the repo, or a change of subject.
- **Unsure?** Ask whether the prompt would make sense to a reader who skipped the previous entry. Yes → new entry. No → continue the open one.

**Recording it**

- Record prompt text **verbatim** — never fix typos, summarise, reword, or truncate.
- A bare approval carrying no new information ("yes", "ok", "go ahead") is recorded as a one-line turn with its timestamp, not as a fenced block of its own.
- Any prompt with real content gets its own fenced block, in order, within the entry.
- **Record what the prompt points at.** If a prompt refers to something you produced — options you offered, a list of edits you proposed, a draft — record those referents in a `**Context:**` block above the prompt, including the ones rejected or declined. A turn must be executable from the log alone. See "Turn-level context" in `docs/PROMPT_LOG.md`.
- Get timestamps from the `date` command rather than guessing them.
- Log the prompt even when it leads to no code change — a question, a correction, or a rejected idea is still part of the project's history.

**Maintaining entries**

- Only the **last** entry may be added to. Every entry above it is closed — never alter a closed entry's prompt text.
- Within the open entry, keep the title, `Completed`, `Artifacts`, `Open threads` and `Notes` current as the task progresses. These describe the task, so they are expected to change until it is done.
- IDs are sequential and never reused.
- Follow the entry template at the top of `docs/PROMPT_LOG.md`.
