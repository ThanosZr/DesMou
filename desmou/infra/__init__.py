"""DesMou's infrastructure service (track G, G2; USER D322): what needs a server, run on the School's machine.

``python -m desmou.infra serve --data DIR`` serves ``/.well-known/desmou-infra.json`` and the grade
statistics (``/grades/v1/index.json``, ``/grades/v1/courses/<n>.json``) as static JSON with ETags;
``python -m desmou.infra collect --data DIR --incoming DIR`` validates and merges the aggregates put
in a folder (the School's feed, a teacher's published figures, a reviewed contribution) and writes
them atomically, without the distribution of any exam with fewer than 10 participants.
``docs/DESMOU_INFRA.md`` says how its administrator installs and schedules it.
"""
