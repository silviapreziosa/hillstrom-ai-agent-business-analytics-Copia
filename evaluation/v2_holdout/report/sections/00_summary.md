# Intention-to-Treat Effects of Men's and Women's E-Mail

## Summary

This report estimates the intention-to-treat (ITT) effects of assignment to Men's E-Mail or Women's E-Mail, versus No E-Mail, on visit probability, conversion probability, and mean spend per randomized row. The analysis uses all {{audit.n_rows}} rows in the frozen dataset and retains exact duplicates in the primary analysis. The confirmatory family is six two-sided tests with Holm control of the family-wise error rate at {{meta.alpha}}.

<!-- claim:C01 -->
Assignment to both campaigns increased visit probability, conversion probability, and mean spend relative to No E-Mail, and all six Holm-adjusted p-values are below {{meta.alpha}}. Under the assumption that `segment` was randomly assigned, these are ITT effects of assignment.
<!-- /claim -->

<!-- claim:C02 -->
The direct Men's-versus-Women's contrast is secondary and unadjusted. Men's E-Mail had a higher visit probability than Women's E-Mail, while the conversion and spend contrasts are compatible with no difference. The campaign comparison is not part of the confirmatory family.
<!-- /claim -->

The main caveats are that the assignment mechanism is not documented in the project, there is no customer identifier, exact duplicates are present, the measurement window is unknown, and spend is a revenue-like outcome rather than profit. These issues are developed in the limitations section.
