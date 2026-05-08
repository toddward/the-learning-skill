# Rust → Markdown-Linter CLI: 8-Week Roadmap

**Goal:** Ship a working CLI markdown linter (`mdlint`-style) that enforces your company's docs style guide — installable as a single binary, ~600–1000 LOC, with tests and a `--fix` flag for at least one rule.

**Time budget:** 5 hrs/week × 8 weeks = **40 hours total**.

**Starting point:** 12 yrs Python/TS. Two prior failed attempts at Rust where ownership stumped you. No assumed Rust knowledge from prior tries — we treat the slate as blank but lean on your strong programming intuition.

**End date:** 2026-07-02 (Thu, week 8).

## The shape

```
Week 1–2: Ownership boot camp (the thing that bounced you twice)
Week 3:   Types — structs, enums, Result/Option, error handling
Week 4:   Traits, generics, lifetimes-in-types
Week 5:   Strings, files, iterators — the actual material a linter chews on
Week 6:   Project scaffolding — clap, glob, ignore, your first rule
Week 7:   3 more rules + tests + the --fix flag
Week 8:   Polish, packaging, ship
```

## Why this shape

- **Two weeks on ownership, not one.** You've bounced twice. That's data. We don't pretend one week will work this time. Ownership is the one concept that, if not solid, will sabotage every later stage. We *over-invest* here so it never holds you back again.
- **No async, no tokio, no macros, no unsafe.** A markdown linter is I/O-bound but not concurrent-IO-bound. You can read files synchronously and ship a fast tool. Cutting async saves you ~8 hours of distraction.
- **Project-first from week 6.** You don't need to "finish learning Rust" before building. You need *just enough* to start, and the project itself becomes the practice.
- **Spaced reviews on ownership are baked in.** Every week reuses ownership concepts. That's deliberate — you'll see them in new contexts (week 3 in `Result`, week 4 in trait bounds, week 5 in iterators), which is how the concepts become permanent.

---

## Stage 1 — Ownership boot camp, part 1 (Week 1, 5h)

**Outcome:** You can read 8 out of 10 ownership-related compiler errors and explain in your own words what's wrong before reading the compiler hint. You can write a function that takes a `&str`, mutates a local `String`, and returns a `String` without fighting the borrow checker.

**Sessions:**
- **Session A (1h):** Read TRPL Ch. 4 (Understanding Ownership: 4.1–4.3). https://doc.rust-lang.org/book/ch04-00-understanding-ownership.html. After each subsection, close the page and write 3 sentences from memory in a notes file. Re-read only what you couldn't recall.
- **Session B (2h):** Today's first session (already started — see response). Then Rustlings move/borrow exercises: `move_semantics1` through `move_semantics5`. (https://github.com/rust-lang/rustlings) Goal: solve all five with no peeking at solutions. If stuck >5 min on one, peek the hint (not the solution), reset the timer.
- **Session C (1h):** Drill — open the `rust-ownership-flashcards.html` deck. Run all 15 cards. Mark the ones you struggle on. Then re-do those.
- **Session D (1h):** Free-recall write-up. In a markdown file, write your own 600-word explanation of "why moves exist" aimed at a Python developer who's never seen Rust. No copying, no looking. Then compare to TRPL Ch. 4 and patch your gaps.

**Checkpoint:** Take this exact code, predict what the compiler says, then run it:

```rust
fn main() {
    let s = String::from("hello");
    let t = s;
    let u = format!("{} {}", s, t);
    println!("{}", u);
}
```

You should be able to say: "Won't compile. `s` was moved into `t` on line 3. Line 4 tries to use `s`, which is invalid — error E0382, 'borrow of moved value'. Fix: clone `s`, or use `&s` instead of `s` on line 3, or restructure to format before the move." If you can't do this without looking it up, redo Session B before advancing.

---

## Stage 2 — Ownership boot camp, part 2: borrowing & lifetimes (Week 2, 5h)

**Outcome:** You can write a function with explicit lifetime annotations when needed, predict whether `&` vs `&mut` is required for any given operation, and refactor a "fighting the borrow checker" snippet into idiomatic code.

**Sessions:**
- **Session A (1.5h):** Read TRPL Ch. 4.4 (slices) + Ch. 10.3 (lifetimes). After each, write 3 example pairs of "what you can't do, and what you do instead."
- **Session B (1h):** Watch Jon Gjengset's "Crust of Rust: Subtyping and Variance" on lifetimes — first 25 minutes. (https://www.youtube.com/watch?v=iVYWDIW71jk) Pause at every claim, predict the next slide.
- **Session C (1.5h):** Rustlings exercises: `references_and_borrowing` series + `lifetimes1` through `lifetimes3`. Time-box: if stuck >7 min on one, peek hint.
- **Session D (1h):** **Deliberate practice drill — Borrow Checker Boss Fights.** I'll generate this drill set when you come back tomorrow: 6 small (~15-line) snippets, each with a specific borrow-checker bug. Your job: in 5 min per snippet, identify the rule violated, then write a fix. No compiler. After each, paste your answer and I'll grade. Variation: same 6 problems re-ordered with different variable names so pattern-matching alone won't work.

