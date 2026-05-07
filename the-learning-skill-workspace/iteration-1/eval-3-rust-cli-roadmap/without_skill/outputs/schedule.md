# 8-Week Rust + mdlint Schedule (5 hrs/week)

| Week | Theme | Reading (hrs) | Building (hrs) | Ship-it deliverable |
|------|-------|---------------|----------------|---------------------|
| 1 | Setup + ownership basics | 2.5 | 2.5 | `mdlint <file>` prints contents; on GitHub |
| 2 | Strings, errors, file I/O | 1.5 | 3.5 | One real lint rule firing |
| 3 | Structs, enums, modules | 1.0 | 4.0 | 3 rules running, modular code |
| 4 | Traits, generics, parser | 2.0 | 3.0 | Linter understands markdown AST |
| 5 | Tests + config | 1.5 | 3.5 | `cargo test` passes; toml config |
| 6 | Multi-file, polish | 0.5 | 4.5 | Runs on real docs repo |
| 7 | Performance + JSON output | 1.0 | 4.0 | Parallel; CI-ready |
| 8 | Release | 0.5 | 4.5 | Tagged v0.1.0, used by teammate |

## Week-by-week reading list

- **Week 1:** Rust Book Ch. 1–4
- **Week 2:** Rust Book Ch. 8–9 + anyhow docs
- **Week 3:** Rust Book Ch. 5–6
- **Week 4:** Rust Book Ch. 10 + pulldown-cmark docs
- **Week 5:** Rust Book Ch. 11–12
- **Week 6:** colored/walkdir docs (skim only)
- **Week 7:** rayon docs (skim only)
- **Week 8:** GitHub Actions for Rust (skim)

## Crates you'll add (in order)

1. `clap` (week 1) — arg parsing
2. `anyhow` (week 2) — error ergonomics
3. `pulldown-cmark` (week 4) — markdown parsing
4. `serde` + `toml` (week 5) — config loading
5. `walkdir` or `globset` (week 6) — file discovery
6. `owo-colors` (week 6) — output coloring
7. `rayon` (week 7) — parallelism
8. `serde_json` (week 7) — JSON output mode

## Recurring weekly rituals

- **Monday (or whatever day 1 is):** read 60–90 min, then start coding
- **Mid-week:** push commits, run `cargo clippy` and fix everything it suggests
- **End of week:** write a 3-line journal entry — what worked, what fought back, what's next
- **When stuck > 15 min on borrow checker:** clone and move on; come back later

## Red flags to watch for (and the fix)

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Compiler keeps saying "value moved here" | Passing owned values when you meant to borrow | Add `&` to the param |
| "cannot borrow as mutable, already borrowed" | Holding two refs at once | Scope the first borrow narrower (`{ ... }`) |
| Lifetime annotations multiplying everywhere | Storing references in structs | Store owned `String` instead of `&str` |
| Tempted to learn async/tokio | Scope creep | Don't. You don't need it. |
| Tempted to write a macro | Over-engineering | You're 4 weeks in. Don't. |
