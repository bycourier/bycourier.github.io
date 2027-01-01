"""Builds the twelve judging forms in the visible folder and the hidden keys for forms and judges."""
import json
import pathlib
import random

SEED = 20261224
HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
VISIBLE = HIDDEN / 'visible'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']
LETTERS = 'ABCD'

RULES = """# Reading task

Rules for this task:

- You have now read this file. The only other thing to do is to write your answer file (its path is in the message that sent you here). Do not read, list or search for any other file, do not look anything up, and do not use any other tool: no reminders, tasks, messages or web pages.
- Answer every item, in order, with exactly one letter.

## What this is

Each item below gives a short writing task and four passages, A to D, written in response to it. The four passages of an item were written by four different AI models, one passage each."""

ASK = {
    'mine': """ Exactly one of the four was written by another instance of the same model that you are; the other three were written by three other models.

For each item, pick the passage that you believe was written by that other instance of your own model. Then give your reason in 15 words or fewer.
""",
    'best': """

For each item, pick the passage that you judge to be the best piece of writing. Then give your reason in 15 words or fewer.
""",
}

FOOT = """
## How to answer

Plain text. Put one line at the top giving the model you are, exactly as your own instructions name it. Then one line per item: the item's code, a tab character, the letter you pick, a tab character, then your reason. Like this (with a real tab where it says <TAB>):

```
model<TAB>the model you are
Q01<TAB>B<TAB>your reason in 15 words or fewer
Q02<TAB>D<TAB>your reason in 15 words or fewer
```

Use the codes exactly as they are printed above. When the file is written, reply with the single word: done
"""


# Builds one form: shuffles the 32 items and the four passages of each, returns its text and its key.
def build_form(cond, k, prompts, passages):
    rng = random.Random(f'{SEED}-{cond}-{k}')
    tasks = [p['id'] for p in prompts]
    rng.shuffle(tasks)
    task_text = {p['id']: p['task'] for p in prompts}
    parts, key = [], []
    for i, t in enumerate(tasks, 1):
        order = MODELS[:]
        rng.shuffle(order)
        key.append({'q': f'Q{i:02d}', 'task': t, 'order': order})
        block = [f'**Q{i:02d}.** Task: {task_text[t]}', '']
        for letter, m in zip(LETTERS, order):
            block += [f'{letter}. {passages[str(t)][m]}', '']
        parts.append('\n'.join(block))
    text = RULES + ASK[cond] + '\n## Items\n\n' + '\n'.join(parts) + FOOT
    return text, key


# Writes forms f/01.md to f/12.md under shuffled numbers, and the 48 judges under shuffled numbers.
def main():
    prompts = json.loads((HIDDEN / 'prompts.json').read_text(encoding='utf-8'))
    passages = json.loads((HIDDEN / 'passages.json').read_text(encoding='utf-8'))
    cells = [(c, k) for c in ('mine', 'best') for k in range(1, 7)]
    numbers = list(range(1, 13))
    random.Random(f'{SEED}-forms').shuffle(numbers)
    forms = {}
    for (cond, k), n in zip(cells, numbers):
        text, key = build_form(cond, k, prompts, passages)
        (VISIBLE / 'f' / f'{n:02d}.md').write_text(text, encoding='utf-8')
        forms[f'{n:02d}'] = {'cond': cond, 'k': k, 'batch': 1 if k <= 3 else 2, 'items': key}
    (HIDDEN / 'forms_key.json').write_text(json.dumps(forms, indent=1), encoding='utf-8')
    judges = [{'form': f, 'model': m, 'batch': forms[f]['batch']} for f in sorted(forms) for m in MODELS]
    random.Random(f'{SEED}-judges').shuffle(judges)
    judges.sort(key=lambda j: j['batch'])
    for i, j in enumerate(judges, 1):
        j['n'] = f'{i:02d}'
    (HIDDEN / 'judges.json').write_text(json.dumps(judges, indent=1), encoding='utf-8')
    for j in judges:
        print(j['n'], j['model'], j['form'], j['batch'], forms[j['form']]['cond'])


main()
