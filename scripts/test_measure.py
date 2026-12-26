import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from measure import answers, compare_answers, compare_search, make_sheet, rows


class MeasurementTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_paired_runs_exclude_missing_answers(self):
        before, after = self.root / 'before.csv', self.root / 'after.csv'
        make_sheet(before, ['ChatGPT'], 1)
        data = rows(before)
        self.assertEqual(answers(before)[1], {})
        for path, day, score in [(before, '2026-12-19', '0'), (after, '2026-12-26', '1')]:
            data[0].update(date=day, mentioned=score, recommended=score, cited='0')
            with path.open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, list(data[0]))
                writer.writeheader()
                writer.writerows(data)
        with redirect_stdout(io.StringIO()) as output:
            compare_answers(before, after)
        self.assertIn('Recommended  0/1 (0.0%) → 1/1 (100.0%)', output.getvalue())
        self.assertIn('1/8 matched · prompts 1 · missing before 7, after 7', output.getvalue())
        with self.assertRaises(ValueError):
            compare_answers(after, before)

    def test_blank_or_duplicate_answers_do_not_count_as_observations(self):
        sheet = self.root / 'empty.csv'
        make_sheet(sheet, ['Gemini'], 2)
        with self.assertRaisesRegex(ValueError, 'matching engine'):
            compare_answers(sheet, sheet)
        duplicate = sheet.read_text(encoding='utf-8-sig').splitlines()[1]
        with sheet.open('a', encoding='utf-8') as f:
            f.write(duplicate + '\n')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            answers(sheet)

    def test_gsc_totals_use_daily_rows_and_match_locales(self):
        before, after = self.root / 'before', self.root / 'after'
        for folder, day, header, files in [
            (before, '2026-11-01','点击次数,展示', ('图表','查询数','网页')),
            (after, '2026-12-01','Clicks,Impressions', ('Chart','Queries','Pages')),
        ]:
            folder.mkdir()
            pages = ('https://audicap.work/about,3,20\n'
                     'https://audicap.work/use-cases/canvas-lecture-transcription.html,1,10\n'
                     'http://audicap.work/use-cases/canvas-lecture-transcription,0,10')
            for name, content in zip(files, (day+',7,100', 'Audicap,1,5\ncourse,2,30', pages)):
                (folder/(name+'.csv')).write_text('Key,'+header+'\n'+content+'\n',encoding='utf-8-sig')
        with redirect_stdout(io.StringIO()) as output:
            compare_search(before, after)
        self.assertIn('All searches | 7 → 7 | 100 → 100',output.getvalue())
        self.assertIn('excluding audicap | 2 → 2',output.getvalue())
        self.assertIn('/about.html | 3 → 3', output.getvalue())
        self.assertIn('canvas-lecture-transcription.html | 1 → 1 | 20 → 20 | 5.0% → 5.0%', output.getvalue())
        with self.assertRaises(ValueError):
            compare_search(before, before)


if __name__ == '__main__':
    main()
