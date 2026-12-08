# Research methodology

1. Register the hypothesis, instrument universe, date ranges, execution assumptions, evaluation metrics, and success criteria before running trials. Track variants and parameters, including discarded trials.
2. Record source and dataset version, venue, instrument identifiers, time zone and session rules, adjustment policy, and known coverage gaps. Use point-in-time constituents and delisted instruments where applicable.
3. Use chronological training, validation, and final out-of-sample periods. Review boundary leakage from overlapping labels and use an appropriate gap where needed. Fit transformations on training data only and freeze strategy choices before holdout evaluation.
4. Evaluate signals from observations available at decision time. Model order eligibility and fills separately. Include applicable fees, spread, slippage, and financing. Use a conservative documented rule when OHLC bars cannot resolve order sequence, and test sensitivity to alternative admissible fills.
5. Compare against a relevant baseline. Report sample sizes, uncertainty, drawdowns, and cost sensitivity. Account for dependence in observations and multiple testing when evaluating whether results are credible.
6. Archive all outcomes with a code revision, dataset identifier, parameters, seed where applicable, environment details, assumptions, metrics, and limitations. Mark working-tree experiments with the source snapshot needed for reproduction.

Use explicitly labelled synthetic fixtures for software verification. Historical market claims require sourced market data and reproducible results.
