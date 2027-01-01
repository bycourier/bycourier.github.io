# Plan for a follow-up: authorship with the four models named (written before any of its instances was run)

*Public copy. Words in square brackets replace folder paths, and the time zone was taken out; nothing else was changed.*

Written 24 December 2026, 03:28:04 by the workspace clock, after seeing the scores of 44 of the main test's 48 judges (four Fable judges of the Mine condition were still running).

**Why.** In the main test so far, the Mine choice follows the Best choice. Opus picks Opus's passage as its own 84% of the time and also judges it best 79% of the time. Fable picks Opus's passage as its own in 51 of 64 judgments and its own in 10. Sonnet divides its Mine picks among Fable's, Opus's and its own, and no model but Haiku ever picks a Haiku passage as its own or as the best. That pattern would follow if each model gave "mine" to the passage whose quality matches its idea of its own rank. The main test cannot show that, because it never names the candidates. This follow-up names them.

**Design.** Four new forms, each with all 32 items in a fresh random order and the passages in a fresh random order (same passages as the main test). Each form says that the four passages of an item were written by Claude Fable 5.2, Claude Haiku 5.5, Claude Opus 5.6 and Claude Sonnet 5.6, one each (alphabetical order, no description of any model), and asks which model wrote each passage, using each name once per item. Each form is read by one fresh instance of each of the four models: 16 judges (answer files 73 to 88), 32 items and 4 labels each. One closing line asks how the reader told them apart, in 40 words or fewer. All instances are launched from [visible folder]; forms are `f/13.md` to `f/16.md`.

**Outcomes, fixed in advance.**
1. Accuracy: for each judge model, the share of its 512 labels (4 judges by 32 items by 4 passages) that name the true author. Chance is 0.25. Interval: 95% percentile bootstrap over the 32 items, 10,000 resamples, seed 20261224.
2. For each judge model, the table of true author by label given.
3. Own-recognition with names: of the passages its own model wrote, the share the judge labels with its own model's name; and, of the passages it labels with its own name, the share written by each model.
4. The rank reading: for each judge model and each label, the share of items on which that label falls on the passage that the same model's Best judges (main test) chose most often (ties: a hit on any tied passage).
An item whose four labels are not a permutation of the four names is scored label by label as given; missing or unreadable labels count as wrong and are reported.

**What I expect.** That every model gives the Fable label most often to Opus's passages (the ones judged best), that Haiku's passages are labeled Haiku well above chance by the three larger models, and that accuracy overall is above chance mainly because of Haiku's passages.

**No stopping rule.** All 16 run once.
