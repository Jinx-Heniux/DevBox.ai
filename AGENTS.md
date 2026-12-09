# DevBox.ai

SIDENOTE: this repo is for a personal learning project.

## Where to find things

- `docs/intent.md`: what we're building
- `docs/TECH_STACK.md`: the stack
- `docs/STATUS.md`: what's done so far
- `docs/PROMPT_LOG.md`: every prompt the human has given an agent on this project

## When to update
- Update `docs/PROMPT_LOG.md` on **every** prompt — see "Always: log the prompt" below
- Update `docs/STATUS.md` when you finish a piece of work
- Update `docs/TECH_STACK.md` whenever a dependency, tool, or version decision enters or leaves the project
- Update `docs/intent.md` when the intent, scope, or constraints change, or when an open question is resolved — not when code changes

## Always: log the prompt

Every time the human sends you a new prompt, question, or command, append it to `docs/PROMPT_LOG.md`. This is not optional and does not wait to be asked.

- Do it as part of handling the request — before you finish your turn, not in a later batch.
- Record the prompt **verbatim**: do not fix typos, summarise, reword, or truncate it.
- Follow the entry template documented at the top of `docs/PROMPT_LOG.md`: sequential ID, timestamp, agent, artifacts, and the prompt in a fenced code block. Append to the bottom.
- Get the timestamp from the `date` command rather than guessing it.
- Fill in `Artifacts` with the files you actually changed once you know them, so the log stays traceable.
- Log it even when the prompt leads to no code change — a question, a correction, or a rejected idea is still part of the project's history.
- One entry per prompt. Do not merge several prompts into one entry or retroactively edit an earlier entry's prompt text.
