"""The Mplas Git workflow inside DesMou (T008/T009, USER D135): roles, solution states, the
submission of a document as a pull request, the coordinator's confirmation key and the Forum post.

Pure parts (no I/O): ``model`` (roles file, the state of a pull request from GitHub's own
records), ``key`` (the confirmation key and its check), ``package`` (what a submission sends),
``forum`` (the Forum post), ``sandbox`` (the files of the sandbox repository). The network parts
(``github``: the REST adapter; ``auth``: device code / token sign-in and the OS keyring) run only
in the Python backend, never in the page, and only towards GitHub's own hosts.

The rules are enforced by GitHub (protection rules, required reviews, code owners); DesMou reads
GitHub's records to show the state and to compute the key, so an approval counts wherever it was
made (DesMou, github.com, GitHub Mobile) and nothing depends on DesMou's own UI alone.
"""
