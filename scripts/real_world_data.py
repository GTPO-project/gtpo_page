"""Publish the shared SFT and final (round 3) results for five robot tasks."""
import csv
import json
from pathlib import Path
import sys

SITE = Path(__file__).resolve().parents[1]
SOURCE = SITE.parent / 'data/rebuttal/real_world_evaluation_template.csv'
# Author response, Nov 17, round 3, right side of each GTPO / RLT pair.
# https://openreview.net/forum?id=w1UuNbUBWN&noteId=pJnepuBCXJ
RLT = {'Stacking': 100.00, 'Battery insertion': 96.67, 'Soldering': 91.67,
       'Screw': 80.00, 'Opening': 96.67}


def paper_results():
    results = {task: {} for task in RLT}
    with SOURCE.open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            task = row['任务'].split('(', 1)[1].removesuffix(')')
            method = row['方法']
            if int(row['训练轮次(0=SFT)']) != (0 if method == 'SFT' else 3):
                continue
            trials = [int(row[k]) for k in ('原论文评估次数', '补测1评估次数', '补测2评估次数')]
            hits = [int(row[k]) for k in ('原论文成功次数(换算)', '补测1成功次数(待填)', '补测2成功次数(待填)')]
            assert trials == [20, 20, 20] and all(0 <= n <= 20 for n in hits)
            assert method not in results[task]
            results[task][method] = round(100 * sum(hits) / sum(trials), 2)
    for task, rates in results.items():
        assert set(rates) == {'SFT', 'GRPO', 'GTPO'}, task
        rates['RLT'] = RLT[task]
    return results


if __name__ == '__main__':
    real = paper_results()
    data = SITE / 'dist/data/real-world.json'
    if '--check' in sys.argv:
        assert json.loads(data.read_text()) == real, 'Final success rates differ from paper'
        print('All five SFT and final success comparisons match the paper.')
    else:
        data.write_text(json.dumps(real, ensure_ascii=False, separators=(',', ':')))
