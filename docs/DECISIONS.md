# Architecture and research decisions

## Phase 0 Python and tooling

Use the installed CPython 3.10.11 locally. Package metadata sets Python 3.10 as the minimum. The setuptools backend floor supports modern editable installs used in the development setup. Pytest 8 and Ruff 0.x are selected with Python 3.10 in scope, and the Ruff target is explicitly set to Python 3.10. The package declares compatible tool ranges. Local development and CI install exact toolchain and dependency versions from `requirements-dev.txt` and then build with those installed tools. CI's resolved Python patch, runner image revisions, and wheel hashes remain outside those dependency pins.

Hosted CI uses the `ubuntu-24.04` runner label and the `3.10` Python selector. The explicit Ubuntu release avoids future changes to the `ubuntu-latest` label. The minor-version selector lets GitHub Actions choose an available patch for that runner after Python 3.10.11 could not be provisioned on Ubuntu 26.04 x64. Checkout and Python setup both use v7, which runs on Node.js 24. [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [Checkout v7](https://github.com/actions/checkout/blob/v7/action.yml) · [Setup Python v7](https://github.com/actions/setup-python/blob/v7/action.yml)

Phase 0 uses only the standard library at runtime. Its tests use unittest assertions and are discoverable by both unittest and pytest, allowing a local test run before dependency installation.

## Phase 1 dependency selection

Pandas, NumPy, Plotly, Streamlit, DuckDB, and Parquet support are planned. Verify each candidate's Python requirement, platform wheels for local macOS and CI Linux, and shared dependency constraints before selecting versions. Verify Parquet round-tripping through the chosen storage path before deciding whether a separate package such as PyArrow is needed. Record resolved versions with the first reproducible dataset and experiment environment.

## Module boundaries and fixtures

Use a source-layout modular package so dashboard code and market-data adapters can evolve independently of research and simulation. Define implementation contracts as each phase needs them. Use hand-authored CSV fixtures to verify bar shape and chronology without any provider dependencies. Fixture timestamps identify bar close in UTC. Future ingestion must separately represent when a bar became available.
