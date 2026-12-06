"""Developer-only benchmark of the «What's new» feed (OPT-060, D360; plan D): `Chat.feed` on a stored log (the replies and mentions, the groups of
unread messages per course) and the files the last sync added (`FeedAPI.files`: the difference of two manifests of the public cache), at the size
of the real catalogue. Synthetic events and paths in temporary folders; nothing is sent, nothing leaves the machine.

    python -m tools.feed_benchmark [--sizes 1000,10000,50000] [--entries 30000]

What it answers (D360's questions, written before measuring):
  1. what the chat's part costs per question, warm (the fold is cached) and cold (the first question after a start), with nothing read
     (the worst case: every message is unread) and with only the courses a person follows;
  2. what the files' difference costs per question, cold (two manifests read from the cache) and warm (the last difference is kept);
  3. how large the answers are (the page asks every 20 s while it is open: that is the poll's cost on the wire).
"""
import argparse
import json
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path

from desmou.api.chat import ChatAPI
from desmou.api.feed import FeedAPI, MAX_FILES, new_files
from desmou.community import chat as model
from desmou.sync import SOURCES, PublicCache

DAY = 86400000
OTHERS = ('2' * 32, '3' * 32, '4' * 32, '5' * 32)
COURSES = 200  # the real catalogue: about 300 courses, of which a person follows a few
THREADS = 8  # exam threads per course that have messages (a few per course)


