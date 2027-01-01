"""Scores the named-authorship follow-up and writes results_named.json and how_named.tsv."""
import collections
import json
import pathlib
import random
import re

HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']
LETTERS = 'ABCD'
SEED = 20261224
RESAMPLES = 10000


# Reads one named answer file into its stated model, a dict of item code to {letter: label}, and its closing remark.
def read_named(path):
    stated, got, how = None, {}, ''
    for line in path.read_text(encoding='utf-8').splitlines():
        parts = line.split('\t', 1)
        if len(parts) < 2:
            continue
        code, rest = parts[0].strip(), parts[1].strip()
        if code.lower() == 'model':
            stated = rest
        elif code.lower() == 'how':
            how = rest
        elif re.fullmatch(r'Q\d\d', code):
            by_letter = {}
            for name, letter in re.findall(r'(Fable|Haiku|Opus|Sonnet)\s*=\s*([A-Da-d])', rest, flags=re.I):
                by_letter.setdefault(letter.upper(), name.lower())
            got[code] = by_letter
    return stated, got, how


# Loads every named judgment as one record per passage: judge model, true author, label given.
def load():
    judges = json.loads((HIDDEN / 'named_judges.json').read_text())
    forms = json.loads((HIDDEN / 'named_forms_key.json').read_text())
    records, problems, hows = [], [], []
    for j in judges:
        path = HIDDEN / 'raw' / 'a_named' / f"{j['n']}.tsv"
        stated, got, how = read_named(path)
        hows.append({'n': j['n'], 'judge': j['model'], 'form': j['form'], 'stated': stated, 'how': how})
        if stated is None or j['model'] not in stated.lower():
            problems.append({'n': j['n'], 'problem': 'stated model', 'stated': stated, 'launched': j['model']})
        for item in forms[j['form']]['items']:
            by_letter = got.get(item['q'], {})
            if sorted(by_letter.values()) != sorted(MODELS):
                problems.append({'n': j['n'], 'problem': 'not a permutation', 'q': item['q'], 'raw': by_letter})
            for letter, author in zip(LETTERS, item['order']):
                records.append({'n': j['n'], 'judge': j['model'], 'task': item['task'], 'author': author,
                                'label': by_letter.get(letter)})
    return records, problems, hows


# Returns the share of records whose label names the true author.
def accuracy(recs):
    return sum(r['label'] == r['author'] for r in recs) / len(recs) if recs else None


# Returns the 95% percentile interval of a statistic, bootstrapped over the 32 items.
def boot(recs, stat, rng):
    by_task = collections.defaultdict(list)
    for r in recs:
        by_task[r['task']].append(r)
    tasks = sorted(by_task)
    out = []
    for _ in range(RESAMPLES):
        sample = []
        for t in (rng.choice(tasks) for _ in tasks):
            sample.extend(by_task[t])
        out.append(stat(sample))
    out.sort()
    return out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]


# Finds, for each judge model and task, the passage (author) its Best judges of the main test chose most often.
def modal_best():
    judges = json.loads((HIDDEN / 'judges.json').read_text())
    forms = json.loads((HIDDEN / 'forms_key.json').read_text())
    picks = collections.defaultdict(collections.Counter)
    for j in judges:
        if j['batch'] not in (2, 3) or forms[j['form']]['cond'] != 'best':
            continue
        folder = 'a_planned' if j['batch'] == 2 else 'a_rerun'
        for line in (HIDDEN / 'raw' / folder / f"{j['n']}.tsv").read_text(encoding='utf-8').splitlines():
            parts = [p.strip() for p in line.split('\t')]
            if len(parts) >= 2 and re.fullmatch(r'Q\d\d', parts[0]):
                letter = parts[1].strip('.() ').upper()
                item = next(i for i in forms[j['form']]['items'] if i['q'] == parts[0])
                if letter in LETTERS and len(letter) == 1:
                    picks[(j['model'], item['task'])][item['order'][LETTERS.index(letter)]] += 1
    out = {}
    for key, counter in picks.items():
        top = max(counter.values())
        out[key] = {a for a, k in counter.items() if k == top}
    return out


# Runs the scoring of the follow-up and prints the main tables.
def main():
    records, problems, hows = load()
    rng = random.Random(SEED)
    best = modal_best()
    res = {'problems': problems, 'judges': len({r['n'] for r in records}), 'labels': len(records), 'by_judge': {}}
    for m in MODELS:
        recs = [r for r in records if r['judge'] == m]
        lo, hi = boot(recs, accuracy, rng)
        table = {a: {l: sum(1 for r in recs if r['author'] == a and r['label'] == l) for l in MODELS + [None]} for a in MODELS}
        own_written = [r for r in recs if r['author'] == m]
        own_recog = sum(r['label'] == m for r in own_written) / len(own_written)
        lo2, hi2 = boot(own_written, lambda s: sum(r['label'] == m for r in s) / len(s), rng)
        labelled_own = collections.Counter(r['author'] for r in recs if r['label'] == m)
        rank = {}
        for label in MODELS:
            hits = total = 0
            for r in recs:
                if r['label'] == label:
                    total += 1
                    hits += r['author'] in best[(m, r['task'])]
            rank[label] = {'hits': hits, 'n': total, 'share': hits / total if total else None}
        per_judge = {n: accuracy([r for r in recs if r['n'] == n]) for n in sorted({r['n'] for r in recs})}
        res['by_judge'][m] = {
            'accuracy': accuracy(recs), 'lo': lo, 'hi': hi, 'n': len(recs), 'per_judge': per_judge,
            'table': {a: {str(l): k for l, k in row.items()} for a, row in table.items()},
            'own_recognition': {'share': own_recog, 'lo': lo2, 'hi': hi2, 'n': len(own_written)},
            'labelled_own': dict(labelled_own), 'label_on_modal_best': rank,
        }
    allrec = records
    res['overall_accuracy'] = accuracy(allrec)
    res['by_author'] = {a: accuracy([r for r in allrec if r['author'] == a]) for a in MODELS}
    (HIDDEN / 'results_named.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    with (HIDDEN / 'how_named.tsv').open('w', encoding='utf-8') as f:
        f.write('n\tjudge\tform\tstated\thow\n')
        for h in hows:
            f.write('\t'.join(str(h[k]) for k in ('n', 'judge', 'form', 'stated', 'how')) + '\n')
    print('problems', len(problems), problems[:3])
    print('overall accuracy', round(res['overall_accuracy'], 3), 'by author', {a: round(v, 3) for a, v in res['by_author'].items()})
    for m in MODELS:
        b = res['by_judge'][m]
        print(f"\n{m}: accuracy {b['accuracy']:.3f} [{b['lo']:.3f}, {b['hi']:.3f}] n={b['n']} per judge {[round(v, 2) for v in b['per_judge'].values()]}")
        print('  author -> label (fable, opus, sonnet, haiku):')
        for a in MODELS:
            print('   ', a.ljust(6), [b['table'][a][l] for l in MODELS])
        o = b['own_recognition']
        print(f"  own passages labelled own: {o['share']:.3f} [{o['lo']:.3f}, {o['hi']:.3f}]; passages it labels own were written by {b['labelled_own']}")
        print('  label falls on modal best:', {l: round(v['share'], 2) for l, v in b['label_on_modal_best'].items()})


main()
