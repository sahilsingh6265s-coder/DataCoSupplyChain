# DataCo — Customer Experience & Product Analytics

An independent extension to the original supply-chain notebook. Open `dashboard.html` directly in a browser; no API keys or server required. Interactive RICE and what-if calculations use explicit assumptions. Historical results use the supplied 180,519-line DataCo dataset, not Park+ data.

## Reproduce
Install Python and pandas, then run `python analyze.py path/to/DataCoSupplyChainDataset.csv.zip` (or uncompressed CSV), followed by `python build_dashboard.py`. The first script checks order metadata consistency, deduplicates orders and computes reliability and repeat-purchase cohorts. The second embeds aggregate results into the dashboard. Raw customer data is not included.

## Product decisions
Investigate First Class delivery promise calibration (highest eligible late rate) and Standard Class operational bottlenecks (largest late-order volume). Do not infer customer churn from delivery flags; observed repeat rates are similar. The dashboard includes a prioritisation worksheet, hypothetical cost scenario, and a proposed A/B test with guardrails. No feature was deployed and no causal business impact was measured.