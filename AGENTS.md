# Agent instructions

- Keep modules focused and dependencies explicit. Separate ingestion, research logic, simulation, and presentation.
- Add automated tests for all significant functionality and regressions. Use independent validation for research-critical logic.
- Prevent look-ahead bias and future data leakage. Track when observations and derived signals become available. Fit transformations only on the training data available at the time.
- Control survivorship bias where applicable. Use point-in-time universes and include delisted instruments where the research question requires them. Document coverage gaps.
- Model applicable commissions, fees, spreads, slippage, and financing costs. State and test execution assumptions.
- Resolve ambiguous intrabar execution conservatively. Record the ambiguity and test sensitivity to admissible outcomes.
- Keep training, validation, and out-of-sample test periods separate. Freeze choices before evaluating the holdout.
- Record reproducible experiments with dataset versions, code revisions, configuration, parameters, seeds, and execution assumptions.
- Log unsuccessful, inconclusive, and successful experiments. Control overfitting and multiple-testing bias by tracking all trials and defining selection and evaluation criteria up front.
- Never fabricate market data or research results. Label synthetic data explicitly and restrict it to tests and demonstrations.
- Formally specify and independently test pattern definitions before using them in financial research.
- Document material architectural decisions in `docs/DECISIONS.md` and research decisions with the experiment record.
- Work autonomously within approved scope. Run appropriate checks, investigate failures, and correct implementation errors. Follow `docs/AGENT_WORKFLOW.md` for responsibilities and handoffs.
- Obtain explicit approval before live trading, broker connections, financial transactions, paid services, external uploads, credential access, unrestricted system access, or modifications outside this repository.
- Obtain approval before pushing, merging, or publishing.
