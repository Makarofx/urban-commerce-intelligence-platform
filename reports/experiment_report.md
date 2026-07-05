# Experiment Evaluation Report

Experiment: `marketing_ab`
Decision: **ship**

| Variant | Users | Conversions | Conversion Rate |
|---|---:|---:|---:|
| psa | 23524 | 420 | 0.0179 |
| ad | 564577 | 14423 | 0.0255 |

| Metric | Value |
|---|---:|
| Control conversion rate | 0.0179 |
| Treatment conversion rate | 0.0255 |
| Absolute uplift | 0.0077 |
| Relative uplift | 0.4309 |
| p-value | 0.0000 |
| 95% CI lower | 0.0060 |
| 95% CI upper | 0.0094 |

Business interpretation: treatment conversion is higher and statistically significant at the configured alpha, so the recommendation is `ship` (absolute uplift 0.0077, p-value 0.0000).

Sample-size note: observed variant cells are large enough for the normal approximation used here, but production launches should still be paired with a pre-test power analysis and guardrail metrics.

Method note: statistical significance is evaluated with a two-proportion z-test. The decision rule is intentionally conservative for interview discussion.