**Checkpoint:** Quiz time. Take the `rust-ownership-quiz.html` (10 questions). Pass = 8/10. Below that → repeat Session D before week 3. Mark the ones you missed; we'll re-test them in week 3 (interleaved review).

---

## Stage 3 — Types, errors, modeling (Week 3, 5h)

**Outcome:** You can define a struct + enum to model a domain concept, derive useful traits, and write functions that return `Result<T, E>` with `?` propagation. You can read a function signature with `impl Trait` and `Box<dyn Error>` and explain what it does.

**Sessions:**
- **Session A (1h):** TRPL Ch. 5 (structs), Ch. 6 (enums + match), Ch. 9 (error handling). Skim — not deep read. You've done modeling 1000 times in TS.
- **Session B (1.5h):** **Mini-project: `lint-rule-types.rs`.** Define types you'll need for your linter:
  - `enum LintLevel { Error, Warning, Info }`
  - `struct LintIssue { rule: String, line: usize, col: usize, level: LintLevel, message: String }`
  - `enum LintError { IoError(io::Error), Parse(String), Config(String) }` with `From` impls and Display
  - `fn lint_file(path: &Path) -> Result<Vec<LintIssue>, LintError>` — stub
- **Session C (1.5h):** Rustlings `enums`, `errors`, `options` series.
- **Session D (1h):** **Spaced review of week 1–2.** 30 min flashcards (re-do the ones you missed). Then 30 min: take the week 1 checkpoint code, modify it to involve a function returning `Result<String, ...>` with `?`. Did your ownership intuition still hold? Note any wobble.

**Checkpoint:** Without notes, write a function `fn parse_config(path: &Path) -> Result<Config, ConfigError>` where `Config` is a struct you defined and `ConfigError` includes both an IO variant and a parse variant. Both arms of the error must be reachable through `?`. ~30 lines.

---

## Stage 4 — Traits, generics, the trait-bound mental model (Week 4, 5h)

**Outcome:** You can define a trait with one or two methods and implement it for two different types. You can write a function with a generic parameter and a single trait bound. You can read `where T: Display + Debug` and explain it.

**Sessions:**
- **Session A (1h):** TRPL Ch. 10.1, 10.2 (generics + traits). Skim.
- **Session B (2h):** **Project setup.** This is the start of `mdlint`.
  - `cargo new mdlint`
  - Define a `trait Rule { fn name(&self) -> &str; fn check(&self, line: &str, line_no: usize) -> Vec<LintIssue>; }`
  - Implement *one* simple rule: `MaxLineLength { limit: usize }`. Test it on a small markdown file.
  - Don't worry about clap/files yet — just call your function from `main()` with hardcoded input.
- **Session C (1.5h):** Read https://doc.rust-lang.org/rust-by-example/trait.html and sections on generics. Rustlings `traits` + `generics`.
- **Session D (0.5h):** **Spaced review.** Re-do 10 random ownership flashcards. Note: do you need notes for any?

