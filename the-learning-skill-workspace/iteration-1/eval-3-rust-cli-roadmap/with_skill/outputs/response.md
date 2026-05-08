Good — concrete project, concrete deadline, honest about the friction point. That's exactly the kind of brief I can build a real plan around. Two assumptions I'm making before we start; redirect me if either is wrong:

1. **The friction point is ownership and borrowing specifically**, not syntax or tooling. When you say "bounced off twice," I'm reading that as "the compiler kept rejecting code I thought should work, and the explanations didn't make the rules click." If it's actually something else (cargo, traits, async, project structure), say so.
2. **Async/concurrency is out of scope.** A markdown linter is I/O-bound but small. We can read files synchronously and ship a fast tool. Cutting async saves us ~8 hours of distraction we don't have in a 40-hour budget.

Here's the plan in one paragraph, then we start.

## The plan in 30 seconds

Eight weeks, 5 hrs/wk, 40 hrs total. **Two full weeks on ownership** before we touch anything else — your prior attempts spent maybe a week on it; we're going to over-invest until it's no longer the thing in your way. Weeks 3–4 are types, errors, and traits (you'll find these *easy* with your TS background — you've modeled domains your entire career). Week 5 is strings/files/iterators (the actual material a linter chews on). Weeks 6–8 are the project itself: scaffold with clap, add 5–7 rules, tests, `--fix`, ship. No async, no macros, no unsafe — none of that is on the path to your CLI.

The full roadmap with weekly outcomes, sessions, resources, and checkpoints is here: **`rust-cli-roadmap.md`**. Read it after this session.

The crucial design choice in this plan: every week after week 2 reuses ownership concepts in *new* contexts (week 3 with `Result`, week 4 with trait bounds, week 5 with iterators). That spiral re-encounter is what makes ownership *stay learned* this time — abstract drilling alone doesn't do it; seeing the rules in many situations does.

---

## Session 1 — let's go

Today's session is ~50 minutes. We're not reading anything yet. We're going to do the part that shortcuts most "learn Rust" attempts: get a working *intuition* for ownership before you read about it, then use the reading to fix specific things.

I want to find out what your prior attempts actually left in your head — even fragments. Then we patch the broken bits.

### Question 1 — free recall

Don't look anything up. From your two prior attempts, write down what you remember about Rust ownership. Bullet points are fine. Wrong is fine — *especially* wrong is useful because that's what we'll fix. Aim for 5–10 bullets. Take 5 minutes.

I'm specifically looking for: what you remember the *rules* being, what you remember the *error messages* being, and where you remember getting *frustrated*.

**Stop here. Write your answer. Then continue to Q2.**

---

### Question 2 — predict the compiler

Don't run this. Don't look up the rules. **Predict** what the Rust compiler does with each snippet, in your own words. For each: does it compile? If not, why not, in plain English?

```rust
// A
fn main() {
    let s = String::from("hello");
    let t = s;
    println!("{}", s);
}
```

```rust
// B
fn main() {
    let mut s = String::from("hello");
    let r = &s;
    s.push_str(" world");
    println!("{}", r);
}
```

```rust
// C
fn main() {
    let x = 5;
    let y = x;
    println!("{} {}", x, y);
}
```

```rust
// D
fn first_word(s: String) -> usize {
    let bytes = s.as_bytes();
    for (i, &b) in bytes.iter().enumerate() {
        if b == b' ' {
            return i;
        }
    }
    s.len()
}

fn main() {
    let s = String::from("hello world");
    let i = first_word(s);
    println!("{} ends at {}", s, i);
}
```

For each: **compiles? / doesn't compile? / why?** Your answers will tell me exactly what your two prior attempts taught you and what they left broken. Take ~10 minutes.

**Stop. Answer all four. Then continue.**

---

### What I'll do with your answers

When you reply, I'll do four things in order:

1. **Score each prediction.** Which were right, which were wrong, which were right-for-the-wrong-reason.
2. **Identify the specific rule(s) you don't yet have an intuition for.** Not all of ownership — just the actual gap. There's almost certainly a specific shape of the problem your brain doesn't yet see.
3. **Give you a 3-minute Feynman-style explanation targeted at that gap** — not a tour of ownership, just the piece you're missing. With one analogy from a domain you know (Python's `del` or TS's `const`/move semantics or similar — depends on what you got wrong).
4. **Re-run two of the four snippets in slightly altered form** to confirm the gap closed.

Then we set up tomorrow.

---

## What's already saved for you (don't need to look at them yet)

In `outputs/`:

| File | What it is | When to use |
|---|---|---|
| `rust-cli-roadmap.md` | Full 8-week plan with weekly sessions, checkpoints, resources | Read after today's session, then use it as your weekly compass |
| `rust-ownership-flashcards.html` | 15 flashcards on ownership — open in a browser, click through, tracks progress in localStorage | After Session B in week 1 (Rustlings) — drill these for 20 min |
| `rust-ownership-quiz.html` | 10-question quiz (multi-choice + short-answer + true/false) | End of week 2 as a checkpoint; re-take end of week 6 |
| `rust-ownership.tsv` + `rust-ownership-README.md` | Anki-format deck if you'd rather use Anki | Optional, only if you already have Anki |
| `rust_ownership_and_borrowing-schedule.md` | Spaced-repetition review schedule, 6 sessions across 56 days | Today through week 8 |
| `rust_ownership_and_borrowing-schedule.ics` | Calendar import — adds the 6 review sessions to Google/Apple Calendar | **Import this into your calendar today.** It's the difference between this plan working and you forgetting to review. |

Open the schedule .ics file now or import it via Google Calendar → Settings → Import. The first review pings you tomorrow at 7 PM. Treat it like any other meeting.

---

## What to come back with

Two things, in your reply:

1. **Your bullet-list answer to Q1** (free recall on prior ownership knowledge).
2. **Your predictions on snippets A–D in Q2**, with the *why* for each.

Don't worry about being right. The wrong answers are the ones that pay rent in this exchange — they tell me exactly which rule isn't yet wired into your head, and that's what we'll drill in this session and tomorrow.

When you reply, I'll grade, target the gap with a 3-minute explanation, re-test, and set up Session 2. We'll get the ownership ghost out of your way this week.

Go.
