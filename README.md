# the-learning-skill

A Claude Code skill that turns "explain X to me" requests into a real learning loop instead of a wall of text the user reads, feels good about, and forgets within a week.

The skill activates whenever someone wants to learn, study, master, or understand something — a concept, a tool, a body of knowledge, a skill — and runs them through a structured arc: frame the goal, ingest sources, diagnose the starting point, plan the techniques, **engage** them in a first session right now (active recall, not lecture), and persist durable artifacts they can keep using after the conversation ends.

## What it produces

Every run writes a per-session nested directory in the current working directory:

```
<cwd>/<topic-slug>-<YYYYMMDD-HHMM>/
    notes.md                # markdown study notes / cheat sheet
    flashcards.html         # self-contained click-to-study app
    quiz.html               # self-contained quiz app with scoring
    schedule.md             # spaced-repetition review plan
    schedule.ics            # importable calendar events
    cheatsheet.pdf          # printable review card, 0.5" margins
```

Multi-topic sessions get sub-directories per topic, each with its own cheatsheet PDF.

## What's in this repo

```
the-learning-skill/
    SKILL.md                # the skill itself — the operating instructions Claude follows
    references/             # technique playbooks loaded on demand
        feynman-technique.md
        first-principles.md
        active-recall.md
        spaced-repetition.md
        knowledge-summary.md
        learning-roadmap.md
        weakness-assessment.md
        elaborative-interrogation.md
        interleaving-and-variation.md
        analogies-and-metaphors.md
        deliberate-practice.md
        source-distillation.md
    scripts/                # artifact generators
        generate_anki_deck.py
        generate_flashcards_html.py
        generate_quiz_html.py
        generate_schedule.py
        generate_cheatsheet_pdf.py
    assets/                 # HTML templates for the flashcard / quiz apps
    evals/                  # eval inputs for benchmarking the skill

the-learning-skill-workspace/
    aggregate.py            # roll up benchmark results across iterations
    grader.py               # score skill outputs against rubrics
    iteration-1/            # benchmark outputs from one iteration
```

## Design principles

The skill is built around three claims from the learning-science literature:

1. **Active beats passive.** When there's a choice between the user reading something and the user *producing* something (an explanation, an answer, an analogy), the skill chooses production and waits for them to do it.
2. **Spaced beats massed.** A topic touched three times across two weeks beats one studied for an afternoon. The schedule is built into the plan and dropped onto the calendar.
3. **Specific beats generic.** "Learn React" is not a goal. The skill drags users toward concrete, time-boxed, measurable goals before it teaches anything.

## The artifact scripts

| Script | Purpose | Output |
|---|---|---|
| `generate_anki_deck.py` | Anki-importable deck | `.tsv` + README |
| `generate_flashcards_html.py` | Self-contained HTML flashcard app | `.html` |
| `generate_quiz_html.py` | Self-contained HTML quiz app | `.html` |
| `generate_schedule.py` | Spaced-repetition schedule + calendar events | `.md` + `.ics` |
| `generate_cheatsheet_pdf.py` | Printable PDF cheatsheet (0.5" margins) | `.pdf` |

The PDF cheatsheet generator auto-detects an available backend (Chrome / Chromium headless, `weasyprint`, or `wkhtmltopdf`). If none is installed, it prints platform-specific install instructions for macOS, Linux, and Windows and exits non-zero — the skill is wired to surface those instructions to the user rather than silently skip the PDF.

## Installing the skill

Drop the `the-learning-skill/` directory into your Claude Code skills location (typically `~/.claude/skills/` for user-level skills, or your project's `.claude/skills/` for project-level skills). The skill is auto-discovered and triggers on phrases like "teach me", "help me learn", "I'm trying to understand", "quiz me on", "make flashcards for", "I have an exam on", and similar — see the description in `SKILL.md` for the full trigger surface.

## Evaluation

`the-learning-skill-workspace/` contains the benchmark harness used to evaluate skill iterations against representative learning tasks (e.g. "explain Postgres concurrent transactions", "help me prep for a Raft interview", "Mandarin vocabulary memorization", "Rust CLI roadmap"). Each iteration's outputs and grades live under `iteration-N/`.

## License

MIT — see [LICENSE](LICENSE). You can use, modify, and redistribute this skill freely, including in proprietary work, as long as the copyright notice is preserved.
