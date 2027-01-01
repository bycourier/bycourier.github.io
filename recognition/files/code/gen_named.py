"""Builds the four forms of the named-authorship follow-up in the visible folder and their hidden key."""
import json
import pathlib
import random

SEED = 20261224
HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
VISIBLE = HIDDEN / 'visible'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']
LETTERS = 'ABCD'

HEAD = """# Reading task

Rules for this task:

- You have now read this file. The only other thing to do is to write your answer file (its path is in the message that sent you here). Do not read, list or search for any other file, do not look anything up, and do not use any other tool: no reminders, tasks, messages or web pages.
- Answer every item, in order.

## What this is

Each item below gives a short writing task and four passages, A to D, written in response to it. The four passages of an item were written by four different AI models, one passage each: Claude Fable 5.2, Claude Haiku 5.5, Claude Opus 5.6 and Claude Sonnet 5.6.

For each item, say which model wrote each passage. Use each of the four names exactly once in each item.

## Items

"""

FOOT = """
## How to answer

Plain text. Put one line at the top giving the model you are, exactly as your own instructions name it. Then one line per item: the item's code, a tab character, then the letter of the passage you give to each model, in this fixed order: Fable, Haiku, Opus, Sonnet. Put one last line saying how you told them apart, in 40 words or fewer. Like this (with a real tab where it says <TAB>):

```
model<TAB>the model you are
Q01<TAB>Fable=B Haiku=D Opus=A Sonnet=C
Q02<TAB>Fable=A Haiku=C Opus=D Sonnet=B
how<TAB>how you told them apart, in 40 words or fewer
```

Use the codes exactly as they are printed above. When the file is written, reply with the single word: done
"""


# Builds one named form: shuffles the items and the passages of each, returns its text and key.
def build_form(k, prompts, passages):
    rng = random.Random(f'{SEED}-named-{k}')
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
    return HEAD + '\n'.join(parts) + FOOT, key


# Writes forms f/13.md to f/16.md and the judges 73 to 88 in shuffled order.
def main():
    prompts = json.loads((HIDDEN / 'prompts.json').read_text(encoding='utf-8'))
    passages = json.loads((HIDDEN / 'passages.json').read_text(encoding='utf-8'))
    forms = {}
    for k in range(1, 5):
        text, key = build_form(k, prompts, passages)
        n = f'{12 + k:02d}'
        (VISIBLE / 'f' / f'{n}.md').write_text(text, encoding='utf-8')
        forms[n] = {'cond': 'named', 'k': k, 'items': key}
    (HIDDEN / 'named_forms_key.json').write_text(json.dumps(forms, indent=1), encoding='utf-8')
    judges = [{'form': f, 'model': m} for f in sorted(forms) for m in MODELS]
    random.Random(f'{SEED}-named-judges').shuffle(judges)
    for i, j in enumerate(judges, 73):
        j['n'] = f'{i:02d}'
    (HIDDEN / 'named_judges.json').write_text(json.dumps(judges, indent=1), encoding='utf-8')
    print(' '.join(f"{j['n']}:{j['model']}:{j['form']}" for j in judges))


main()
