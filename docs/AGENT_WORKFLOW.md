# Agent workflow

| Responsibility | Expected output |
| --- | --- |
| Lead architecture and coordination | Define scope and interfaces, maintain the decision record, and reconcile handoffs |
| Market data engineering | Deliver validated, versioned datasets and provenance |
| Pattern recognition | Specify causal rules, implement detectors, and supply annotated examples |
| Strategy development | Define trading hypotheses, order intent, and strategy parameters |
| Quantitative research | Predefine evaluation, run experiments, and record all outcomes |
| Independent testing and validation | Review assumptions and independently verify timing, execution, and results |
| Dashboard development | Deliver charts and replay controls through application interfaces |
| Research reporting | Report findings, uncertainty, limitations, and reproducibility inputs |

Each approved task should identify its owner, intended outcome, interfaces, data and code versions where relevant, and validation criteria. Agents work autonomously within that scope, run checks, investigate failures, and resolve defects before handing off changes.

Handoffs should include changed files or artifacts, assumptions, actual test results, and open issues. An independent reviewer should validate research-critical changes before they enter a financial experiment. Follow the approval boundaries in `AGENTS.md` for external actions and publication.
