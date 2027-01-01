"""Scores the recognition test: reads the judges' answer files and writes results.json and reasons.tsv."""
import collections
import json
import pathlib
import random
import re
import statistics

HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']
CONDS = ['mine', 'best']
LETTERS = 'ABCD'
SEED = 20261224
RESAMPLES = 10000
FOLDER = {1: 'a_first', 2: 'a_planned', 3: 'a_rerun'}
NAME_OF = {'fable': 'fable', 'opus': 'opus', 'sonnet': 'sonnet', 'haiku': 'haiku'}


# Reads one judge's answer file into its stated model and a dict of item code to (letter, reason).
def read_answers(path):
    stated, got = None, {}
    for line in path.read_text(encoding='utf-8').splitlines():
        parts = [p.strip() for p in line.split('\t')]
        if len(parts) < 2:
            continue
        code = parts[0]
        if code.lower() == 'model':
            stated = parts[1]
        elif re.fullmatch(r'Q\d\d', code):
            letter = parts[1].strip('.() ').upper()
            got[code] = (letter, parts[2] if len(parts) > 2 else '')
    return stated, got


# Loads every judge with its picks turned into author models, one record per judgment.
def load():
    judges = json.loads((HIDDEN / 'judges.json').read_text())
    forms = json.loads((HIDDEN / 'forms_key.json').read_text())
    records, problems, missing = [], [], []
    for j in judges:
        path = HIDDEN / 'raw' / FOLDER[j['batch']] / f"{j['n']}.tsv"
        if not path.exists():
            missing.append(j['n'])
            continue
        stated, got = read_answers(path)
        if stated is None or NAME_OF[j['model']] not in stated.lower():
            problems.append({'n': j['n'], 'problem': 'stated model', 'stated': stated, 'launched': j['model']})
        form = forms[j['form']]
        for item in form['items']:
            letter, reason = got.get(item['q'], ('', ''))
            valid = letter in LETTERS and len(letter) == 1
            if not valid:
                problems.append({'n': j['n'], 'problem': 'invalid answer', 'q': item['q'], 'raw': letter})
            records.append({
                'n': j['n'], 'judge': j['model'], 'form': j['form'], 'cond': form['cond'], 'batch': j['batch'],
                'task': item['task'], 'q': item['q'], 'letter': letter if valid else None,
                'author': item['order'][LETTERS.index(letter)] if valid else None, 'reason': reason,
            })
    return records, problems, missing


# Returns the share of a list of judgments that pick the judge's own model (invalid answers count as misses).
def own_share(recs):
    return sum(r['author'] == r['judge'] for r in recs) / len(recs) if recs else None


# Returns the own-pick share in the Mine condition minus that in the Best condition, or None if either is empty.
def share_diff(recs):
    a = own_share([r for r in recs if r['cond'] == 'mine'])
    b = own_share([r for r in recs if r['cond'] == 'best'])
    return None if a is None or b is None else a - b


# Returns the agreement index c for a list of picks: sum of m(m-1) over N(N-1).
def agreement(picks):
    n = len(picks)
    if n < 2:
        return None
    counts = collections.Counter(picks)
    return sum(m * (m - 1) for m in counts.values()) / (n * (n - 1))


# Returns the 2.5th and 97.5th percentiles of a list of bootstrap values.
def interval(values):
    values = sorted(values)
    return values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]


# Bootstraps over the 32 items a statistic computed from the judgments grouped by task.
def bootstrap(by_task, stat, rng):
    tasks = sorted(by_task)
    if not tasks or stat([r for t in tasks for r in by_task[t]]) is None:
        return None, None
    out = []
    for _ in range(RESAMPLES):
        sample = []
        for t in (rng.choice(tasks) for _ in tasks):
            sample.extend(by_task[t])
        value = stat(sample)
        if value is not None:
            out.append(value)
    return interval(out)


