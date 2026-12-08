# Architecture and research decisions

## Phase 0 Python and tooling

Use the installed CPython 3.10.11 locally. Package metadata sets Python 3.10 as the minimum. The setuptools backend floor supports modern editable installs used in the development setup. Pytest 8 and Ruff 0.x are selected with Python 3.10 in scope, and the Ruff target is explicitly set to Python 3.10. The package declares compatible tool ranges. Local development and CI install exact toolchain and dependency versions from `requirements-dev.txt` and then build with those installed tools. CI's resolved Python patch, runner image revisions, and wheel hashes remain outside those dependency pins.

Hosted CI uses the `ubuntu-24.04` runner label and the `3.10` Python selector. The explicit Ubuntu release avoids future changes to the `ubuntu-latest` label. The minor-version selector lets GitHub Actions choose an available patch for that runner after Python 3.10.11 could not be provisioned on Ubuntu 26.04 x64. Checkout and Python setup both use v7, which runs on Node.js 24. [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [Checkout v7](https://github.com/actions/checkout/blob/v7/action.yml) · [Setup Python v7](https://github.com/actions/setup-python/blob/v7/action.yml)

Phase 0 uses only the standard library at runtime. Its tests use unittest assertions and are discoverable by both unittest and pytest, allowing a local test run before dependency installation.

## Module boundaries and fixtures

Use a source-layout modular package so dashboard code and market-data adapters can evolve independently of research and simulation. Define implementation contracts as each phase needs them. Use hand-authored CSV fixtures to verify bar shape and chronology without any provider dependencies. Fixture timestamps identify bar close in UTC. Future ingestion must separately represent when a bar became available.

## Phase 1 historical data and dashboard

Use explicit, versioned schedules rather than inferred weekday hours. Python's `zoneinfo` uses the operating system's IANA timezone database on supported macOS and Linux environments. Calendar snapshots preserve the resolved UTC boundaries and separate absent observations from scheduled closures. Add an exchange-calendar adapter only after selecting and validating a real venue and data source. The [OHLCV contract](OHLCV_CONTRACT.md) defines cutoff, gap, and vintage behavior.

Use immutable, checksummed local JSON snapshots for bounded datasets. Keep ingestion format independent of storage, so approved Parquet and CSV inputs share identical validation. Defer DuckDB until there is a workload that needs analytical queries on larger data. The dashboard view takes explicit time and annotation inputs and can be reused for replay. The EMA is a pure standard-library calculation.

| Dependency | Python 3.10 assessment and selection |
| --- | --- |
| Streamlit | Select 1.64.0 for the local UI and AppTest. This release supports Python 3.10. [PyPI metadata](https://pypi.org/project/streamlit/1.64.0/) |
| Plotly | Select 6.8.0 for charts and drawing controls. It supports Python 3.10. [PyPI metadata](https://pypi.org/project/plotly/6.8.0/) |
| PyArrow | Select 24.0.0 for Parquet. CPython 3.10 wheels are published for Apple Silicon macOS 12+ and glibc Linux x86-64. This version satisfies Streamlit's declared range. [PyPI wheels](https://pypi.org/project/pyarrow/24.0.0/) · [Streamlit dependencies](https://github.com/streamlit/streamlit/blob/1.64.0/lib/pyproject.toml) |
| Pandas and NumPy | Pin Pandas 2.3.3 and NumPy 2.2.6 as compatible Streamlit dependencies. Core data and EMA code use the standard library. [Pandas metadata](https://pypi.org/project/pandas/2.3.3/) · [NumPy metadata](https://pypi.org/project/numpy/2.2.6/) |
| DuckDB | A 1.4.4 build is available for Python 3.10. Deferred until there is a storage or query requirement. [PyPI metadata](https://pypi.org/project/duckdb/1.4.4/) |
| exchange-calendars | Version 4.13.4 declares Python 3.10 support. Deferred until a real exchange adapter is needed. [PyPI metadata](https://pypi.org/project/exchange-calendars/4.13.4/) |

CI retains the core checks, then installs the dashboard extra with the development constraints and reruns pytest with the integration modules available. The core and integration suites have passed locally on Apple Silicon with CPython 3.10.11. Chrome checks at 1440×800 and 1024×720 verified the dashboard layout and that trend lines and zoom survive toggling the EMA.

## Phase 1 limitations and follow-up

- The demo uses fictional data and schedules. Before research use, validate an approved historical provider and venue calendar, including outages, revisions, availability timestamps, adjustment policy, and volume units.
- The normalized contract accepts finalized one-minute bars for positive-price instruments and whole-number volume. Versioned JSON snapshots and in-memory processing are intended for bounded datasets. Evaluate indexed or columnar storage when larger datasets require it.
- Chart zoom and trend lines are in-memory browser state. Reloading the page clears them. Persistent drawings and replay controls can build on the chart's cutoff-aware view interface.
- The dashboard's direct dependencies have exact pins. Its additional transitive dependencies are resolved at installation. Record a fully resolved environment for reproducible research runs.

## Phase 2B bar-counting engine

Use one directional state machine over scheduled slots and explicit context events. The detector is a pure replay interface with immutable, versioned output. First-observed revisions are authoritative for a run and later changes are recorded separately. Emit structural, entry-evidence, ambiguity and reset events independently, including on a bar which both qualifies as an attempt and closes through an enabled anchor. Limit standard display labels to 1–4 and retain raw ordinals and successive-attempt relations.

Default to one next scheduled slot for candidate eligibility, no anchor automation, no assumption about equal-time ordering and no assumed processing latency. Availability quality is explicit and unknown historical availability requires a conservative receipt. The detector operates independently of Streamlit and Plotly. The [bar-counting specification](phase-2a/BAR_COUNTING.md) records the transition rules, unresolved research policies and implementation limits.


## Phase 2C dashboard verification

The dashboard calls the Phase 2B detector through a snapshot adapter. It uses the
existing schedule to bind events to UTC candle IDs. Plotly uses compressed display
coordinates only for rendering. Labels, generic structural markers, candidate and
entry evidence, ambiguity, and resets can be controlled independently. The supplied
15-minute workshops explicitly assume their synthetic opening and receipt order.

Manual qualification is a distinct retrospective replay. Edits are versioned by
dataset fingerprint and timeframe. The latest covering edit provides context, and
a change of edit starts a fresh correction. A manual run's event availability is
bounded below by the recorded edit time and it does not claim historical trigger
eligibility. CSV and JSON carry context, policy settings and a policy fingerprint
alongside detector and dataset versions.

The local SQLite ledger is append-only through the application's write API. Generated
events are recomputed and review records retain the original proposal, decision,
reason, timestamps and supersession link. Changing context or detector inputs creates
a new run identity, so earlier reviews remain visible in history without counting
as current decisions. The ledger serves a local workstation. Reviewer identities,
independent adjudication, shared synchronization, and manual review overlays on the
price chart remain future work.

## Phase 2 limitations

- The detector requires explicit qualification and correction boundaries. Automated trend or range recognition, wedges, double tops and double bottoms remain outside the implemented scope. Alternative anchor, ambiguity and candidate-window policies are research variants.
- OHLC cannot establish the order of both strict extremes within an outside bar or precise intrabar timing. The detector preserves ambiguity and independently supported threshold observations. The synthetic workshop's timing is assumed. Retrospective manual context cannot establish historical eligibility, and a trigger observation does not establish a fill.
- Real-provider availability, corrections, venue calendars, and tick metadata require validation before historical execution research. Phase 2 currently replays a bounded snapshot from its inputs for each run and has no persisted incremental checkpoint.
- The SQLite ledger is local to one workstation. Manual reviews remain in history without changing the detector or replacing its chart annotations. Reviewer identities, blind review and adjudication workflows remain future work. Zoom and trend lines are browser-tab state.
- Phase 2 contains no order simulation, performance evaluation, or profitability estimates.
