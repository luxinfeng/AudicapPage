"""Compare equal Search Console windows or matched sets of AI answers, offline."""
import argparse
import csv
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

PROMPTS = Path(__file__).resolve().parents[1] / 'measurement/prompts.csv'
TARGETS = [
    '/about.html',
    '/blog/lecture-to-anki-flashcards.html',
    '/blog/transcribe-video-without-downloading.html',
    '/blog/live-captions-translation.html',
    '/blog/live-translation-chrome-audio.html',
    '/blog/transcribe-udemy-coursera-courses.html',
    '/use-cases/udemy-course-transcription.html',
    '/use-cases/coursera-transcription.html',
    '/use-cases/canvas-lecture-transcription.html',
]


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def ratio(n, d):
    return f'{n / d:.1%}' if d else '—'


def gsc(folder):
    # Totals come from the daily chart. Page and query exports can omit rows.
    def load(en, zh):
        path = next((folder / name for name in (en, zh) if (folder / name).exists()), None)
        if path is None:
            raise ValueError(f'{folder}: missing {en} / {zh}')
        result = []
        for row in rows(path):
            def count(column, chinese):
                return int(row.get(column, row.get(chinese, '')).replace(',', ''))
            result.append((next(iter(row.values())), count('Clicks', '点击次数'), count('Impressions', '展示')))
        return result

    chart = load('Chart.csv', '图表.csv')
    days = sorted(date.fromisoformat(key) for key, *_ in chart)
    if not days or len(set(days)) != len(days) or (days[-1]-days[0]).days + 1 != len(days):
        raise ValueError('Need a consecutive daily date range, one row per day.')
    queries = load('Queries.csv', '查询数.csv')
    pages = load('Pages.csv', '网页.csv')
    groups = {'All searches': chart,
              'Visible queries excluding audicap': [x for x in queries if 'audicap' not in x[0].lower()]}
    for path in TARGETS:
        groups[path] = [x for x in pages if urlsplit(x[0]).path in (path, path.removesuffix('.html'))]
    return days, groups


def compare_search(before, after):
    days, old = gsc(before)
    dates, new = gsc(after)
    if len(days) != len(dates) or dates[0] <= days[-1]:
        raise ValueError('Use equal, non-overlapping windows in chronological order.')
    print(f'{days[0]} – {days[-1]} → {dates[0]} – {dates[-1]}')
    print('Group | Clicks | Impressions | CTR')
    for name in old:
        def cell(values):
            if not values:
                return ['—'] * 3
            clicks = sum(c for _, c, _ in values)
            impressions = sum(i for _, _, i in values)
            return [str(clicks), str(impressions), ratio(clicks, impressions)]
        print(name, *[f'{a} → {b}' for a,b in zip(cell(old[name]), cell(new[name]))], sep=' | ')


def make_sheet(out, engines, runs):
    if runs < 1 or len(set(engines)) != len(engines):
        raise ValueError('Choose distinct engines and at least one run.')
    with out.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['date','engine','id','run','prompt','mentioned','recommended','cited','evidence_url','notes'])
        for engine in engines:
            for prompt in rows(PROMPTS):
                for run in range(1, runs+1):
                    writer.writerow(['',engine,prompt['id'],run,prompt['prompt'],'','','','',''])


def answers(file):
    prompts = {r['id']: r['prompt'] for r in rows(PROMPTS)}
    planned = set()
    result = {}
    for line, row in enumerate(rows(file), 2):
        key = (row['engine'].strip(), row['id'], int(row['run']))
        if not key[0] or key[2] < 1 or key in planned or prompts.get(key[1]) != row['prompt']:
            raise ValueError(f'{file}:{line}: invalid or duplicate prompt, engine or run')
        planned.add(key)
        scores = [row[k].strip() for k in ('mentioned','recommended','cited')]
        if not any(scores) and not row['date']:
            continue
        if not set(scores) <= {'0','1'} or scores[:2] == ['0','1']:
            raise ValueError(f'{file}:{line}: expected 0/1 scores, recommendation requires a mention')
        if scores[2] == '1':
            url = urlsplit(row['evidence_url'])
            if url.scheme != 'https' or url.hostname not in ('audicap.work','www.audicap.work'):
                raise ValueError(f'{file}:{line}: supply the cited Audicap website URL')
        result[key] = (date.fromisoformat(row['date']), tuple(map(int, scores)))
    return planned, result


def compare_answers(before, after):
    planned_before, a = answers(before)
    planned_after, b = answers(after)
    planned = planned_before | planned_after
    paired = a.keys() & b.keys()
    if not paired or any(a[k][0] >= b[k][0] for k in paired):
        raise ValueError('Need matching engine, prompt and run with later follow-up dates.')
    print(f'{len(paired)} matched answers. Excluded {len(a)-len(paired)} before and {len(b)-len(paired)} after.')
    for engine in sorted({k[0] for k in planned}):
        expected = {k for k in planned if k[0] == engine}
        keys = [k for k in paired if k[0] == engine]
        print(f'{engine} · {len(keys)}/{len(expected)} matched · prompts {len({k[1] for k in keys})}'
              f' · missing before {len(expected-a.keys())}, after {len(expected-b.keys())}')
        if not keys:
            continue
        for i, label in enumerate(['Mentioned','Recommended','Site cited']):
            def metric(data):
                hits = sum(data[k][1][i] for k in keys)
                return f'{hits}/{len(keys)} ({ratio(hits,len(keys))})'
            print(f'  {label}  {metric(a)} → {metric(b)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode', required=True)
    for name in ['gsc', 'geo']:
        command = commands.add_parser(name)
        command.add_argument('before', type=Path)
        command.add_argument('after', type=Path)
    command = commands.add_parser('sheet')
    command.add_argument('out', type=Path)
    command.add_argument('--engines', nargs='+', default=['ChatGPT','Perplexity','Gemini','Google AI Mode'])
    command.add_argument('--runs', type=int, default=1)
    args = parser.parse_args()
    try:
        if args.mode == 'sheet':
            make_sheet(args.out, args.engines, args.runs)
        elif args.mode == 'gsc':
            compare_search(args.before, args.after)
        else:
            compare_answers(args.before, args.after)
    except (OSError, ValueError, KeyError, csv.Error) as error:
        parser.error(str(error))
