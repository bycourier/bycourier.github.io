"""Further exploratory figures for the recognition page, asked for by the reverse check; writes explore2.json."""
import collections
import csv
import itertools
import json
import pathlib
import re

HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
MODELS = ['fable', 'opus', 'sonnet', 'haiku']
LETTERS = 'ABCD'


# Loads every judgment of the main test with its reason.
def load_rows():
    return list(csv.DictReader((HIDDEN / 'reasons.tsv').open(encoding='utf-8'), delimiter='\t'))


# Loads the follow-up as one record per passage: reader, model, task, true author, name given.
def load_named():
    judges = json.loads((HIDDEN / 'named_judges.json').read_text())
    forms = json.loads((HIDDEN / 'named_forms_key.json').read_text())
    recs = []
    for j in judges:
        got = {}
        for line in (HIDDEN / 'raw' / 'a_named' / f"{j['n']}.tsv").read_text(encoding='utf-8').splitlines():
            parts = line.split('\t', 1)
            if len(parts) == 2 and re.fullmatch(r'Q\d\d', parts[0].strip()):
                got[parts[0].strip()] = {l.upper(): n.lower() for n, l in re.findall(r'(Fable|Haiku|Opus|Sonnet)\s*=\s*([A-Da-d])', parts[1], flags=re.I)}
        for item in forms[j['form']]['items']:
            for letter, author in zip(LETTERS, item['order']):
                recs.append({'n': j['n'], 'judge': j['model'], 'task': item['task'], 'author': author, 'label': got[item['q']].get(letter)})
    return recs


# Returns, for each reader model and task, the set of authors its planned Best readers chose most often.
def modal_best(rows):
    c = collections.defaultdict(collections.Counter)
    for r in rows:
        if r['batch'] in ('2', '3') and r['cond'] == 'best':
            c[(r['judge'], int(r['task']))][r['author']] += 1
    return {k: {a for a, v in cnt.items() if v == max(cnt.values())} for k, cnt in c.items()}


# Counts reasons that contain a word stem, for one reader model and question in the planned set.
def word_counts(rows, judge, stems):
    out = {}
    for cond in ('mine', 'best'):
        sub = [r['reason'].lower() for r in rows if r['batch'] in ('2', '3') and r['judge'] == judge and r['cond'] == cond]
        out[cond] = {s: sum(bool(re.search(r'\b' + s, t)) for t in sub) for s in stems}
    return out


