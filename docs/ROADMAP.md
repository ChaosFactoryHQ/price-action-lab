# Roadmap

| Phase | Scope | Completion milestone |
| --- | --- | --- |
| 0 | Project foundation | Package boundaries, agent rules, research documentation, fixtures, and CI |
| 1 | Historical data and interactive candlestick dashboard | Validate and load a versioned historical dataset, aggregate supported timeframes, and chart candles with EMA(20) |
| 2A | Formal bar-counting specification | Review the H/L transition rules, trigger timing, ambiguity and synthetic cases |
| 2B | Deterministic bar-counting engine | Verify versioned H1–H4 and L1–L4 events, extended counts, reset categories and cutoff invariance against independent fixtures |
| 2C | Interactive pattern analysis and verification | Inspect chart overlays, qualify retrospective context, persist manual reviews and export results |
| 3 | Backtesting and order simulation | Validate causal order timing, costs, conservative intrabar fills, position sizing, and performance outputs |
| 4 | Market context recognition | Specify and test swing structure, trend classification, and contextual patterns |
| 5 | Automated quantitative research | Run reproducible experiments with recorded trials, chronological splits, and uncertainty estimates |
| 6 | Interactive historical trading simulator | Replay historical data bar by bar with simulated orders and positions |
| 7 | Autonomous AI-assisted research agents | Support approved hypothesis generation, experiment execution, independent review, and reporting |
| 8 | Live market analysis and alerts | Validate timestamped analysis and alerts against an approved feed |

Phase 2 covers bar counting in explicitly qualified context. Automatic trend and range
qualification and other pattern families are future work. [Phase 2 specification](phase-2a/BAR_COUNTING.md)
