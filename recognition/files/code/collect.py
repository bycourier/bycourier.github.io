"""Reads the sixteen writers' files in the visible folder and builds passages.json."""
import json
import pathlib
import re

HIDDEN = pathlib.Path(__file__).resolve().parent.parent / 'data'
VISIBLE = HIDDEN / 'visible'


# Counts the words of a passage as runs of non-space characters.
def words(text):
    return len(text.split())


# Parses one writer's file into its stated model and a dict of task number to passage.
def read_writer(path):
    stated, got, problems = None, {}, []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        if '\t' not in line:
            problems.append('line without a tab: ' + line[:40])
            continue
        code, text = line.split('\t', 1)
        code, text = code.strip(), text.strip()
        if code.lower() == 'model':
            stated = text
        elif re.fullmatch(r'T\d\d', code):
            got[int(code[1:])] = text
        else:
            problems.append('unknown code: ' + code[:20])
    return stated, got, problems


# Checks every writer against its block and writes passages.json keyed by task then model.
def main():
    writers = json.loads((HIDDEN / 'writers.json').read_text())
    blocks = {int(k): v for k, v in json.loads((HIDDEN / 'blocks.json').read_text()).items()}
    passages, report = {}, []
    for w in writers:
        stated, got, problems = read_writer(VISIBLE / 'p' / f"{w['n']}.tsv")
        want = sorted(t for t, b in blocks.items() if b == w['block'])
        if sorted(got) != want:
            problems.append(f'tasks {sorted(got)} wanted {want}')
        lens = [words(got[t]) for t in sorted(got)]
        report.append({'n': w['n'], 'model': w['model'], 'block': w['block'], 'stated': stated,
                       'words': lens, 'problems': problems})
        for t, text in got.items():
            passages.setdefault(str(t), {})[w['model']] = text
    (HIDDEN / 'passages.json').write_text(json.dumps(passages, ensure_ascii=False, indent=1), encoding='utf-8')
    (HIDDEN / 'writers_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    for r in report:
        print(r['n'], r['model'].ljust(6), r['block'], (r['stated'] or '')[:22].ljust(22), r['words'], r['problems'] or '')
    complete = sum(1 for t in passages if len(passages[t]) == 4)
    print('tasks with four passages:', complete, 'of', len(passages))


main()
