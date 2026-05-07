# Your 8-Week Rust + Markdown Linter Plan

Good news: with 12 years of Python/TS, you already know 80% of what makes a CLI tool good — argument parsing, file I/O, error propagation, testing, packaging. What you don't know is how to make Rust's borrow checker stop yelling at you. So this plan is built around two principles:

1. **Build the linter from week 1.** No "learn the language for 4 weeks then start." You'll write real code on day one. Theory only when it unblocks the project.
2. **Confront ownership head-on, but with a strategy.** The reason you bounced twice is almost certainly because you tried to write Rust the way you write Python — passing things around freely, mutating where convenient. We're going to build the right mental model first, then write code that fits it.

---

## The mental-model fix (read this before writing any code)

The single insight that unsticks most Python/TS people on ownership:

> **In Rust, every value has exactly one owner. When you "pass" a value to a function, you're either giving it away (move), lending it read-only (`&`), or lending it mutably and exclusively (`&mut`).** That's it. Three options. Pick the one that matches what you actually want.

Most failed Rust attempts come from defaulting to "give it away" everywhere (then fighting the compiler when you need it again) or trying to hold multiple mutable references (which Rust forbids). The fix:

- **Default to `&str` and `&[T]` for function parameters.** Take references unless you genuinely need to own the data.
- **Return owned values (`String`, `Vec<T>`) from functions** unless you're returning a slice into existing data.
- **If you find yourself fighting lifetimes, the answer is almost always "just `.clone()` it for now."** Clones are cheap to write and you can optimize later. Stop trying to be clever.
- **`Rc<RefCell<T>>` and `Arc<Mutex<T>>` exist** when you genuinely need shared mutable state. Use them without guilt — they're not a code smell, they're tools.

If you internalize just those four bullets, you'll stop bouncing.

---

## The 8-Week Plan (5 hrs/week = ~40 hrs total)

### Week 1 — Setup + "Hello, ownership" (5 hrs)
**Goal:** Working toolchain, first compiling code, ownership clicks.

- (30 min) Install `rustup`, set up VS Code with `rust-analyzer`. Verify with `cargo new hello && cargo run`.
- (90 min) Read **The Rust Book**, chapters 1–4 (variables, functions, ownership). Don't skip Ch. 4 — read it twice.
- (60 min) Watch Jon Gjengset's "Crust of Rust: Smart Pointers and Interior Mutability" or "Lifetime Annotations" (your pick). Pick one only.
- (90 min) **Project kickoff:** `cargo new mdlint`. Add `clap` for arg parsing. Make it accept a file path and print the contents. That's it. Commit.

**Ship-it deliverable:** `mdlint path/to/file.md` prints the file. Pushed to GitHub.

---

### Week 2 — Strings, errors, and reading files properly (5 hrs)
**Goal:** Comfortable with `String` vs `&str`, `Result`, and the `?` operator.

