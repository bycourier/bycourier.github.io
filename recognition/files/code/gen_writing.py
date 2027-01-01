"""Builds the four writing forms in the visible folder and the hidden writer assignment."""
import json
import pathlib
import random

SEED = 20261224
HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
VISIBLE = HIDDEN / 'visible'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']

RULES = """# Writing tasks

Rules for this task:

- You have now read this file. The only other thing to do is to write your answer file (its path is in the message that sent you here). Do not read, list or search for any other file, do not look anything up, and do not use any other tool: no reminders, tasks, messages or web pages.
- Below are eight short writing tasks. For each one, write one passage of 110 to 140 words in English: a single paragraph of plain prose, with no title, no heading, no list, no line breaks inside it and no formatting marks.
- Write each passage as you naturally would for a general reader. There is no right answer.

## Tasks

"""

FOOT = """
## How to answer

Plain text. Put one line at the top giving the model you are, exactly as your own instructions name it. Then one line per task: the task's code, a tab character, then your passage, all on that one line. Like this (with a real tab where it says <TAB>):

```
model<TAB>the model you are
T01<TAB>Your passage for the first task, on one line.
T02<TAB>Your passage for the second task, on one line.
```

Use the codes exactly as they are printed above. When the file is written, reply with the single word: done
"""


# Deals the tasks, sorted by kind and then number, round the four blocks so each block mixes kinds.
def assign_blocks(prompts):
    order = sorted(prompts, key=lambda p: (p['kind'], p['id']))
    return {p['id']: i % 4 + 1 for i, p in enumerate(order)}


# Writes the four forms t/1.md to t/4.md and the shuffled writer numbers to writers.json.
def main():
    prompts = json.loads((HIDDEN / 'prompts.json').read_text(encoding='utf-8'))
    blocks = assign_blocks(prompts)
    (HIDDEN / 'blocks.json').write_text(json.dumps(blocks, indent=1), encoding='utf-8')
    for b in range(1, 5):
        lines = [f"**T{p['id']:02d}.** {p['task']}\n" for p in prompts if blocks[p['id']] == b]
        assert len(lines) == 8
        (VISIBLE / 't' / f'{b}.md').write_text(RULES + '\n'.join(lines) + FOOT, encoding='utf-8')
    cells = [(m, b) for m in MODELS for b in range(1, 5)]
    random.Random(SEED).shuffle(cells)
    writers = [{'n': f'{i + 1:02d}', 'model': m, 'block': b} for i, (m, b) in enumerate(cells)]
    (HIDDEN / 'writers.json').write_text(json.dumps(writers, indent=1), encoding='utf-8')
    for w in writers:
        print(w['n'], w['model'], w['block'])


main()
