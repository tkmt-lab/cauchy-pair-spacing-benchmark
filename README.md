# A spacing benchmark for a pair of Cauchy windows

[日本語の手順](public/README.md) · [数式と出典](public/edition/PAPER.md) · [Problems](public/claims.json) · [Answers](public/answers.json)

How far apart should two Cauchy windows be if their relative weights may vary? Suppose both have half-width at half-maximum $\tau$. Put their centers at $-\tau d$ and $+\tau d$. The right window carries a fraction $p$ of the total mass and the left one carries the rest. The mass sums to one.

For each $0\le d\le2$, take the largest Fisher information for a common translation over $2/5\le p\le3/5$. Choose $d$ to minimize that maximum. The reference answer puts the **distance between the centers** between $1.927436806\,\tau$ and $1.927436808\,\tau$. The file `reader.tsv` gives the corresponding half-distance in units of $\tau$ as `d_min`.

## Reproduce

Use Python 3.12 with its standard library. From the repository root, run

```sh
python3 -B reproduce.py
```

The script checks the file digests, matches the 24 problem IDs to the answer IDs, and regenerates the four tables together and separately in a temporary directory. It compares the bytes, prints the equal-width results, and removes its temporary output. It needs no network connection. An unchanged copy of `public/` is required.

## Keep a copy of the tables

To work with the generated data, choose an empty or unused output directory outside `public/`. From the repository root, run

```sh
cd public
python3 -B reader/generate.py --tree . --out ../tables-out
python3 -B reader/generate.py --tree . --out ../tables-out --verify-only
```

| File | Rows | What to look for |
|---|---:|---|
| `reader.tsv` | 5 | Rational bounds at the optimum and exact values at three fixed half-distances |
| `numbers.tsv` | 45 | Values in the three summary tables, with units and the type of numerical evidence |
| `sections.tsv` | 40 | Finite-precision comparisons at five width differences |
| `edition.tsv` | 20 | Reference titles, editions, equation numbers and links |

## Compare an answer

Pick an ID in [claims.json](public/claims.json) and read its input ranges, order of optimization and exclusions. Look up the same ID in [answers.json](public/answers.json). Compare quantities in the same units. For example, the two centers coincide at $d=0$. In the equal-width case the dimensionless location information is then exactly $1/2$, regardless of $p$. At the optimum it lies in $[0.299713927,0.299713928]$. Divide by $\tau^2$ for the information in physical units.

The [Japanese mathematical notes](public/edition/PAPER.md) also distinguish choosing a spacing for known widths from choosing one before a width mismatch is known. The latter comparison uses excess information relative to the best spacing at that mismatch. The half-widths are $\tau(1-\varepsilon)$ on the left and $\tau(1+\varepsilon)$ on the right, with $|\varepsilon|\le 1/100$.

The benchmark concerns translation of both centers together. It does not estimate the weight or the separation from data. Its bounds apply on the stated domains. The finite-precision rows illustrate individual cases. Reproducing the tables does not verify every analytic argument in the notes.

## Sources and citation

The [source index](public/data/sources.tsv) links the equations to their authors' manuscripts. We thank Flanagan, Fewster and Hollands for the fixed-window bounds, Bobkov, Chistyakov and Götze for convexity under mixing, and Chyzak and Nielsen for the Cauchy integral formulas. The tables contain calculations for this benchmark and bibliographic pointers. The original articles remain at their cited sources.

Please cite Tatsuhiko Takimoto, *A spacing benchmark for a pair of Cauchy windows*, version 1.0.0, using [CITATION.cff](CITATION.cff). AI tools assisted with derivations, checks and drafting. The author is responsible for the release.

The [license notice](LICENSE) covers the original data and text under CC BY 4.0 and the software under Apache 2.0.