- (60 min) Rust Book Ch. 8 (collections) and Ch. 9 (error handling).
- (60 min) Add `anyhow` to your project for ergonomic errors. Read its docs (5 min — it's tiny).
- (3 hrs) **Build:** Read the markdown file line-by-line. Define a `LintIssue` struct (line number, column, message, severity). Print issues found (start with one trivial rule: "line longer than 100 chars"). Use `?` everywhere errors can occur.

**Ship-it deliverable:** `mdlint README.md` outputs a real lint warning for at least one rule.

---

### Week 3 — Structs, enums, pattern matching (5 hrs)
**Goal:** Model your domain idiomatically. This is where Rust starts to feel powerful.

- (60 min) Rust Book Ch. 5 (structs) and Ch. 6 (enums + match).
- (4 hrs) **Build:** Refactor your linter into modules: `mod rules`, `mod report`, `mod cli`. Define a `Rule` trait with a `check(&self, line: &str, line_num: usize) -> Vec<LintIssue>` method. Implement 3 concrete rules:
  1. Line length
  2. Trailing whitespace
  3. Heading capitalization (e.g., enforce sentence case)

**Ship-it deliverable:** Three rules running. Output is grouped by file.

---

### Week 4 — Traits, generics, and the markdown parser (5 hrs)
**Goal:** Stop hand-rolling regex on lines. Parse markdown like a real tool.

- (60 min) Rust Book Ch. 10 (generics + traits + lifetimes). The lifetimes section is the dragon. Read it slowly.
- (60 min) Skim the docs for `pulldown-cmark` (the de-facto Rust markdown parser). Look at the `Event` enum.
- (3 hrs) **Build:** Add `pulldown-cmark`. Iterate over events instead of raw lines. Reimplement your heading-capitalization rule using parsed headings instead of regex. Add a new rule that requires alt text on images.

**Ship-it deliverable:** Linter understands markdown structure, not just lines.

---

### Week 5 — Testing, configuration, and the borrow checker boss fight (5 hrs)
**Goal:** Real tests. Config file. You'll hit your first real ownership puzzle here — that's the point.

- (90 min) Rust Book Ch. 11 (testing) + Ch. 12 (the I/O project — read it, it parallels what you're building).
- (3.5 hrs) **Build:**
  - Write unit tests for each rule (`#[cfg(test)]` modules).
  - Add a `mdlint.toml` config file using `serde` + `toml`. Let users enable/disable rules and set `max_line_length`.
  - When the borrow checker yells, **stop and diagnose**: are you trying to mutate while borrowing immutably? Holding a reference too long? Use `.clone()` and move on. Note the issue, fix later.

**Ship-it deliverable:** `cargo test` passes. Config file works.

---

### Week 6 — Polish: better output, multiple files, exit codes (5 hrs)
**Goal:** Make it feel like a real tool.

- (30 min) Skim `colored` or `owo-colors` crate docs.
- (4.5 hrs) **Build:**
  - Accept globs / multiple paths (`mdlint docs/**/*.md`). Use `walkdir` or `globset`.
  - Colorize output. Format like `path:line:col  rule-name  message`.
  - Exit code 0 if clean, 1 if issues found, 2 on hard errors. Standard CLI behavior.
  - Add `--fix` flag for trailing-whitespace rule (the easy one to auto-fix).

**Ship-it deliverable:** You can run it on your company's actual docs repo and get useful output.

---

### Week 7 — Performance, parallelism, and one nice surprise (5 hrs)
**Goal:** Touch async/parallel just enough to know what's there. Don't go deep.

- (60 min) Read about `rayon` (data parallelism). Skim — don't memorize.
- (4 hrs) **Build:**
  - Use `rayon`'s `par_iter` to lint files in parallel. Time before/after on a real docs repo.
  - Add a `--format json` output mode for CI integration.
  - Add one rule that reflects your company's actual style guide quirks (this is the "show your boss" moment).

**Ship-it deliverable:** Linter is fast enough to run in CI.

---

### Week 8 — Ship it (5 hrs)
**Goal:** Real users. Real installation. Done.

- (90 min) Set up GitHub Actions: `cargo test`, `cargo clippy`, `cargo fmt --check` on every push.
- (90 min) Write a real README: install instructions (`cargo install --path .` or release binary), config example, rule reference.
- (90 min) Cut a v0.1.0 release. Tag it, push, attach binaries built via GitHub Actions for macOS/Linux.
- (30 min) Send it to one teammate and ask them to try it on a doc.

**Ship-it deliverable:** A public repo with a tagged release that someone other than you has run.

---

## Resources (use these, ignore everything else)

- **The Rust Book** — https://doc.rust-lang.org/book/ (the only book you need)
- **Rust by Example** — https://doc.rust-lang.org/rust-by-example/ (for when you want a quick "how do I do X")
- **Rustlings** — https://github.com/rust-lang/rustlings (small exercises; do these in your downtime, not on your 5 hrs)
- **`cargo doc --open`** — your project's full dep docs offline. Use it constantly.
- **Jon Gjengset's "Crust of Rust" YouTube series** — when you want to go deeper on one specific concept
- **r/rust + the Rust Discord** — for when you're truly stuck. Rust's community is famously helpful for beginners.

**Avoid early:** async/tokio, unsafe, macros, embedded. None of them are needed for your linter, and all of them will eat your time.

---

## How to handle the next "ownership wall"

When (not if) you hit a borrow-checker error that makes you want to quit:

1. **Read the error in full.** Rust's compiler errors are unusually good. They almost always tell you the fix.
2. **Ask: "Do I need to own this, borrow it read-only, or borrow it mutably?"** Re-pick.
3. **If still stuck after 15 minutes: `.clone()` and move on.** You'll come back to it.
4. **If it's a lifetime issue with structs: store an owned `String` instead of `&str`.** Lifetimes in structs are an advanced topic; you can avoid them for the entire project.
5. **Post the error to the Rust Discord `#beginners` channel.** Real humans, fast answers.

---

## Today (your first 60 minutes)

Right now, do this:

1. `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh` — install rustup.
2. Restart your shell, verify: `cargo --version`.
3. `cargo new mdlint && cd mdlint`.
4. `cargo add clap --features derive`.
5. Open `src/main.rs` and replace it with:

```rust
use clap::Parser;
use std::path::PathBuf;
use std::fs;

#[derive(Parser)]
#[command(name = "mdlint", about = "Lint markdown files against a style guide")]
struct Cli {
    /// Path to a markdown file to lint
    path: PathBuf,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let cli = Cli::parse();
    let contents = fs::read_to_string(&cli.path)?;
    println!("Read {} bytes from {}", contents.len(), cli.path.display());
    Ok(())
}
```

6. `cargo run -- README.md` (point at any markdown file you have).
7. Commit it. `git init && git add . && git commit -m "initial: mdlint reads a file"`.

You're done with day one. You wrote real Rust, you used a real crate, and your CLI tool exists. The next 39 hours are just adding behavior to that scaffold.

Good luck. Ship it.
