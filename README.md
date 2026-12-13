# textstats — CI/CD lab with GitHub Actions

A small, dependency-free Python application plus a GitHub Actions pipeline that
builds, tests and deploys it on every push to `main`.

The application prints deterministic word statistics for a text file. Keeping
it dependency-free is deliberate: the pipeline needs no package installation,
so a run is reproducible from the commit alone.

## Structure

```text
.
├── .github/
│   ├── actions/setup-app/action.yml   # reusable composite step (Python + version)
│   └── workflows/ci-cd.yml            # build → test → deploy
├── app/
│   ├── __init__.py                    # __version__ lives here
│   ├── cli.py                         # python -m app.cli FILE
│   └── textstats.py                   # pure analysis functions
├── docs/pipeline.md                   # one-page explanation of the pipeline
├── samples/sample.txt
└── tests/
    ├── test_cli.py                    # process-level behaviour (exit codes, stdout)
    └── test_textstats.py              # unit behaviour of the pure functions
```

## Local usage

```bash
python3 -m app.cli samples/sample.txt          # human-readable report
python3 -m app.cli samples/sample.txt --json   # machine-readable report
cat samples/sample.txt | python3 -m app.cli -  # read stdin
python3 -m unittest discover -s tests -t .     # run the suite (14 tests)
```

Exit codes: `0` success, `2` invalid input (missing file, `--top` out of range).

## Pipeline stages

| Stage | Job | What it does |
| --- | --- | --- |
| Build | `build` | byte-compiles `app` and `tests`, packages `dist/app.zip`, records its SHA-256, uploads the artefact |
| Test | `test` | matrix over Python 3.11/3.12/3.13; unpacks the artefact and runs the suite **against the artefact** |
| Deploy | `deploy` | runs only on `push` to `main`, waits for build+test, publishes the artefact as a GitHub Release inside the `production` environment |

Details and design rationale: [`docs/pipeline.md`](docs/pipeline.md).