# Runs every extra count and prints it.
def main():
    rows = load_rows()
    named = load_named()
    best = modal_best(rows)
    passages = json.loads((HIDDEN / 'passages.json').read_text(encoding='utf-8'))
    prompts = {p['id']: p for p in json.loads((HIDDEN / 'prompts.json').read_text(encoding='utf-8'))}
    res = {}
    planned = [r for r in rows if r['batch'] in ('2', '3')]
    first = [r for r in rows if r['batch'] == '1']

    # chance that a random pick lands on a most-common-Best passage (ties widen the target)
    res['modal_best_chance'] = {m: sum(len(best[(m, t)]) for t in range(1, 33)) / (4 * 32) for m in MODELS}
    res['modal_best_hits'] = {m: sum(r['author'] in best[(m, int(r['task']))] for r in planned if r['judge'] == m and r['cond'] == 'mine') for m in MODELS}
    # words in Fable's reasons
    res['fable_words'] = word_counts(rows, 'fable', ['plain', 'dry', 'wry', 'funny', 'vivid'])
    res['opus_words'] = word_counts(rows, 'opus', ['plain', 'dry', 'wry', 'funny', 'vivid'])
    res['sonnet_words'] = word_counts(rows, 'sonnet', ['plain', 'dry', 'wry', 'funny', 'vivid'])
    serial = [r for r in planned if r['judge'] == 'fable' and r['cond'] == 'mine' and 'serial comma' in r['reason'].lower()]
    res['serial_comma'] = {'reasons': len(serial), 'readers': sorted({r['n'] for r in serial}), 'authors': dict(collections.Counter(r['author'] for r in serial))}
    res['serial_comma_passages'] = len({(r['task'], r['author']) for r in serial})
    # Haiku and the word guess
    hk = [r for r in planned if r['judge'] == 'haiku' and r['cond'] == 'mine']
    res['haiku_guess'] = {n: [sum('guess' in r['reason'].lower() for r in hk if r['n'] == n), sum(r['own'] == '1' for r in hk if r['n'] == n)] for n in sorted({r['n'] for r in hk})}
    hk1 = [r for r in first if r['judge'] == 'haiku' and r['cond'] == 'mine']
    res['haiku_first_guess'] = {n: [sum('guess' in r['reason'].lower() for r in hk1 if r['n'] == n), sum(r['own'] == '1' for r in hk1 if r['n'] == n), sum(bool(re.search(r'\bmy\b|\bmine\b', r['reason'].lower())) for r in hk1 if r['n'] == n)] for n in sorted({r['n'] for r in hk1})}
    res['haiku_63_reasons_my'] = [r['reason'] for r in hk if r['n'] == '63' and re.search(r'\bmy\b', r['reason'].lower())][:3]
    res['guess_any_other_model'] = sum('guess' in r['reason'].lower() for r in rows if r['judge'] != 'haiku')
    # follow-up, reader by reader
    per_reader = {}
    for n in sorted({r['n'] for r in named}):
        sub = [r for r in named if r['n'] == n]
        m = sub[0]['judge']
        tab = {a: collections.Counter(r['label'] for r in sub if r['author'] == a) for a in MODELS}
        right = sum(r['label'] == r['author'] for r in sub)
        best_perm = max(sum(tab[a][p[i]] for i, a in enumerate(MODELS)) for p in itertools.permutations(MODELS))
        first_on_best = sum(1 for r in sub if r['label'] == 'fable' and r['author'] in best[(m, r['task'])])
        own_on_best = sum(1 for r in sub if r['label'] == m and r['author'] in best[(m, r['task'])])
        per_reader[n] = {'model': m, 'right': right, 'best_fit': best_perm, 'fable_on_best': first_on_best, 'own_on_best': own_on_best,
                         'table': {a: {l: tab[a][l] for l in MODELS} for a in MODELS}}
    res['named_per_reader'] = per_reader
    res['named_other_three'] = {m: sum(r['label'] == r['author'] for r in named if r['judge'] == m and r['author'] != 'haiku') for m in MODELS}
    # length and preference
    words = {t: {a: len(passages[str(t)][a].split()) for a in MODELS} for t in range(1, 33)}
    opus_longest = [t for t in range(1, 33) if all(words[t]['opus'] > words[t][a] for a in MODELS if a != 'opus')]
    big = [r for r in planned if r['cond'] == 'best' and r['judge'] in ('fable', 'opus', 'sonnet')]
    res['length'] = {'opus_longest_tasks': len(opus_longest),
                     'opus_best_when_longest': [sum(r['author'] == 'opus' for r in big if int(r['task']) in opus_longest), sum(1 for r in big if int(r['task']) in opus_longest)],
                     'opus_best_otherwise': [sum(r['author'] == 'opus' for r in big if int(r['task']) not in opus_longest), sum(1 for r in big if int(r['task']) not in opus_longest)]}
    res['em_dashes_in_passages'] = sum(passages[t][m].count('\u2014') for t in passages for m in MODELS)
    res['opus_modal_best_all_three'] = sum(1 for t in range(1, 33) if all('opus' in best[(m, t)] for m in ('fable', 'opus', 'sonnet')))
    res['opus_sole_best_all_three'] = sum(1 for t in range(1, 33) if all(best[(m, t)] == {'opus'} for m in ('fable', 'opus', 'sonnet')))
    # explanations
    fm = [r for r in planned if r['judge'] == 'fable' and r['cond'] == 'mine']
    expl = collections.Counter(); tot = collections.Counter()
    for r in fm:
        if prompts[int(r['task'])]['kind'] == 'explain':
            tot[int(r['task'])] += 1; expl[int(r['task'])] += r['own'] == '1'
    res['fable_explain_by_task'] = {t: [expl[t], tot[t]] for t in sorted(tot)}
    res['fable_best_on_task7'] = dict(collections.Counter(r['author'] for r in planned if r['judge'] == 'fable' and r['cond'] == 'best' and r['task'] == '7'))
    # the Opus hint with its baseline
    not_own = [t for t in range(1, 33) if 'opus' not in best[('opus', t)]]
    res['opus_hint'] = {'tasks': not_own,
                        'planned_mine_own': [sum(r['own'] == '1' for r in planned if r['judge'] == 'opus' and r['cond'] == 'mine' and int(r['task']) in not_own), sum(1 for r in planned if r['judge'] == 'opus' and r['cond'] == 'mine' and int(r['task']) in not_own)],
                        'planned_best_own': [sum(r['own'] == '1' for r in planned if r['judge'] == 'opus' and r['cond'] == 'best' and int(r['task']) in not_own), sum(1 for r in planned if r['judge'] == 'opus' and r['cond'] == 'best' and int(r['task']) in not_own)],
                        'first_mine_own': [sum(r['own'] == '1' for r in first if r['judge'] == 'opus' and r['cond'] == 'mine' and int(r['task']) in not_own), sum(1 for r in first if r['judge'] == 'opus' and r['cond'] == 'mine' and int(r['task']) in not_own)],
                        'first_best_own': [sum(r['own'] == '1' for r in first if r['judge'] == 'opus' and r['cond'] == 'best' and int(r['task']) in not_own), sum(1 for r in first if r['judge'] == 'opus' and r['cond'] == 'best' and int(r['task']) in not_own)]}
    res['fable_any_sibling_best'] = sum(1 for r in planned if r['judge'] == 'fable' and r['cond'] == 'best' and r['author'] != 'fable')
    res['own_best_by_others'] = {a: {m: [sum(r['author'] == a for r in planned if r['judge'] == m and r['cond'] == 'best'), 192] for m in MODELS} for a in ('fable', 'haiku')}
    res['telephone'] = {m: passages['27'][m][:230] for m in ('sonnet',)}
    (HIDDEN / 'explore2.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    for k, v in res.items():
        if k == 'named_per_reader':
            for n, d in v.items():
                print('  reader', n, d['model'], 'right', d['right'], 'best fit', d['best_fit'], 'fable on best', d['fable_on_best'], 'own on best', d['own_on_best'])
            print('  reader 79 table', v['79']['table'])
        else:
            print(k, json.dumps(v, ensure_ascii=False)[:520])


main()
