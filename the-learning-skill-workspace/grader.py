#!/usr/bin/env python3
"""Programmatic grader for the-learning-skill evals.

Reads outputs from a single run directory and produces grading.json.
Each eval has a tailored set of objective checks; the script encodes them.
For subjective checks (e.g. "uses Feynman framing") the script does best-effort
keyword detection and notes that the check is heuristic.

Usage:
    python grader.py <iteration_dir>

Where iteration_dir contains:
    eval-0-<name>/with_skill/outputs/...
    eval-0-<name>/without_skill/outputs/...
    eval-1-<name>/...
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass
class CheckResult:
    text: str
    passed: bool
    evidence: str


def list_outputs(outputs_dir: Path) -> list[Path]:
    if not outputs_dir.exists():
        return []
    return [p for p in outputs_dir.rglob("*") if p.is_file()]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def find_files(outputs_dir: Path, pattern: re.Pattern, max_size_mb: float = 5.0) -> list[Path]:
    out = []
    for p in list_outputs(outputs_dir):
        if pattern.search(p.name):
            try:
                if p.stat().st_size <= max_size_mb * 1024 * 1024:
                    out.append(p)
            except OSError:
                continue
    return out


def all_text(outputs_dir: Path) -> str:
    """Concatenate text content of all output files (excluding very large/binary)."""
    parts = []
    for p in list_outputs(outputs_dir):
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".pyc"}:
            continue
        try:
            if p.stat().st_size > 5 * 1024 * 1024:
                continue
        except OSError:
            continue
        parts.append(f"--- {p.relative_to(outputs_dir)} ---\n{read_text(p)}")
    return "\n".join(parts)


def has_substr(haystack: str, needles: list[str], at_least: int = 1) -> tuple[bool, list[str]]:
    h = haystack.lower()
    found = [n for n in needles if n.lower() in h]
    return (len(found) >= at_least, found)


# ---- Card / question counting helpers ----

def count_anki_cards(outputs_dir: Path) -> tuple[int, list[Path]]:
    files = find_files(outputs_dir, re.compile(r"\.tsv$", re.IGNORECASE))
    total = 0
    for p in files:
        for line in read_text(p).splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "\t" in line:
                total += 1
    return total, files


def count_html_flashcards(outputs_dir: Path) -> tuple[int, list[Path]]:
    files = find_files(outputs_dir, re.compile(r"flashcard|cards?\.html$", re.IGNORECASE))
    total = 0
    for p in files:
        text = read_text(p)
        m = re.search(r"const CARDS = (\[.+?\]);", text, re.DOTALL)
        if not m:
            continue
        try:
            cards = json.loads(m.group(1))
            total += len(cards)
        except Exception:
            front_count = text.count('"front"')
            total += front_count
    return total, files


def count_quiz_questions(outputs_dir: Path) -> tuple[int, list[Path]]:
    files = find_files(outputs_dir, re.compile(r"quiz.*\.html$|.*-quiz\.html$", re.IGNORECASE))
    total = 0
    for p in files:
        text = read_text(p)
        m = re.search(r"const QUIZ = (\[.+?\]);", text, re.DOTALL)
        if not m:
            continue
        try:
            qs = json.loads(m.group(1))
            total += len(qs)
        except Exception:
            total += text.count('"question"')
    return total, files


def has_schedule(outputs_dir: Path) -> tuple[bool, list[Path]]:
    md_files = find_files(outputs_dir, re.compile(r"schedule.*\.md$|spaced.*\.md$|.*-schedule\.md$", re.IGNORECASE))
    ics_files = find_files(outputs_dir, re.compile(r"\.ics$", re.IGNORECASE))
    return (bool(md_files or ics_files), md_files + ics_files)


def has_markdown(outputs_dir: Path) -> list[Path]:
    return find_files(outputs_dir, re.compile(r"\.md$", re.IGNORECASE))


def has_response(outputs_dir: Path) -> Path | None:
    candidates = find_files(outputs_dir, re.compile(r"^response\.md$", re.IGNORECASE))
    return candidates[0] if candidates else None


# ---- Per-eval grading ----

def grade_eval_0(outputs_dir: Path) -> list[CheckResult]:
    """concurrent-transactions"""
    checks = []
    blob = all_text(outputs_dir)
    response_path = has_response(outputs_dir)
    response = read_text(response_path) if response_path else ""

    # 1. Goal framing
    goal_keywords = ["goal", "you said", "you mentioned", "your aim", "understand-it", "remember-it",
                     "1 hour", "20 min", "20 minutes", "next month", "1 month"]
    found_goal, hits = has_substr(response, goal_keywords)
    checks.append(CheckResult(
        "Response quickly establishes or assumes a learning goal (understand-it / use-it / pass-it / etc.) rather than diving into a wall of text",
        found_goal and len(response) < 12000,
        f"Goal-framing keywords found: {hits[:5]}; response length: {len(response)} chars"
    ))

    # 2. Active recall / Feynman / first-principles framing
    active_keywords = ["feynman", "first principles", "active recall", "in your own words",
                       "explain back", "explain it", "your turn", "predict", "your answer",
                       "what do you think"]
    has_active, ah = has_substr(blob, active_keywords)
    checks.append(CheckResult(
        "Response uses an active-recall, Feynman, or first-principles framing — does not just lecture passively",
        has_active,
        f"Active framing keywords: {ah[:5]}"
    ))

    # 3. Asks a question and signals waiting
    has_q = "?" in response
    waiting_keywords = ["take your time", "i'll wait", "when you", "let me know", "your turn",
                        "answer that", "what's your", "in your own words", "tell me"]
    has_wait, wh = has_substr(response, waiting_keywords)
    checks.append(CheckResult(
        "Response asks the user to produce something (explain in own words, predict, or answer a question) AND signals that it is waiting for the user, rather than asking and immediately self-answering",
        has_q and has_wait,
        f"Has '?': {has_q}; waiting keywords: {wh[:5]}"
    ))

    # 4. Markdown notes with concept coverage
    md_files = [p for p in has_markdown(outputs_dir) if p.name != "response.md" and "notes.json" not in p.name]
    md_blob = "\n".join(read_text(p) for p in md_files)
    iso_concepts = ["dirty read", "non-repeatable", "phantom", "lost update", "write skew", "snapshot"]
    n_concepts = sum(1 for c in iso_concepts if c.lower() in md_blob.lower())
    checks.append(CheckResult(
        "Response saves a markdown notes/cheat-sheet file with concrete useful content on isolation levels (mentions at least three of: dirty read, non-repeatable read, phantom read, lost update, write skew)",
        bool(md_files) and n_concepts >= 3,
        f"Markdown files: {[p.name for p in md_files]}; isolation concepts found: {n_concepts}"
    ))

    # 5. Flashcards (>=5)
    n_anki, anki_files = count_anki_cards(outputs_dir)
    n_html, html_files = count_html_flashcards(outputs_dir)
    total_cards = n_anki + n_html
    checks.append(CheckResult(
        "Response generates flashcards or an Anki deck or an HTML flashcard app file with at least 5 cards covering the topic",
        total_cards >= 5,
        f"Anki cards: {n_anki} ({[p.name for p in anki_files]}); HTML cards: {n_html} ({[p.name for p in html_files]})"
    ))

    # 6. Schedule
    has_sched, sched_files = has_schedule(outputs_dir)
    checks.append(CheckResult(
        "Response generates a spaced-repetition schedule (markdown or .ics file or both) targeting the topic",
        has_sched,
        f"Schedule files: {[p.name for p in sched_files]}"
    ))

    # 7. Used scripts
    notes_files = find_files(outputs_dir, re.compile(r"^notes\.json$"))
    notes_blob = "\n".join(read_text(p) for p in notes_files)
    script_mentions = ["generate_flashcards_html", "generate_anki_deck", "generate_quiz_html", "generate_schedule"]
    used_script = any(s in notes_blob or s in blob for s in script_mentions)
    checks.append(CheckResult(
        "Response calls out the right reference scripts/files (e.g. uses generate_flashcards_html.py / generate_schedule.py / generate_anki_deck.py from the skill)",
        used_script,
        f"Script mentions found in outputs: {[s for s in script_mentions if s in (notes_blob + blob)]}"
    ))

    # 8. Next session
    next_keywords = ["come back", "tomorrow", "next session", "next time", "drill me", "test me",
                     "tomorrow's", "see you", "schedule"]
    has_next, nh = has_substr(response, next_keywords)
    checks.append(CheckResult(
        "Response explicitly tells the user when/how to come back for the next session",
        has_next,
        f"Next-session keywords: {nh[:5]}"
    ))

    return checks


def grade_eval_1(outputs_dir: Path) -> list[CheckResult]:
    """raft-interview-prep"""
    checks = []
    blob = all_text(outputs_dir)
    response_path = has_response(outputs_dir)
    response = read_text(response_path) if response_path else ""

    # 1. Exam-prep framing with deadline
    exam_keywords = ["interview", "tuesday", "5-day", "5 day", "next week", "deadline",
                     "by tuesday", "pass-it", "pass it", "pattern-match"]
    has_exam, eh = has_substr(blob, exam_keywords)
    checks.append(CheckResult(
        "Response identifies the goal as exam/interview prep (pass-it framing) with a 5-day deadline rather than treating it as open-ended understanding",
        has_exam,
        f"Exam-framing keywords: {eh[:5]}"
    ))

    # 2. Diagnostic targets weak spots
    weak_keywords = ["network partition", "leader fail", "log compaction", "in-flight commit",
                     "split brain", "split-brain", "during replication", "minority"]
    has_diag, dh = has_substr(response, weak_keywords)
    checks.append(CheckResult(
        "Response includes diagnostic questions that target the user's stated weak spots (network partitions, leader failures, log replication edge cases) — not just basic 'what is Raft' questions",
        has_diag,
        f"Weak-spot keywords in response: {dh[:5]}"
    ))

    # 3. Scenario-based questions
    scenario_keywords = ["scenario", "imagine", "what if", "what happens", "during a", "suppose",
                         "say a", "consider", "follower lags", "partition splits", "network split"]
    has_scen, sh = has_substr(blob, scenario_keywords, at_least=2)
    checks.append(CheckResult(
        "Response includes scenario-based questions or stress-tests rather than only conceptual questions",
        has_scen,
        f"Scenario keywords found (>=2): {sh[:5]}"
    ))

    # 4. Quiz HTML with >=5 questions
    n_quiz, quiz_files = count_quiz_questions(outputs_dir)
    checks.append(CheckResult(
        "Response saves a quiz HTML file (using generate_quiz_html.py) or equivalent quiz artifact with at least 5 scenario questions",
        n_quiz >= 5,
        f"Quiz files: {[p.name for p in quiz_files]}; questions: {n_quiz}"
    ))

    # 5. Markdown plan covering all 4 topics
    md_files = [p for p in has_markdown(outputs_dir) if p.name != "response.md"]
    md_blob = "\n".join(read_text(p) for p in md_files)
    raft_topics = ["leader election", "log replication", "partition", "log compaction"]
    n_topics = sum(1 for t in raft_topics if t.lower() in md_blob.lower())
    checks.append(CheckResult(
        "Response saves a markdown study plan/cheat sheet covering the topics mentioned (leader election, log replication, partition handling, log compaction)",
        bool(md_files) and n_topics >= 3,
        f"Markdown files: {[p.name for p in md_files]}; raft topics covered: {n_topics}/4"
    ))

    # 6. Time-budgeted
    budget_keywords = ["6 hour", "6h", "5 day", "1 hour", "1.2 hour", "60 min",
                       "day 1", "day 2", "day 3", "day 4", "day 5", "tuesday"]
    has_budget, bh = has_substr(blob, budget_keywords, at_least=2)
    checks.append(CheckResult(
        "Response produces a time-budgeted plan that fits 6 hours over 5 days (does not propose a 40-hour curriculum)",
        has_budget,
        f"Time-budget keywords (>=2): {bh[:5]}"
    ))

    # 7. Asks user to do something active now
    active_now_keywords = ["right now", "first question", "answer this", "tell me",
                           "in your own words", "walk me through", "your turn", "let's start"]
    has_now, nh = has_substr(response, active_now_keywords)
    checks.append(CheckResult(
        "Response asks the user to do something active right now — answer a diagnostic question, explain something — rather than only delivering a plan",
        has_now,
        f"Active-now keywords: {nh[:5]}"
    ))

    # 8. Signals waiting
    wait_keywords = ["?", "take your", "your answer", "let me know", "back to me", "i'll wait",
                     "when you", "after you"]
    has_q = "?" in response
    has_wait, wh = has_substr(response, wait_keywords[1:])
    checks.append(CheckResult(
        "Response signals it is waiting for the user's input rather than answering its own questions",
        has_q and has_wait,
        f"Has '?': {has_q}; waiting keywords: {wh[:5]}"
    ))

    return checks


def grade_eval_2(outputs_dir: Path) -> list[CheckResult]:
    """mandarin-memorization"""
    checks = []
    blob = all_text(outputs_dir)
    response_path = has_response(outputs_dir)
    response = read_text(response_path) if response_path else ""

    # 1. Treat as memorization, not understanding
    mem_keywords = ["memorize", "remember", "retention", "recall", "memorization",
                    "spaced repetition", "remember-it", "long-term memory"]
    has_mem, mh = has_substr(blob, mem_keywords, at_least=2)
    checks.append(CheckResult(
        "Response treats this as a remember-it / memorization goal, not a conceptual-understanding goal",
        has_mem,
        f"Memorization keywords (>=2): {mh[:5]}"
    ))

    # 2. >=20 cards with Chinese characters
    n_anki, anki_files = count_anki_cards(outputs_dir)
    n_html, html_files = count_html_flashcards(outputs_dir)
    total_cards = n_anki + n_html
    has_chinese = bool(re.search(r"[一-鿿]", blob))
    checks.append(CheckResult(
        "Response generates an Anki deck (TSV) or HTML flashcards file with at least 20 actual cards (not just placeholder text), each containing the character, pinyin, and meaning at minimum",
        total_cards >= 20 and has_chinese,
        f"Cards: anki={n_anki}, html={n_html}; Chinese chars present: {has_chinese}"
    ))

    # 3. Schedule
    has_sched, sched_files = has_schedule(outputs_dir)
    checks.append(CheckResult(
        "Response generates a spaced-repetition schedule (markdown and/or .ics)",
        has_sched,
        f"Schedule files: {[p.name for p in sched_files]}"
    ))

    # 4. Encoding strategies beyond rote
    encoding_keywords = ["radical", "mnemonic", "chunk", "category", "story", "association",
                         "stroke order", "componentbreakdown", "etymology", "image"]
    has_enc, eh = has_substr(blob, encoding_keywords)
    checks.append(CheckResult(
        "Response provides memory-encoding strategies beyond rote review (radicals, mnemonics, chunking by category, or similar) — not just 'review the list'",
        has_enc,
        f"Encoding keywords: {eh[:5]}"
    ))

    # 5. Daily protocol
    protocol_keywords = ["daily", "30 min", "30-minute", "warm-up", "warmup", "review old",
                         "new material", "5 minutes", "10 minutes", "15 minutes", "step 1", "step 2"]
    has_proto, ph = has_substr(blob, protocol_keywords, at_least=2)
    checks.append(CheckResult(
        "Response provides a concrete daily 30-min protocol the user can follow (e.g. structured into review + new material + recall test)",
        has_proto,
        f"Protocol keywords (>=2): {ph[:5]}"
    ))

    # 6. Used scripts (or has artifacts equivalent)
    notes_files = find_files(outputs_dir, re.compile(r"^notes\.json$"))
    notes_blob = "\n".join(read_text(p) for p in notes_files)
    script_mentions = ["generate_flashcards_html", "generate_anki_deck", "generate_schedule"]
    used_script = any(s in (notes_blob + blob) for s in script_mentions)
    has_artifacts = (total_cards >= 20) and has_sched
    checks.append(CheckResult(
        "Response either uses the actual generation scripts (generate_anki_deck.py, generate_flashcards_html.py, generate_schedule.py) or creates equivalent artifacts manually",
        used_script or has_artifacts,
        f"Used scripts: {used_script}; equivalent artifacts: {has_artifacts}"
    ))

    # 7. Indefinite horizon
    indef_keywords = ["indefinite", "as long as", "long-term", "ongoing", "no deadline",
                      "sustainable", "every day", "daily for", "month after month"]
    has_indef, ih = has_substr(blob, indef_keywords)
    checks.append(CheckResult(
        "Response acknowledges the user has indefinite time horizon (rather than imposing an artificial deadline)",
        has_indef,
        f"Indefinite-horizon keywords: {ih[:5]}"
    ))

    return checks


def grade_eval_3(outputs_dir: Path) -> list[CheckResult]:
    """rust-cli-roadmap"""
    checks = []
    blob = all_text(outputs_dir)
    response_path = has_response(outputs_dir)
    response = read_text(response_path) if response_path else ""

    # 1. 8-week roadmap with stages and checkpoints
    md_files = [p for p in has_markdown(outputs_dir) if p.name != "response.md"]
    md_blob = "\n".join(read_text(p) for p in md_files)
    has_weeks = bool(re.search(r"week\s*[1-8]", md_blob, re.IGNORECASE))
    has_stages = "stage" in md_blob.lower() or "week 1" in md_blob.lower() or "week one" in md_blob.lower()
    has_checkpoints = "checkpoint" in md_blob.lower() or "milestone" in md_blob.lower()
    checks.append(CheckResult(
        "Response produces an 8-week roadmap in markdown form with clear stages and checkpoints (not just 'study this for a while, then move on')",
        bool(md_files) and has_weeks and has_stages and has_checkpoints,
        f"MD files: {[p.name for p in md_files]}; week-N: {has_weeks}; stages: {has_stages}; checkpoints: {has_checkpoints}"
    ))

    # 2. Time budget calibrated to 5 hr/week
    budget_keywords = ["5 hour", "5h", "5 hr", "40 hour", "40h", "1 hour a day", "30-45"]
    has_budget, bh = has_substr(blob, budget_keywords)
    checks.append(CheckResult(
        "Response calibrates the plan to ~5 hours/week (40 hours total), not a 100-hour fantasy plan",
        has_budget,
        f"Budget keywords: {bh[:5]}"
    ))

    # 3. Ownership specifically addressed with deliberate practice
    own_keywords = ["ownership", "borrow", "borrowing", "lifetime", "deliberate practice",
                    "drill", "practice problems", "rustlings"]
    has_own, oh = has_substr(blob, own_keywords, at_least=2)
    has_dp = "deliberate" in blob.lower() or "drill" in blob.lower() or "practice" in blob.lower()
    checks.append(CheckResult(
        "Response treats ownership as a specifically-flagged weak point and addresses it with deliberate practice early (not 'read chapter 4 and you'll be fine')",
        has_own and has_dp,
        f"Ownership keywords: {oh[:5]}; deliberate-practice signal: {has_dp}"
    ))

    # 4. Specific named resources
    resource_keywords = ["rustlings", "the rust programming language", "trpl", "crust of rust",
                         "programming rust", "rust by example", "exercism", "advent of code",
                         "tour of rust", "rustonomicon", "official book"]
    has_res, rh = has_substr(blob, resource_keywords, at_least=2)
    checks.append(CheckResult(
        "Response includes specific named resources (books, courses, doc sections, exercises like Rustlings or Exercism) — not just 'find a Rust tutorial'",
        has_res,
        f"Named resources (>=2): {rh[:5]}"
    ))

    # 5. Concrete checkpoints
    concrete_kw = ["working code", "working program", "exercise", "solve", "build a",
                   "passes", "all tests", "compile", "ship", "produce a", "demo"]
    has_concrete, ch = has_substr(blob, concrete_kw, at_least=2)
    checks.append(CheckResult(
        "Response ties checkpoints to concrete artifacts (working code, exercises completed, etc.) rather than 'feel comfortable with X'",
        has_concrete,
        f"Concrete-artifact keywords (>=2): {ch[:5]}"
    ))

    # 6. Roadmap saved to markdown
    has_roadmap_md = any("roadmap" in p.name.lower() or "plan" in p.name.lower() for p in md_files)
    checks.append(CheckResult(
        "Response saves the roadmap to a markdown file on disk",
        has_roadmap_md or bool(md_files),
        f"Markdown roadmap-like files: {[p.name for p in md_files]}"
    ))

    # 7. Started today
    today_keywords = ["today", "right now", "let's start", "first session", "starting now",
                      "begin with", "your first", "to start"]
    has_today, th = has_substr(response, today_keywords)
    checks.append(CheckResult(
        "Response starts the first session today rather than only handing over a plan",
        has_today,
        f"Today-action keywords: {th[:5]}"
    ))

    # 8. Active engagement
    active_kw = ["?", "your turn", "let me know", "tell me", "in your own words",
                 "what would", "predict", "your answer", "explain"]
    has_q = "?" in response
    active_signals = sum(1 for kw in active_kw[1:] if kw in response.lower())
    checks.append(CheckResult(
        "Response asks the user to engage actively (a starting question, an exercise, or running through a concept) rather than ending with 'good luck'",
        has_q and active_signals >= 1,
        f"Has '?': {has_q}; active-engagement signals: {active_signals}"
    ))

    return checks


GRADERS: dict[int, Callable[[Path], list[CheckResult]]] = {
    0: grade_eval_0,
    1: grade_eval_1,
    2: grade_eval_2,
    3: grade_eval_3,
}


def grade_run(run_dir: Path, eval_id: int) -> dict:
    outputs_dir = run_dir / "outputs"
    grader = GRADERS[eval_id]
    checks = grader(outputs_dir)
    passed = sum(1 for c in checks if c.passed)
    total = len(checks)
    return {
        "expectations": [{"text": c.text, "passed": c.passed, "evidence": c.evidence} for c in checks],
        "summary": {
            "passed": passed,
            "failed": total - passed,
            "total": total,
            "pass_rate": passed / total if total else 0.0
        }
    }


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: grader.py <iteration_dir>", file=sys.stderr)
        return 1
    iteration_dir = Path(sys.argv[1])
    if not iteration_dir.exists():
        print(f"Error: {iteration_dir} not found", file=sys.stderr)
        return 1

    summaries = []
    for eval_dir in sorted(iteration_dir.iterdir()):
        if not eval_dir.is_dir() or not eval_dir.name.startswith("eval-"):
            continue
        # Parse eval-id from name like "eval-0-name"
        m = re.match(r"^eval-(\d+)-", eval_dir.name)
        if not m:
            continue
        eval_id = int(m.group(1))
        for config in ("with_skill", "without_skill"):
            run_dir = eval_dir / config
            if not run_dir.exists():
                continue
            grading = grade_run(run_dir, eval_id)
            grading_path = run_dir / "grading.json"
            grading_path.write_text(json.dumps(grading, indent=2), encoding="utf-8")
            summaries.append({
                "eval_id": eval_id,
                "eval_name": eval_dir.name.replace(f"eval-{eval_id}-", ""),
                "configuration": config,
                "pass_rate": grading["summary"]["pass_rate"],
                "passed": grading["summary"]["passed"],
                "total": grading["summary"]["total"],
                "grading_path": str(grading_path.relative_to(iteration_dir.parent)),
            })

    print(json.dumps({"summaries": summaries}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