**Checkpoint:** Add a second rule trait impl: `NoTrailingWhitespace`. Both rules should run from `main()` over a hardcoded markdown string and print issues to stdout. Commit it. (`git init` if you haven't.)

---

## Stage 5 — Strings, files, iterators, the std lib of a linter (Week 5, 5h)

**Outcome:** Comfortable reading files line-by-line, slicing strings safely (UTF-8 boundaries!), composing iterator chains. You should never reach for a `for` loop where `.filter().map().collect()` is cleaner.

**Sessions:**
- **Session A (0.5h):** Read TRPL Ch. 8.2 (Strings) carefully — UTF-8 will bite you.
- **Session B (1h):** Read https://doc.rust-lang.org/std/iter/trait.Iterator.html — scan, don't read end-to-end. Bookmark.
- **Session C (2h):** **Project work:** swap your hardcoded input for `std::fs::read_to_string` + iterate by `.lines()`. Add a third rule: `NoMultipleH1`. (Counts `# ` at line start; flags if > 1 in file.) This is your first multi-line stateful rule — interesting.
- **Session D (1.5h):** **Deliberate practice — iterator drills.** I'll generate 6 small problems of the form "given a Vec<String> of markdown lines, return X" — find headers, find indented code blocks, find tables. Constraint: must use iterator chains, no `for` loops. 10 min each.

**Checkpoint:** Run `mdlint <some-file.md>` and get printed issues for at least 3 rules. Commit.

---

## Stage 6 — CLI, args, real files, real ergonomics (Week 6, 5h)

**Outcome:** `mdlint` accepts paths/globs from the CLI, has `--help`, exits with the right status codes. Has `--config` for rule customization.

**Sessions:**
- **Session A (0.5h):** Read clap docs (https://docs.rs/clap/latest) — focus on derive API.
- **Session B (2h):** Add `clap::Parser` with: positional `paths: Vec<PathBuf>`, `--config <path>`, `--format <text|json>`, `--quiet`. Wire it up.
- **Session C (1.5h):** Add the `ignore` crate (or `walkdir`) for recursive directory traversal. Respect `.gitignore`. `mdlint docs/` should now lint every .md file under `docs/`.
- **Session D (1h):** Add config loading: a TOML file specifying which rules are on, and per-rule params (e.g., `max_line_length.limit = 100`). Use the `toml` and `serde` crates. **Spaced review:** re-take the ownership quiz. You should be at 9–10/10 by now.

**Checkpoint:** `mdlint --config .mdlint.toml docs/` produces a clean text report. Exit code 0 on no issues, 1 on issues.

---

## Stage 7 — More rules, tests, --fix (Week 7, 5h)

**Outcome:** 5–7 rules implemented (drawn from your real style guide), an integration test suite, and a `--fix` flag for at least one rule (e.g., trailing whitespace).

**Sessions:**
- **Session A (1.5h):** Look at your company's style guide. Translate 4 of its rules into your `Rule` trait. Some will be easy (regex-able), some will be hard (require context across lines). Don't pick the hardest 4 — pick a mix.
- **Session B (1.5h):** Write integration tests in `tests/integration.rs`. Each test: a small markdown fixture file + an expected list of issues. Use `assert_eq!` on the issues vector.
- **Session C (1.5h):** Implement `--fix` for `NoTrailingWhitespace`. Design question: do you mutate in place or write to stdout? Default to writing to stdout so it's pipe-able; add `--in-place` later if needed.
- **Session D (0.5h):** **Spaced review.** Borrow-checker boss fights, round 2. Same skill, new variations.

**Checkpoint:** Run `cargo test`. All green. Run `mdlint --fix path.md > path.md.fixed && diff path.md path.md.fixed`. The diff shows only the expected fixes.

---

## Stage 8 — Polish & ship (Week 8, 5h)

**Outcome:** A `v0.1.0` release. Installable. Documented. Used by you on real docs.

**Sessions:**
- **Session A (1h):** Write a README. Sections: install, usage examples, list of rules, config file format. Generate a sample config with `mdlint --init-config`.
- **Session B (1h):** `cargo clippy --all-targets -- -D warnings`. Fix everything. This is your first taste of "the linter for the linter writer." It will teach you idioms you skipped.
- **Session C (1h):** `cargo build --release`. Time it on your full docs corpus. If <2s for a typical repo, ship. If not, profile with `cargo flamegraph` (optional stretch).
- **Session D (2h):** **Real-world dogfood:** Run it on your company docs. File issues for false positives. Fix at least one. Tag `v0.1.0`. Decide: publish to crates.io, or just `cargo install --path .` for yourself? Either is fine.

**Checkpoint:** Demo it. Walk through the architecture in your own words to a coworker (or to me — come back and explain it). If you can describe how a markdown line flows through clap → file walker → rule trait impls → issue list → formatter without notes, you graduated.

---

## Reviews & spaced repetition

The schedule file `rust_ownership_and_borrowing-schedule.md` (and its `.ics`) gives you 6 dated review sessions of ownership material spread over 56 days — the curve is calibrated to hit you right before you'd start to forget. **Import the .ics into your calendar today.** Each review is a 25-minute retrieval block, not a re-read.

Independent of that schedule, every roadmap stage has a "spaced review" sub-session. That's where you re-touch earlier weeks' material in the *context* of new work — that interleaving is what produces durable transfer (vs. only abstract memorization).

## Re-planning checkpoint

**At the end of Week 2, re-evaluate.** If ownership still feels shaky, *do not advance to Stage 3 on schedule.* Spend Week 3 redoing Stage 2 with different exercises. Better to ship in 9 weeks than to bounce off it a third time. If ownership clicks easily, you have ~2 hours of slack — use it to start Stage 3 a touch early.

## When you finish

- A binary you actually use
- The vocabulary to read most idiomatic Rust without a dictionary
- The ability to learn the *next* Rust topic (async, macros, unsafe, embedded) on your own from the docs — because the friction-point (ownership) is no longer in the way
- A project to point to when someone asks "do you know Rust?"

## Resources, consolidated

- **Primary book:** "The Rust Programming Language" (TRPL), free online: https://doc.rust-lang.org/book/
- **Practice:** Rustlings, https://github.com/rust-lang/rustlings (clone + `rustlings watch`)
- **Lifetimes deep dive:** "Crust of Rust" YouTube series by Jon Gjengset
- **Docs you'll live in:** std, clap, ignore, serde, toml on docs.rs
- **For when you're stuck:** the compiler messages themselves are world-class. Read them slowly. They almost always tell you exactly what's wrong and how to fix it. The trap with Rust is *not reading the error*.

## What "Rust ownership clicked" looks like

You'll know you're past the prior bounces when:
- The compiler error message is *informative*, not *frustrating*. You read "borrowed value does not live long enough" and your first thought is "ah, I returned a reference into a local — I need to return the owned value or take a reference parameter," not "what does that even mean."
- You can *predict* whether code will compile before running it.
- You stop reaching for `.clone()` reflexively and start reaching for `&`/`&mut` first.
- You can refactor someone else's code and the borrow checker doesn't slow you down.

That's the destination. We get there in week 2.
