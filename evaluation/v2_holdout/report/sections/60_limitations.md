## Limitations

### Causal interpretation

The estimates are ITT effects of assignment only if `segment` was randomly assigned. The project does not document the assignment mechanism, and the observed balance table cannot establish random assignment. If assignment was not random, the estimates are associational contrasts rather than causal effects.

There is no compliance or exposure data. The analysis therefore cannot estimate the effect of opening, reading, or receiving an e-mail; it estimates the effect of being assigned to a campaign. There is also no information on interference between customers or on outcome measurement windows.

<!-- claim:C12 -->
The causal interpretation depends on random assignment, consistency, no interference, inclusion of all randomized rows, and stable outcome measurement. Those assumptions are plausible for an e-mail campaign but are not verified by this file. The absence of a customer identifier also means one-row-one-person is unverified, and exact duplicates may be copied records or distinct people with identical attributes.
<!-- /claim -->

### Statistical and data limitations

- The primary analysis retains exact duplicates. The deduplicated sensitivity preserves direction and approximate magnitude, but it changes the target population and is not a corrected estimate.
- The spend distribution is zero-inflated and heavy-tailed. The mean-spend estimate is sensitive to a small number of positive-spend observations, and the frozen tail analyses do not provide usable robustness evidence.
- Confidence intervals are per-comparison 95% intervals, not simultaneous intervals. Holm adjustment controls the family-wise error rate for the six p-values but does not widen the intervals.
- The adjusted model is secondary and includes both `history` and `history_segment`; collinearity may affect its standard errors.
- The permutation p-values have resolution limited by the number of permutations and are not Holm-adjusted.
- No subgroup or heterogeneity analysis was pre-specified; none is reported.
- The claim review is agent self-review. No independent human or AI reviewer was used, so the review is not independent verification.

### Business interpretation

Spend is a revenue-like outcome, not a measure of profitability. The file contains no cost-of-goods, campaign-cost, or margin data, so no ROI or cost-recovery threshold can be computed. A positive mean-spend effect does not imply a positive financial return.

<!-- claim:C13 -->
The results describe this file's randomized rows and are not necessarily transportable to other customers, periods, or populations. Scaling any spend estimate to a larger population requires assumptions about representativeness, campaign costs, and customer response that are not supported by this dataset.
<!-- /claim -->
