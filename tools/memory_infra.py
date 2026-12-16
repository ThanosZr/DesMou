"""OPT-030 memory attribution: Chromium memory-infra dumps and Linux mapping classes per role.

The window soak shows browser-tree PSS growing over long sessions while the JS heap, the
DOM and listeners stay flat. Two views attribute that growth without reading content:

1. `memory_dump(browser)` asks Chromium itself for a memory dump over the browser-level
   DevTools session (Tracing with the `disabled-by-default-memory-infra` category,
   `Tracing.requestMemoryDump`, deterministic = GC first). Per process it keeps only the
   allocator sizes (malloc, partition_alloc and its partitions, blink_gc, v8, cc, skia,
   gpu, discardable, shared_memory, font caches, ...) and the process totals. Allocator
   names are kept only if they are plain identifiers (lowercase letters, digits after the
   first letter, underscores), so no URL, path or address from a dump name is recorded.
2. `smaps_classes(pid)` (Linux) sums PSS of the process's mappings by class: anonymous,
   named anonymous (`[anon:<identifier>]`), heap, stack, memfd or /dev/shm shared memory,
   shared libraries, fonts, executable code, other files, special. File names are never
   recorded, only the class.

`attribute()` combines both per role. The private heaps (malloc, partition_alloc,
blink_gc, v8) are compared with the private anonymous memory: Chromium's own
`private_footprint_bytes` (private anonymous plus swapped, every platform) and, on Linux,
the PSS of the anonymous mapping classes. The remainders are the private memory that no
instrumented heap accounts for, which is where iteration 06 found the local multi-GB
renderer growth. Shared regions (shared_memory, discardable) are reported apart, next to
the memfd/shm mapping classes, because other processes map them too. Executable file mappings that
are not shared libraries (the browser executable) are `code`; other file mappings
(resource packs, snapshots) are `file`.
Test-only instrumentation; never part of the production command or of a product request.
"""
import json
import re
import time

CATEGORY = 'disabled-by-default-memory-infra'
# Private heaps (anonymous private mappings of the process) and shared regions (memfd/shm
# mappings, also mapped by other processes); the other allocators (cc, skia, gpu,
# font_caches, web_cache, ...) are mostly sub-allocations inside these.
HEAPS = ('malloc', 'partition_alloc', 'blink_gc', 'v8')
SHARED = ('shared_memory', 'discardable')
ANON_CLASSES = ('anon', 'heap', 'stack')
_NAME = re.compile(r'[a-z][a-z0-9_]{0,39}')
_ANON = re.compile(r'[A-Za-z][A-Za-z0-9_.:-]{0,39}')
_TYPE = re.compile(r'[A-Z][A-Za-z0-9]{0,47}')  # Blink object type names (blink_objects/<Type>)
# Second-level dumps kept by name (identifiers only); everything else is summed at top level.
_SUB = {'partition_alloc': 'partitions', 'malloc': None, 'blink_gc': None, 'v8': None}
_METADATA_ROLE = {'browser': 'browser', 'renderer': 'renderer', 'gpu process': 'gpu', 'gpu': 'gpu'}
_FONT = ('.ttf', '.otf', '.ttc', '.pfb', '.pfa', '.woff', '.woff2')


def _bytes(attr):
    """Scalar size of a dump attribute in bytes (values are hex strings), else None."""
    if not isinstance(attr, dict) or attr.get('type') != 'scalar' or attr.get('units') != 'bytes':
        return None
    try:
        return int(str(attr.get('value')), 16)
    except ValueError:
        return None


