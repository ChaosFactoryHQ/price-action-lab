# Price Action Lab

Price Action Lab is a Python project for investigating price action hypotheses inspired by Al Brooks's methodology. Its goals are reproducible historical research, backtesting, and trading simulation. Profitability is an empirical question for each hypothesis.

Phase 0 provides importable package namespaces, documentation, synthetic fixture tests, and CI configuration. The component namespaces reserve places for future implementations. Historical ingestion, charts, indicators, pattern detection, simulation, and research automation are planned in the [roadmap](docs/ROADMAP.md).

## Development

Use CPython 3.10.11. On Apple Silicon, run `python3 -c 'import platform; print(platform.machine())'` to confirm the interpreter reports `arm64` for native execution. From the repository root, create a local environment and install the pinned development tools from PyPI.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://pypi.org/simple -r requirements-dev.txt
python -m pip install --no-build-isolation --no-index -e '.[dev]'
python -m pip check
python -m ruff check .
python -m ruff format --check .
python -m pytest
```

The foundation tests can also run with the standard library.

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

## Project documents

- [Vision](docs/VISION.md) and [roadmap](docs/ROADMAP.md)
- [Architecture](docs/ARCHITECTURE.md) and [decision record](docs/DECISIONS.md)
- [Pattern definitions](docs/PATTERN_DEFINITIONS.md) and [research methodology](docs/RESEARCH_METHODOLOGY.md)
- [Agent instructions](AGENTS.md) and [agent workflow](docs/AGENT_WORKFLOW.md)
