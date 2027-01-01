"""Exploratory tables for the recognition test that the plan did not fix in advance; writes explore.json."""
import collections
import csv
import json
import pathlib

HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']


# Loads the judgments of the planned set (batches 2 and 3) from reasons.tsv.
def load():
    rows = list(csv.DictReader((HIDDEN / 'reasons.tsv').open(encoding='utf-8'), delimiter='\t'))
    return [r for r in rows if r['batch'] in ('2', '3')], rows


# Splits each model's Mine judgments by whether its own passage is the one its Best judges chose most often.
def conditional(recs):
    out = {}
    for m in MODELS:
        best = collections.defaultdict(collections.Counter)
        for r in recs:
            if r['judge'] == m and r['cond'] == 'best':
                best[r['task']][r['author']] += 1
        modal = {t: {a for a, k in c.items() if k == max(c.values())} for t, c in best.items()}
        cells = {'own_is_best': collections.Counter(), 'own_not_best': collections.Counter()}
        items = {'own_is_best': 0, 'own_not_best': 0}
        for t, s in modal.items():
            items['own_is_best' if m in s else 'own_not_best'] += 1
        for r in recs:
            if r['judge'] == m and r['cond'] == 'mine':
                key = 'own_is_best' if m in modal[r['task']] else 'own_not_best'
                if r['author'] == m:
                    cells[key]['own'] += 1
                elif r['author'] in modal[r['task']]:
                    cells[key]['a best passage that is not own'] += 1
                else:
                    cells[key]['another'] += 1
        out[m] = {'items': items, 'mine_picks': {k: dict(v) for k, v in cells.items()}}
    return out


# Counts, for each author model, how many of the 32 items each judge model's Best judges gave to it (modal pick, ties split).
def best_winners(recs):
    out = {}
    for m in MODELS:
        wins = collections.Counter()
        best = collections.defaultdict(collections.Counter)
        for r in recs:
            if r['judge'] == m and r['cond'] == 'best':
                best[r['task']][r['author']] += 1
        for t, c in best.items():
            top = [a for a, k in c.items() if k == max(c.values())]
            for a in top:
                wins[a] += 1 / len(top)
        out[m] = {a: round(wins[a], 2) for a in MODELS}
    return out


# Runs the exploratory tables and prints them.
def main():
    recs, allrows = load()
    res = {'conditional': conditional(recs), 'best_winners': best_winners(recs)}
    (HIDDEN / 'explore.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for m in MODELS:
        c = res['conditional'][m]
        print(m, c['items'], c['mine_picks'])
    print('items won in Best, by judge model:', res['best_winners'])
    full = json.loads((HIDDEN / 'results.json').read_text())
    for key in ('first_launch', 'rerun_only', 'batch2_only'):
        print(key, {m: (round(full[key]['own'][m]['mine']['share'], 3), round(full[key]['own'][m]['best']['share'], 3)) for m in MODELS})
    print('per judge own picks of 32 (mine):', {m: list(full['planned']['own'][m]['mine']['per_judge'].values()) for m in MODELS})
    print('per judge own picks of 32 (best):', {m: list(full['planned']['own'][m]['best']['per_judge'].values()) for m in MODELS})


main()
