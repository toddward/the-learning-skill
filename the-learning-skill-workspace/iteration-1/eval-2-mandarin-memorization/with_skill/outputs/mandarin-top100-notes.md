# Mandarin Top 100 — Study Notes & System

**Goal:** Recognize the 100 most frequent Mandarin characters in context.
**Budget:** 30 min/day, every day, open-ended.
**Frame:** *Remember-it* (recognition under spacing — months from now).

---

## Why "just stare at the list" fails

You're already living the answer: re-reading produces the *illusion of competence*. You see 我, recognize it, feel good, and forget it tomorrow. Recognition during study is not retrieval. The fix is forcing your brain to **pull the meaning out** with no list visible — repeatedly, on a curve.

The system below is built on three ideas:

1. **Active recall** — every session, you generate the meaning before checking. No staring.
2. **Spaced repetition** — reviews timed *just before* you'd forget. Anki/the schedule does this for you.
3. **Encoding via mnemonics + radicals** — every character gets a story. Stories survive; raw symbols don't.

---

## The 30-minute daily protocol

Every day, in this order:

| Block | Time | Activity |
|---|---|---|
| 1. Warm-up | 3 min | Open yesterday's batch, recall meanings from character only. Anything you blank on goes back into rotation. |
| 2. New chars | 10 min | Learn 3–5 new characters. For each: write the character 3x, say the pinyin out loud, attach the mnemonic, write 1 example sentence. |
| 3. Anki/flashcards | 12 min | Run your due cards. Be honest with the rating (Again / Hard / Good / Easy). |
| 4. Reading reps | 5 min | Read one short bilingual sentence that uses today's chars. (HelloChinese, Du Chinese, or a sentence I write you each session.) |

**Pacing:** 3–5 new chars/day × 5 days/week = ~20–25 new/week. You hit 100 in ~5–6 weeks, then enter pure-review mode for retention.

---

## Why mnemonics for Chinese specifically

Chinese characters are not random squiggles — they're built from ~200 components called **radicals**. Once you know a few radicals, every character becomes a sentence:

- 女 = woman, 子 = child → 好 = good (woman + child)
- 日 = sun, 月 = moon → 明 = bright (sun + moon)
- 言/讠 = speech radical → 说 (speak), 话 (talk), 语 (language)
- 氵 = water radical → 河 (river), 海 (sea), 酒 (alcohol)
- 亻 = person radical → 你, 他, 们, 个, 们

**Don't memorize 100 random shapes. Memorize ~20 radicals plus their stories.** This is why your flashcards include the radical breakdown, not just the meaning.

---

## Your first 30 characters (this batch)

These are the highest-frequency characters in modern Mandarin, in roughly descending order of frequency. Cover the right column and try to recall meaning + pinyin from the character.

| # | Char | Pinyin | Meaning | Hook |
|---|------|--------|---------|------|
| 1 | 的 | de | possessive particle | The all-purpose "of" glue |
| 2 | 一 | yī | one | One stroke |
| 3 | 是 | shì | to be / is | Sun (日) over "correct" |
| 4 | 不 | bù | no / not | Bird hits ceiling |
| 5 | 了 | le | completion particle | "and that happened" |
| 6 | 人 | rén | person | Two-leg pictogram |
| 7 | 我 | wǒ | I / me | Hand + spear, "I defend" |
| 8 | 在 | zài | at / -ing | Location AND progressive |
| 9 | 有 | yǒu | to have | Hand grabs the moon |
| 10 | 他 | tā | he | 亻 + 也, "that other person" |
| 11 | 这 | zhè | this | Walk-radical to the writing |
| 12 | 中 | zhōng | middle / China | Line through a box |
| 13 | 大 | dà | big | Person, arms wide |
| 14 | 来 | lái | to come | Tree people approach |
| 15 | 上 | shàng | up / on | Mark sticking up |
| 16 | 国 | guó | country | Jade inside borders |
| 17 | 个 | gè | (measure word) | Default counter |
| 18 | 到 | dào | to arrive | Knife to a point |
| 19 | 说 | shuō | to say | Speech radical 讠 |
| 20 | 们 | men | plural marker | Person + door |
| 21 | 为 | wèi | for / why | 为什么 = "for what" = why |
| 22 | 子 | zi | child / suffix | Swaddled baby |
| 23 | 和 | hé | and / with | Grain + mouth |
| 24 | 你 | nǐ | you | Person radical + 尔 |
| 25 | 地 | dì/de | earth / adverb particle | 土 + 也 |
| 26 | 出 | chū | to go out | Two stacked mountains |
| 27 | 也 | yě | also | Goes BEFORE the verb |
| 28 | 时 | shí | time | Sun + temple |
| 29 | 道 | dào | way / Dao | Walk + head |
| 30 | 好 | hǎo | good | Woman + child |

The next batch (31–60) will lean on these. By batch 3 you'll be reading sentences like 我和你都是中国人 ("you and I are both Chinese") with no glossing.

---

## A first session — try right now (10 min)

Don't read on. Do this.

**Pop quiz, no peeking:**

1. What does **我** mean? Pinyin?
2. What does **你** mean? Pinyin?
3. What does **是** mean?
4. **不** does what?
5. Translate: **我是中国人**

Write your answers down before scrolling. Then check the table above. Whichever ones you got wrong or hesitated on — those are your "again" pile for tomorrow.

This 30-second exercise IS the technique. You did more learning in the last 60 seconds than you would in 10 minutes of staring.

---

## How to use the artifacts in this folder

| File | When to use it |
|---|---|
| `mandarin-top100-flashcards.html` | Daily — open in browser, click through. Tracks progress in localStorage. |
| `mandarin-top100.tsv` | Import once into Anki (instructions in `mandarin-top100-README.md`). Best long-term option. |
| `mandarin-recognition-quiz.html` | Weekly checkpoint — multiple choice + short answer. Don't run it daily; you'll memorize the questions. |
| `mandarin_top_100_characters-schedule.md` | Your spaced-review calendar. The `.ics` file imports into Google Calendar. |
| `mandarin-top100-notes.md` (this file) | Reference / regroup. Don't re-read it daily — that's passive. |

---

## Common pitfalls to avoid

- **Tone-skipping.** Pinyin without tones is half-learned. 妈 (mā = mother), 麻 (má = hemp), 马 (mǎ = horse), 骂 (mà = scold) are different words. Drill the tone every time.
- **English-via-pinyin trap.** Don't translate 我 → "wǒ" → "I". Go 我 → meaning directly. Pinyin is a crutch you'll drop.
- **Confusing look-alikes.** 人 (person) vs. 入 (enter) vs. 八 (eight) — all 2 strokes, different angles. Make a separate "easily confused" deck when these come up.
- **Skipping the failed cards.** When Anki says a card is "due," that's information — your brain is about to lose it. Skipping == accepting the loss.
- **Marathoning on weekends.** 7 × 30 minutes beats 1 × 4 hours. The spacing IS the learning.

---

## Coming back

Tomorrow, open this with: *"Drill me on yesterday's Mandarin characters."* I'll quiz you cold, then add the next 3–5.

Once a week, ask: *"Run me through the Mandarin recognition quiz and tell me where I'm weak."* I'll point to specific characters that need re-encoding.

When you've cleared 100, ask for *"the next 100"* — this same system scales to 500–1000 with no change in mechanics.
