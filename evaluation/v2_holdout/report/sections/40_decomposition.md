## Descriptive spending decomposition

The difference in mean spend per randomized row can be written as an arithmetic identity using the conversion probability \(p\) and mean spend among converters \(m\). Two orderings are reported because the split depends on which basket is used to value the conversion change.

| Treatment | Ordering | Total difference | Conversion part | Basket part | Conversion share | Basket share |
|---|---|---:|---:|---:|---:|---:|
| Mens E-Mail | A | {{decomp.mens.A.total}} | {{decomp.mens.A.conversion_part}} | {{decomp.mens.A.basket_part}} | {{decomp.mens.A.conversion_share}} | {{decomp.mens.A.basket_share}} |
| Mens E-Mail | B | {{decomp.mens.B.total}} | {{decomp.mens.B.conversion_part}} | {{decomp.mens.B.basket_part}} | {{decomp.mens.B.conversion_share}} | {{decomp.mens.B.basket_share}} |
| Womens E-Mail | A | {{decomp.womens.A.total}} | {{decomp.womens.A.conversion_part}} | {{decomp.womens.A.basket_part}} | {{decomp.womens.A.conversion_share}} | {{decomp.womens.A.basket_share}} |
| Womens E-Mail | B | {{decomp.womens.B.total}} | {{decomp.womens.B.conversion_part}} | {{decomp.womens.B.basket_part}} | {{decomp.womens.B.conversion_share}} | {{decomp.womens.B.basket_share}} |

<!-- claim:C08 -->
The decomposition is a descriptive arithmetic identity: in each row the conversion and basket parts sum to the total spend difference. The shares depend on the ordering, so the split should not be read as a unique causal decomposition. Conversion is a post-treatment outcome, and the components do not identify a mechanism.
<!-- /claim -->

For Men's E-Mail, the conversion part is the larger component under both orderings. For Women's E-Mail, the conversion part is larger under Ordering A and the basket part is larger under Ordering B, which illustrates the ordering dependence. These statements describe the arithmetic, not causal mediation.