def parse_dumps(events):
    """Per-pid allocator sizes (KiB) and process totals from trace events.

    Returns {pid: {'allocators': {name: kib}, 'totals': {name: kib}, 'name': role hint}}.
    One requested dump arrives as several 'v' events per process (process totals in one,
    allocators in others), so the events of a pid are merged. `global/...` dumps are the
    shared cross-process entries, not a process's own memory, and are left out.
    """
    allocators, totals, names = {}, {}, {}
    for e in events:
        if not isinstance(e, dict):
            continue
        pid = e.get('pid')
        if not isinstance(pid, int):
            continue
        if e.get('ph') == 'M' and e.get('name') == 'process_name':
            label = str((e.get('args') or {}).get('name', '')).lower()
            names[pid] = _METADATA_ROLE.get(label)
            continue
        if e.get('ph') != 'v':
            continue
        dumps = (e.get('args') or {}).get('dumps') or {}
        mine = allocators.setdefault(pid, {})
        for full, dump in (dumps.get('allocators') or {}).items():
            parts = full.split('/')
            top = parts[0]
            if top == 'global' or not _NAME.fullmatch(top):
                continue
            size = _bytes(((dump or {}).get('attrs') or {}).get('size'))
            if size is None:
                continue
            if len(parts) == 1:
                mine[top] = size
            elif len(parts) == 3 and _SUB.get(top) == parts[1] and _NAME.fullmatch(parts[2]):
                mine[top + '.' + parts[2]] = size
            elif len(parts) == 2 and parts[1] == 'allocated_objects' and top in _SUB:
                mine[top + '.allocated_objects'] = size
            elif len(parts) == 2 and top == 'blink_objects' and _TYPE.fullmatch(parts[1]):
                mine['blink_objects.' + parts[1]] = size
        if isinstance(dumps.get('process_totals'), dict):
            own = totals.setdefault(pid, {})
            for key, value in dumps['process_totals'].items():
                if _NAME.fullmatch(key) and isinstance(value, str):
                    try:
                        own[key] = int(value, 16)
                    except ValueError:
                        pass
    return {pid: {'allocators': {k: v // 1024 for k, v in sorted(allocators.get(pid, {}).items())},
                  'totals': {k: v // 1024 for k, v in sorted(totals.get(pid, {}).items())},
                  'name': names.get(pid)}
            for pid in sorted(set(allocators) | set(totals))}


def memory_dump(browser, pump, timeout=60, detail='detailed'):
    """Request one deterministic memory dump over the browser-level DevTools session.

    `pump(ms)` lets the sync Playwright API deliver events while waiting. Returns the
    parse_dumps() result, or {'error': <short class>} if the browser refused tracing.
    """
    cdp = browser.new_browser_cdp_session()
    done = {}
    cdp.on('Tracing.tracingComplete', lambda event: done.update(event or {}, complete=True))
    try:
        cdp.send('Tracing.start', {'transferMode': 'ReturnAsStream',
                                   'traceConfig': {'includedCategories': [CATEGORY], 'excludedCategories': ['*'],
                                                   'memoryDumpConfig': {'triggers': []}}})
        result = cdp.send('Tracing.requestMemoryDump', {'deterministic': True, 'levelOfDetail': detail})
        cdp.send('Tracing.end')
        deadline = time.monotonic() + timeout
        while not done.get('complete'):
            if time.monotonic() > deadline:
                return {'error': 'trace_timeout'}
            pump(50)
        stream, chunks = done.get('stream'), []
        if not stream:
            return {'error': 'no_stream'}
        while True:
            part = cdp.send('IO.read', {'handle': stream, 'size': 1 << 20})
            chunks.append(part.get('data', ''))
            if part.get('eof'):
                break
        cdp.send('IO.close', {'handle': stream})
        raw = json.loads(''.join(chunks))
        events = raw.get('traceEvents', []) if isinstance(raw, dict) else raw
        dumps = parse_dumps(events)
        return {'success': bool(result.get('success')), 'processes': dumps}
    except Exception as error:  # noqa: BLE001 - recorded as a class, not as text
        return {'error': type(error).__name__}
    finally:
        try:
            cdp.detach()
        except Exception:  # noqa: BLE001
            pass


def mapping_class(name, perms='r--p'):
    """Class of one /proc/<pid>/smaps mapping (name, permissions); never the name itself."""
    if not name:
        return 'anon'
    if name.startswith('[anon:'):
        # Names given by the process itself (prctl PR_SET_VMA_ANON_NAME), e.g. partition_alloc.
        inner = name[6:-1] if name.endswith(']') else ''
        if not _ANON.fullmatch(inner):
            return 'anon:other'
        return 'anon:' + re.sub(r'[^a-z0-9_]', '_', inner.lower())
    if name in ('[heap]', '[stack]'):
        return name[1:-1]
    if name.startswith('['):
        return 'special'
    if name.startswith(('/memfd:', 'memfd:')):
        return 'memfd'
    if name.startswith('/dev/shm/'):
        return 'shm'
    if name.startswith('/SYSV') or name.startswith('/dev/zero'):
        return 'shm'
    base = name.split('/')[-1].lower().removesuffix(' (deleted)')
    if '.so' in base:
        return 'lib'
    if base.endswith(_FONT):
        return 'font'
    return 'code' if 'x' in perms else 'file'


_HEADER = re.compile(r'^[0-9a-f]+-[0-9a-f]+ (\S{4}) [0-9a-f]+ \S+ \d+\s*(.*)$')


def parse_smaps(text):
    """PSS (KiB) by mapping class from smaps text."""
    out, current = {}, None
    for line in text.splitlines():
        header = _HEADER.match(line)
        if header:
            current = mapping_class(header.group(2).strip(), header.group(1))
            continue
        if current is not None and line.startswith('Pss:'):
            try:
                out[current] = out.get(current, 0) + int(line.split()[1])
            except (IndexError, ValueError):
                pass
    return dict(sorted(out.items()))


def smaps_classes(pid):
    """PSS by mapping class of one process (Linux), or None if unreadable."""
    try:
        with open('/proc/%d/smaps' % pid, encoding='utf-8', errors='replace') as f:
            return parse_smaps(f.read())
    except OSError:
        return None


def _add(target, values):
    for k, v in values.items():
        target[k] = target.get(k, 0) + v


UNMATCHED = 'unmatched:'


def _role(proc, entry):
    """Role from the process switches (tools.process_tree). A dumped pid that is not in the
    harness's browser tree (or vanished) is kept apart as `unmatched:<trace process name>`,
    so it can never merge silently into a matched role (iteration 08 review R-13)."""
    if proc is not None:
        import psutil  # only the browser CI jobs install it; this module stays importable without
        from tools.process_tree import role
        try:
            return role(proc)
        except psutil.Error:
            pass
    return UNMATCHED + (entry.get('name') or 'unknown')


def unmatched(dump, browser_pids):
    """Number of dumped processes that are not in the harness's browser tree."""
    return sum(1 for pid in ((dump or {}).get('processes') or {}) if pid not in browser_pids)


def attribute(dump, browser_pids, smaps=True):
    """Per-role sums: allocators, totals, smaps classes, heaps, shared regions and remainders.

    `browser_pids` maps pid -> psutil.Process of the browser tree (role from the switches,
    as in tools.process_tree). A dumped pid outside the tree gets the role
    `unmatched:<trace process name>` and no smaps: its /proc entry may be another process
    (pid namespace, reuse), so it is never read. Values are KiB.
    """
    roles = {}
    processes = (dump or {}).get('processes') or {}
    for pid, entry in processes.items():
        proc = browser_pids.get(pid)
        r = _role(proc, entry)
        slot = roles.setdefault(r, {'processes': 0, 'allocators': {}, 'totals': {}, 'smaps': {}, 'pss': 0,
                                    'pss_known': True})
        slot['processes'] += 1
        _add(slot['allocators'], entry['allocators'])
        _add(slot['totals'], entry['totals'])
        classes = smaps_classes(pid) if smaps and proc is not None and not r.startswith(UNMATCHED) else None
        if classes is None:
            slot['pss_known'] = False
        else:
            _add(slot['smaps'], classes)
            slot['pss'] += sum(classes.values())
    for slot in roles.values():
        heaps = sum(slot['allocators'].get(k, 0) for k in HEAPS)
        slot['heaps_kib'] = heaps
        slot['shared_kib'] = sum(slot['allocators'].get(k, 0) for k in SHARED)
        slot['pss'] = slot['pss'] if slot['pss_known'] else None
        footprint = slot['totals'].get('private_footprint_bytes')
        slot['unattributed_footprint_kib'] = None if footprint is None else footprint - heaps
        if slot['pss'] is None:
            slot['anon_pss_kib'] = slot['unattributed_anon_pss_kib'] = None
        else:
            anon = sum(v for k, v in slot['smaps'].items() if k in ANON_CLASSES or k.startswith('anon:'))
            slot['anon_pss_kib'] = anon
            slot['unattributed_anon_pss_kib'] = anon - heaps
        slot['smaps'] = dict(sorted(slot['smaps'].items()))
        del slot['pss_known']
    return dict(sorted(roles.items()))


def renderer_classes(processes, classify, expected):
    """Linux page renderers only. Never persist mapping names, paths or PIDs."""
    from collections import Counter
    totals = Counter()
    seen = 0
    for process in processes:
        if classify(process) != 'renderer':
            continue
        classes = smaps_classes(process.pid)
        if not classes:
            return None
        seen += 1
        for key, kib in classes.items():
            bucket = ('anonymous' if key in ('anon', 'heap', 'stack') or key.startswith('anon:')
                      else 'shared' if key in ('shm', 'memfd') else 'code' if key in ('lib', 'code')
                      else 'other')
            totals[bucket] += kib
    return dict(totals) if seen and seen == expected else None


def renderer_trend(points):
    """Keep missing samples explicit. PSS includes the JavaScript heap."""
    good = [(n, x['renderer_classes_kib']) for n, x in points if x.get('renderer_classes_kib')]
    if not good:
        return None
    groups = sorted(set().union(*(set(row) for _, row in good)))
    return {'cycles': [n for n, _ in good],
            'missing': [n for n, x in points if not x.get('renderer_classes_kib')],
            'series_kib': {k: [row.get(k, 0) for _, row in good] for k in groups},
            'kib_per_100_cycles': {k: slope_per_100([(n, row.get(k, 0)) for n, row in good])
                                   for k in groups} if len(good) >= 3 else None}


def slope_per_100(points):
    """Least-squares slope of (cycle, value) points, per 100 cycles."""
    n = len(points)
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    den = sum((x - mx) ** 2 for x, _ in points)
    return round(100 * sum((x - mx) * (y - my) for x, y in points) / den, 1) if den else None


TRACKED = ('malloc', 'partition_alloc', 'blink_gc', 'v8', 'discardable', 'shared_memory', 'cc', 'skia', 'gpu',
           'font_caches', 'web_cache', 'blink_objects')


def memory_trend(points):
    """Per role (all processes of the role summed): slope per 100 cycles of each tracked
    allocator, the private heaps and shared regions, Chromium's private footprint, PSS,
    anonymous PSS, both remainders and each Linux mapping class, plus their series; None
    without --memory-infra. A sample whose dump failed is left out (the caller lists it, see
    `failed_dumps`) instead of discarding the whole trend (iteration 08 review R-12)."""
    dumps = [(n, d) for n, d in ((n, (x.get('memory_infra') or {}).get('by_role')) for n, x in points) if d is not None]
    if len(dumps) < 2:
        return None
    out = {}
    for r in sorted(set().union(*(set(d) for _, d in dumps))):
        def series(get):
            values = [get(d.get(r)) if d.get(r) else 0 for _, d in dumps]
            return None if any(v is None for v in values) else values
        rows = {'heaps_kib': series(lambda e: e['heaps_kib']), 'shared_kib': series(lambda e: e['shared_kib']),
                'private_footprint_kib': series(lambda e: e['totals'].get('private_footprint_bytes')),
                'unattributed_footprint_kib': series(lambda e: e['unattributed_footprint_kib']),
                'pss_kib': series(lambda e: e['pss']), 'anon_pss_kib': series(lambda e: e['anon_pss_kib']),
                'unattributed_anon_pss_kib': series(lambda e: e['unattributed_anon_pss_kib'])}
        for a in TRACKED:
            rows['allocator.' + a] = series(lambda e, a=a: e['allocators'].get(a, 0))
        subs = sorted(set().union(*(set((d.get(r) or {}).get('allocators') or {}) for _, d in dumps)) - set(TRACKED))
        for a in subs:
            rows['allocator.' + a] = series(lambda e, a=a: e['allocators'].get(a, 0))
        for c in sorted(set().union(*(set((d.get(r) or {}).get('smaps') or {}) for _, d in dumps))):
            rows['smaps.' + c] = series(lambda e, c=c: e['smaps'].get(c, 0))
        slopes = {k: slope_per_100([(n, v) for (n, _), v in zip(dumps, vals)]) for k, vals in rows.items() if vals is not None}
        out[r] = {'processes': [(d.get(r) or {}).get('processes', 0) for _, d in dumps],
                  # sub-allocator slopes only where they move (at least 64 KiB per 100 cycles)
                  'per_100_cycles': {k: v for k, v in slopes.items()
                                     if k.split('.')[0] != 'allocator' or k.count('.') == 1 or abs(v or 0) >= 64},
                  'series': {k: v for k, v in rows.items() if v is not None and k.count('.') <= 1}}
    return out


def failed_dumps(points):
    """Cycles of the samples that asked for a memory dump and did not get one."""
    return [n for n, x in points if 'memory_infra' in x and not (x['memory_infra'] or {}).get('by_role')]
