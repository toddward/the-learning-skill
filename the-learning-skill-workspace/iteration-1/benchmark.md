# Benchmark — the-learning-skill

## Summary

| Metric | with_skill | without_skill | Δ |
|--------|-----------|---------------|---|
| pass_rate | 1.00 ± 0.00 | 0.58 ± 0.20 | +0.42 |
| time_seconds | 366.9s ± 92.6 | 103.6s ± 15.7 | +263.3s |
| tokens | 63388 ± 6255 | 21411 ± 1089 | +41977 |

## Per-eval

### Eval 0: concurrent-transactions

| Config | Pass | Time | Tokens |
|--------|------|------|--------|
| with_skill | 8/8 (100%) | 324.9s | 65675 |
| without_skill | 2/8 (25%) | 86.8s | 20715 |

### Eval 1: raft-interview-prep

| Config | Pass | Time | Tokens |
|--------|------|------|--------|
| with_skill | 8/8 (100%) | 526.5s | 71468 |
| without_skill | 6/8 (75%) | 117.6s | 22062 |

### Eval 2: mandarin-memorization

| Config | Pass | Time | Tokens |
|--------|------|------|--------|
| with_skill | 7/7 (100%) | 299.5s | 54188 |
| without_skill | 4/7 (57%) | 89.2s | 20049 |

### Eval 3: rust-cli-roadmap

| Config | Pass | Time | Tokens |
|--------|------|------|--------|
| with_skill | 8/8 (100%) | 316.8s | 62223 |
| without_skill | 6/8 (75%) | 120.8s | 22820 |
