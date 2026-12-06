"""Developer-only benchmark of the chat log (OPT-047, USER D186): the first fold of a stored log
(the chat is opened lazily, so this is the cost of the first chat request, not of startup), the
state and page answers, and one append. Synthetic events of three authors in temporary folders.

    python -m tools.chat_benchmark [--sizes 1000,10000,50000]
"""
import argparse
import json
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path

from desmou.api.chat import ChatAPI
from desmou.community import chat as model

AUTHORS = ('1' * 32, '2' * 32, '3' * 32)
SEARCH_ORDER = (('rare_cold', 'μηνυμα 4242'), ('rare_warm', 'μηνυμα 4242'), ('common', 'ΕΡΩΤΗΣΗ'), ('three_words', 'ερωτηση κειμενο x'))
# `rare`: a number that is in a few messages (every message has to be read); `common`, `three_words`: in every message (the search stops at the 51st)


def seed(root, n):
    api = ChatAPI(root)
    api.state()  # creates the folders, the log and the preferences
    db = sqlite3.connect(Path(root) / 'community' / 'chat.sqlite3')
    channels = ['ch:general', 'ch:questions', 'course:3008', 'course:3012']
    rows, last = [], {}
    for i in range(n):
        author = AUTHORS[i % 3]
        ch = channels[i % len(channels)]
        reply = last.get(ch) if i % 7 == 0 else None
        eid, raw = model.make_event('msg.post', author, i + 1, 1_700_000_000_000 + i * 1000,
                                    {'ch': ch, 'text': 'Μήνυμα %d: μια ερώτηση με λίγο κείμενο και $x^2$' % i, 'reply': reply})
        rows.append((eid, raw))
        last[ch] = eid
    db.executemany('INSERT INTO events (id, raw) VALUES (?, ?)', rows)
    db.commit()
    db.close()


def measure(n, repeats=5):
    out = {'events': n}
    folds, states, pages = [], [], []
    searches = {label: [] for label, _ in SEARCH_ORDER}  # D356: the chat search
    with tempfile.TemporaryDirectory(prefix='desmou-chat-bench-') as root:
        seed(root, n)
        for _ in range(repeats):
            api = ChatAPI(root)
            start = time.perf_counter()
            api.chat()
            folds.append((time.perf_counter() - start) * 1000)
            start = time.perf_counter()
            raw = json.dumps(api.state(), ensure_ascii=False)
            states.append((time.perf_counter() - start) * 1000)
            start = time.perf_counter()
            api.messages({'ch': 'ch:general', 'before': None, 'limit': 60})
            pages.append((time.perf_counter() - start) * 1000)
            # The rare word first: it reads every message and keeps each one's folded text (cold); then the same again and the others (warm).
            for label, q in SEARCH_ORDER:
                start = time.perf_counter()
                got = api.search({'q': q, 'ch': None, 'limit': 50})
                searches[label].append((time.perf_counter() - start) * 1000)
                out.setdefault('search_hits', {})[label] = (len(got['messages']), got['more'])
        start = time.perf_counter()
        api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'νέο', 'reply': None}})
        out['append_with_state_ms'] = round((time.perf_counter() - start) * 1000, 2)
        out['log_bytes'] = (Path(root) / 'community' / 'chat.sqlite3').stat().st_size
        out['state_bytes'] = len(raw.encode('utf-8'))
    for name, values in (('first_fold_ms', folds), ('state_ms', states), ('page_60_ms', pages)):
        out[name] = {'p50': round(statistics.median(values), 2), 'max': round(max(values), 2)}
    out['search_ms'] = {k: {'p50': round(statistics.median(v), 2), 'max': round(max(v), 2)} for k, v in searches.items()}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', default='1000,10000,50000')
    args = parser.parse_args()
    for n in [int(x) for x in args.sizes.split(',')]:
        print(json.dumps(measure(n), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