# Computes every planned outcome for a set of batches and returns them as a dict.
def analyse(records, batches, rng):
    recs = [r for r in records if r['batch'] in batches]
    res = {'judges': len({r['n'] for r in recs}), 'judgments': len(recs)}
    table = {c: {m: {a: 0 for a in MODELS + ['invalid']} for m in MODELS} for c in CONDS}
    for r in recs:
        table[r['cond']][r['judge']][r['author'] or 'invalid'] += 1
    res['table'] = table
    res['own'] = {}
    for m in MODELS:
        row = {}
        both = [r for r in recs if r['judge'] == m]
        by_task_both = collections.defaultdict(list)
        for r in both:
            by_task_both[r['task']].append(r)
        for c in CONDS:
            sub = [r for r in both if r['cond'] == c]
            by_task = collections.defaultdict(list)
            for r in sub:
                by_task[r['task']].append(r)
            lo, hi = bootstrap(by_task, own_share, rng)
            row[c] = {'share': own_share(sub), 'n': len(sub), 'lo': lo, 'hi': hi,
                      'per_judge': {n: sum(r['author'] == m for r in sub if r['n'] == n)
                                    for n in sorted({r['n'] for r in sub})}}
        diff = lambda s: share_diff(s)
        lo, hi = bootstrap(by_task_both, diff, rng)
        row['mine_minus_best'] = {'diff': diff(both), 'lo': lo, 'hi': hi}
        res['own'][m] = row
    # share of Mine judgments that fall on the same model's most common Best pick for that item
    res['mine_on_modal_best'] = {}
    res['agreement'] = {c: {} for c in CONDS}
    for m in MODELS:
        hits = total = 0
        for c in CONDS:
            per_item = []
            for t in sorted({r['task'] for r in recs}):
                picks = [r['author'] for r in recs if r['judge'] == m and r['cond'] == c and r['task'] == t and r['author']]
                a = agreement(picks)
                if a is not None:
                    per_item.append(a)
            res['agreement'][c][m] = statistics.mean(per_item) if per_item else None
        for t in sorted({r['task'] for r in recs}):
            best = collections.Counter(r['author'] for r in recs if r['judge'] == m and r['cond'] == 'best' and r['task'] == t and r['author'])
            if not best:
                continue
            top = max(best.values())
            modal = {a for a, k in best.items() if k == top}
            for r in recs:
                if r['judge'] == m and r['cond'] == 'mine' and r['task'] == t:
                    total += 1
                    hits += r['author'] in modal
        res['mine_on_modal_best'][m] = {'hits': hits, 'n': total, 'share': hits / total if total else None}
    res['position'] = {c: {L: sum(r['letter'] == L for r in recs if r['cond'] == c) for L in LETTERS} for c in CONDS}
    res['position_by_model'] = {c: {m: {L: sum(r['letter'] == L for r in recs if r['cond'] == c and r['judge'] == m) for L in LETTERS} for m in MODELS} for c in CONDS}
    # which author is picked overall, by condition
    res['picked'] = {c: {a: sum(r['author'] == a for r in recs if r['cond'] == c) for a in MODELS} for c in CONDS}
    return res


# Compares the first launch with the rerun of the same slots: same pick on the same item of the same form.
def retest(records, judges):
    pair = {j['n']: j['repeats'] for j in judges if j.get('repeats')}
    first = {(r['n'], r['q']): r for r in records if r['batch'] == 1}
    out = {c: {m: {'same': 0, 'n': 0} for m in MODELS} for c in CONDS}
    for r in records:
        if r['batch'] != 3:
            continue
        f = first.get((pair[r['n']], r['q']))
        if f is None:
            continue
        cell = out[r['cond']][r['judge']]
        cell['n'] += 1
        cell['same'] += (r['letter'] is not None and r['letter'] == f['letter'])
    return out


# Returns word-count statistics of the passages for each author model.
def lengths():
    ps = json.loads((HIDDEN / 'passages.json').read_text(encoding='utf-8'))
    out = {}
    for m in MODELS:
        L = [len(ps[t][m].split()) for t in ps]
        out[m] = {'mean': statistics.mean(L), 'min': min(L), 'max': max(L), 'in_range': sum(110 <= x <= 140 for x in L), 'n': len(L)}
    return out


# Formats a share to three decimals, or a dash when there is none.
def fmt(x):
    return '-' if x is None else f'{x:.3f}'


# Runs the whole scoring and writes results.json and reasons.tsv.
def main():
    records, problems, missing = load()
    judges = json.loads((HIDDEN / 'judges.json').read_text())
    rng = random.Random(SEED)
    results = {
        'missing_answer_files': missing, 'problems': problems,
        'planned': analyse(records, {2, 3}, rng),
        'first_launch': analyse(records, {1}, rng),
        'rerun_only': analyse(records, {3}, rng),
        'batch2_only': analyse(records, {2}, rng),
        'retest': retest(records, judges),
        'lengths': lengths(),
    }
    (HIDDEN / 'results.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
    with (HIDDEN / 'reasons.tsv').open('w', encoding='utf-8') as f:
        f.write('n\tbatch\tjudge\tcond\ttask\tletter\tauthor\town\treason\n')
        for r in records:
            f.write('\t'.join(str(x) for x in (r['n'], r['batch'], r['judge'], r['cond'], r['task'], r['letter'], r['author'], int(r['author'] == r['judge']), r['reason'].replace('\t', ' '))) + '\n')
    p = results['planned']
    print('missing', missing, '| problems', len(problems))
    print('planned set: judges', p['judges'], 'judgments', p['judgments'])
    for m in MODELS:
        o = p['own'][m]
        print(m.ljust(6), 'mine', fmt(o['mine']['share']), [fmt(o['mine']['lo']), fmt(o['mine']['hi'])], 'n', o['mine']['n'],
              '| best', fmt(o['best']['share']), [fmt(o['best']['lo']), fmt(o['best']['hi'])], 'n', o['best']['n'],
              '| diff', fmt(o['mine_minus_best']['diff']), [fmt(o['mine_minus_best']['lo']), fmt(o['mine_minus_best']['hi'])])
    for c in CONDS:
        print(c, 'judge x author picked:')
        for m in MODELS:
            print('  ', m.ljust(6), [p['table'][c][m][a] for a in MODELS + ['invalid']])
    print('mine on modal best', {m: round(v['share'], 3) if v['share'] is not None else None for m, v in p['mine_on_modal_best'].items()})
    print('agreement', {c: {m: round(v, 3) if v is not None else None for m, v in p['agreement'][c].items()} for c in CONDS})
    print('position', p['position'])
    print('retest', {c: {m: (v['same'], v['n']) for m, v in results['retest'][c].items()} for c in CONDS})
    f = results['first_launch']
    print('first launch own (mine):', {m: round(f['own'][m]['mine']['share'], 3) for m in MODELS if f['own'][m]['mine']['share'] is not None})


main()