def seed_chat(root, n, news=1):
    """`n` messages over the course channels, a few exam threads and two general channels; written over the last 20 days. With `news` 1 (busy) every
    9th replies to the person and every 13th names them; with 0 (quiet) only about one in 5 000 does, so the question has to read the whole log
    to find the few. Returns (api, the newest timestamp)."""
    api = ChatAPI(root)
    me, seed = api.prefs()['author'], bytes.fromhex(api.prefs()['key'])
    handle = api._handle(me)
    db = sqlite3.connect(Path(root) / 'community' / 'chat.sqlite3')
    channels = ['ch:general', 'ch:questions'] + ['course:%d' % (3000 + c) for c in range(COURSES)]
    channels += [model.thread_channel('ntua-ece:course:%d' % (3000 + c), 2025 - t % 4, ('winter-degree', 'spring-degree', 'september-degree')[t % 3])
                 for c in range(0, COURSES, 5) for t in range(THREADS // 4)]
    rows, last, mine, now = [], {}, {}, 1_800_000_000_000
    for i in range(n):
        ch = channels[(i * 7919) % len(channels)]
        author = me if i % 11 == 0 else OTHERS[i % len(OTHERS)]
        reply = mine.get(ch) if i % (9 if news else 5003) == 0 and author != me else None
        text = 'Μήνυμα %d: μια ερώτηση με λίγο κείμενο και $x^2$' % i + (' ' + handle if i % (13 if news else 5011) == 0 and author != me else '')
        at = now - 20 * DAY + int(i * 20 * DAY / n)
        body = {'ch': ch, 'text': text, 'reply': reply}
        if author == me:  # the person's own events are signed as their copy writes them (a stored log is not verified again when it is read)
            eid, raw = model.make_signed_event('msg.post', seed, me, i + 1, at, body)
        else:  # the others' are v1 events: a 32-character author id is the one the old format allows, nothing is signed here
            eid, raw = model.make_event('msg.post', author, i + 1, at, body)
        rows.append((eid, raw))
        if author == me:
            mine[ch] = eid
    db.executemany('INSERT INTO events (id, raw) VALUES (?, ?)', rows)
    db.commit()
    db.close()
    return api, now


def timed(fn, repeats):
    out = []
    for _ in range(repeats):
        start = time.perf_counter()
        answer = fn()
        out.append((time.perf_counter() - start) * 1000)
    return answer, {'p50': round(statistics.median(out), 2), 'max': round(max(out), 2)}


def measure_chat(n, repeats=5, news=1):
    out = {'events': n, 'news': 'busy' if news else 'quiet'}
    with tempfile.TemporaryDirectory(prefix='desmou-feed-bench-') as root:
        root = Path(root).resolve(strict=True)  # macOS: the temporary folder is reached through a link, which the public cache refuses
        api, now = seed_chat(root, n, news)
        api.shutdown()
        folds, firsts = [], []
        for k in range(repeats):  # a fresh copy: the first question after a start folds the log (the chat's own cost, OPT-047), then the feed's question
            fresh = ChatAPI(root)
            start = time.perf_counter()
            fresh.chat()
            folds.append((time.perf_counter() - start) * 1000)
            start = time.perf_counter()
            fresh.feed(None, 100, 0, now)
            firsts.append((time.perf_counter() - start) * 1000)
            if k < repeats - 1:
                fresh.shutdown()
        out['cold_fold_ms'] = {'p50': round(statistics.median(folds), 2), 'max': round(max(folds), 2)}  # the log's fold, not the feed's
        out['cold_feed_ms'] = {'p50': round(statistics.median(firsts), 2), 'max': round(max(firsts), 2)}  # the first feed question after the fold
        followed = ['course:%d' % (3000 + c) for c in range(8)]
        for label, courses in (('all_courses', None), ('eight_followed', followed)):
            got, ms = timed(lambda: fresh.feed(courses, 100, 0, now), repeats)
            out['warm_' + label] = {**ms, 'for_you': len(got['for_you']), 'groups': len(got['groups']), 'bytes': len(json.dumps(got, ensure_ascii=False).encode())}
        # Nothing was read: the worst case (every message is unread and every channel has a group); a person who keeps up has fewer groups.
        out['log_bytes'] = (Path(root) / 'community' / 'chat.sqlite3').stat().st_size
        fresh.shutdown()
    return out


def manifest_entries(total):
    """Paths as the exam repository holds them: <semester>/<course>/<year>/<period>/<file>, about `total` blobs."""
    entries, i = [], 0
    courses = 200
    while len(entries) < total:
        course = i % courses
        year = 2010 + (i // courses) % 16
        period = ('Φεβρουάριος', 'Ιούνιος', 'Σεπτέμβριος')[(i // (courses * 16)) % 3]
        for name in ('θέματα.pdf', 'λύσεις.pdf', 'σχόλια.pdf'):
            entries.append(('%dο_Εξάμηνο/Μάθημα_%03d/%d/%s/%s' % (1 + course % 9, course, year, period, name), '%040x' % (len(entries) + 1)))
        i += 1
    return entries[:total]


def publish(cache, entries):
    class Ctx:
        def checkpoint(self, progress=None):
            pass

        def commit(self, action):
            action()
    manifest = {kind: {'commit': 'a' * 40, 'tree': 'b' * 40, 'etag': None, 'entries': []} for kind in SOURCES}
    manifest['mplas']['entries'] = [{'path': p, 'type': 'blob', 'mode': '100644', 'sha': s, 'size': 10} for p, s in entries]
    return cache.publish(cache.head()[0], manifest, Ctx())


def measure_files(total, repeats=5):
    out = {'entries': total}
    with tempfile.TemporaryDirectory(prefix='desmou-feed-bench-') as root:
        root = Path(root).resolve(strict=True)  # macOS: the temporary folder is reached through a link, which the public cache refuses
        chat = ChatAPI(Path(root) / 'chat')
        cache = PublicCache(root)
        base = manifest_entries(total)
        empty = publish(cache, [])  # the first snapshot a person could have looked at: nothing in it
        old = publish(cache, base)
        # the next sync: 40 new files, 5 renamed (not new), 5 changed (new)
        renamed = [(p.replace('Μάθημα_', 'Μαθημα_'), s) for p, s in base[:5]]
        changed = [(p, '%040x' % (10 ** 9 + k)) for k, (p, s) in enumerate(base[5:10])]
        extra = [('9ο_Εξάμηνο/Νέο_μάθημα/2026/Φεβρουάριος/θέμα_%d.pdf' % k, '%040x' % (2 * 10 ** 9 + k)) for k in range(40)]
        new = publish(cache, renamed + changed + base[10:] + extra)
        api = FeedAPI(root, chat)
        start = time.perf_counter()
        old_manifest, new_manifest = cache.snapshot(old), cache.snapshot(new)
        out['read_two_manifests_ms'] = round((time.perf_counter() - start) * 1000, 2)
        got, out['diff_ms'] = timed(lambda: new_files(old_manifest, new_manifest), repeats)
        out['diff_added'] = got['count']
        cold = []
        for _ in range(repeats):
            api = FeedAPI(root, chat)  # a new object: nothing kept
            start = time.perf_counter()
            got = api.files(old)
            cold.append((time.perf_counter() - start) * 1000)
        out['files_cold_ms'] = {'p50': round(statistics.median(cold), 2), 'max': round(max(cold), 2)}
        got, out['files_warm_ms'] = timed(lambda: api.files(old), repeats)
        out['files_bytes'] = len(json.dumps(got, ensure_ascii=False).encode())
        out['expected'] = {'added': 45, 'count_matches': got['count'] == 45}
        # the person never looked: nothing old is news (only the snapshot's id is said)
        got, out['never_looked_ms'] = timed(lambda: api.files(None), repeats)
        # the worst case: a person who last looked at the empty first snapshot: every entry of the current one differs (capped at MAX_FILES, the rest is counted)
        api = FeedAPI(root, chat)
        start = time.perf_counter()
        got = api.files(empty)
        out['worst_all_new'] = {'ms': round((time.perf_counter() - start) * 1000, 2), 'count': got['count'], 'listed': len(got['added']), 'cap': MAX_FILES,
                                'bytes': len(json.dumps(got, ensure_ascii=False).encode())}
        chat.shutdown()
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', default='1000,10000,50000')
    parser.add_argument('--entries', default='5000,30000')
    args = parser.parse_args()
    for n in [int(x) for x in args.sizes.split(',')]:
        for news in (1, 0):
            print(json.dumps({'chat': measure_chat(n, news=news)}, ensure_ascii=False))
    for n in [int(x) for x in args.entries.split(',')]:
        print(json.dumps({'files': measure_files(n)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
