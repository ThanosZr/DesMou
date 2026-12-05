"""A synthetic data folder for DesMou's infrastructure (track G): invented aggregate grade counts for a few
catalogue courses, deterministic, for the browser checks and the screenshots only (never real data; the
source of every exam says ``contribution`` with no address). ``python -m tools.infra_fixture DIR`` writes it."""
import json
import random
import sys
from pathlib import Path

from desmou.core import gradestats
from desmou.infra import store

COURSES = {'3132': 'Γραμμική Άλγεβρα', '3131': 'Μαθηματική Ανάλυση', '3020': 'Προγραμματισμός Ηλεκτρονικών Υπολογιστών', '3173': 'Σήματα και Συστήματα'}


def exams(number, rng):
    out = []
    for year in range(2019, 2026):
        for period, month, size in (('regular', 2, 180), ('resit', 9, 90), ('degree', 6, 7)):
            centre = 5.2 + rng.uniform(-1.2, 1.4)
            counts = {}
            for _ in range(int(size * rng.uniform(0.7, 1.2))):
                g = min(10.0, max(0.0, round(rng.gauss(centre, 2.1) * 2) / 2))
                counts[g] = counts.get(g, 0) + 1
            hist = [[int(g) if g.is_integer() else g, n] for g, n in sorted(counts.items())]
            e = {'year': year, 'period': period, 'month': month, 'scale': {'max': 10, 'pass': 5, 'step': 0.5}, 'histogram': hist,
                 'source': {'kind': 'contribution', 'date': f'{year}-{month + 1:02d}-15', 'licence': 'CC0-1.0'}}
            out.append(gradestats.publishable(e))
    return out


def write(data):
    rng = random.Random(20261205)
    folder = Path(data) / 'grades' / 'courses'
    folder.mkdir(parents=True, exist_ok=True)
    for number, title in COURSES.items():
        value = gradestats.validate({'format': gradestats.FORMAT, 'course': number, 'title': title, 'exams': exams(number, rng)})
        (folder / (number + '.json')).write_bytes(store.dump(value))
    (Path(data) / 'infra.json').write_text(json.dumps({'name': 'DesMou (synthetic test infrastructure)', 'version': 'test'}), 'utf-8')
    return store.write_index(data)


if __name__ == '__main__':
    print(json.dumps({'courses': sorted(write(sys.argv[1])['courses'])}))
