# Reproducing the mortgage selection bounds

The numerical record is [REPRODUCED.txt](REPRODUCED.txt). Use an unmodified copy of tag v1.0. Run the commands below from the repository root with Python assertions enabled. No account, borrower file or live connection is needed for the paper calculations.

## Fast independent checks

Tested on 64-bit Windows with CPython 3.12.14. These commands use the standard library.

```sh
python -B code/line.py
python -B code/verify.py
python -B code/witness.py --audit
python -B code/report.py
```

The first program recomputes a single-date bound of $49,621,800,000 from the two numeric input files. The verifier checks the input digests, verifies the complete collection of 377 price vectors and compares the recurrence with exhaustive binary path enumeration on 5,460 small instances. The witness audit reconstructs all 20 sample histories from integer counts and the original two-size rule. The last command writes the six CSV result tables and checks signs and compatibility. Keep a second copy of the release for comparison.

## Discover the prices and the integer histories again

Use a clean environment with the [recorded numerical versions](requirements.txt). For a cold run, copy only the code and data directories plus requirements.txt to an empty directory. In that directory run

```sh
python -m pip install -r requirements.txt
python -B code/solve.py
python -B code/verify.py
python -B code/witness.py
python -B code/witness.py --audit
python -B code/report.py
python -B code/line.py
```

The optimization runs take several minutes. The two discovery commands create the results directory and replace certificates.json and histories.json there. Different optimizers can select different optimal prices or different feasible histories. The exact checks use the stored integers. No primal optimality, tolerance or statistical claim is inferred from solver status. Equivalent re-solves may give a different pair of examples. To reproduce the printed examples exactly, audit the archived histories.

## Source and rights

We use the [Federal Housing Finance Agency public aggregate mortgage statistics](https://www.fhfa.gov/data/nmdb), September 30, 2026 release, accessed December 18, 2026. The [source manifest](data/sources.json) gives both public URLs, the member names, compressed-file digests and the derived table digests. See the [field definitions](https://www.fhfa.gov/document/d/nmdb/nmdb-aggregate-statistics-data-dictionary-technical-notes-2026q1.pdf) on pp. 3–6 and 11–14. Only public numerical aggregates are included. We use no proprietary credit bureau records, restricted files, agency logos or seals. See [agency website policy](https://www.fhfa.gov/about/fhfa-policies/website-privacy-policy) for its guidance on public materials and third-party rights. FHFA and NMDB are federally registered trademarks of the Federal Housing Finance Agency. This independent research has no agency affiliation or endorsement.

The two original archives are distributed by the agency at rolling addresses. Optional verification downloads about 81 MB, verifies both files against the frozen version and compares the extracts byte for byte.

```sh
python -B code/extract.py archives --download
```

For an offline source check, provide the two original ZIP files with their published filenames in the archives directory and omit the download flag. If the agency replaces an archive, the check stops before using the changed series. The frozen numerical inputs remain usable. A byte-mismatched archive is never silently substituted. The source check uses LF line endings and the repository disables end-of-line conversion.

## Units and field mapping

- [Originations](data/origins.csv) contain 3,360 rows. January 1998 through December 2025, 336 months for the United States and each of nine Census divisions. TOT_ORIG is in thousands, TOT_LOANAMT in millions of initial dollars, AVE_LOANAMT in thousands of initial dollars.
- [Stocks](data/stocks.csv) contain 520 rows. March 2013 through December 2025, 52 quarter-ends per geography. TOT_LOANS is in thousands and TOT_LOANAMT is in billions of original dollars of active loans. AVE_AGE_LOAN is in months. The four PCT_TENURE fields are percentages by count with cutoffs of 48, 84 and 120 months.
- The input filter is All Mortgages, VALUE1, unsuppressed. The two TOT_LOANAMT scales differ. The stock VALUE2 field uses unpaid principal for weighting and is excluded. No mortgage is assigned to a particular cause of termination.
- Division codes are DENC East North Central, DESC East South Central, DMA Middle Atlantic, DMTN Mountain, DNE New England, DPAC Pacific, DSA South Atlantic, DWNC West North Central and DWSC West South Central.
- Each geography is a separate calculation. National examples do not impose the division margins and vice versa. The constructed records are mathematical witnesses for the selected aggregates, with two initial sizes in each month and no pre-1998 loans.

## Audit map

The model uses expanded loans and cents. For each target the verification subtracts an upper allowance for all observed original principal, including that of legacy loans. The month-by-month objective uses a conservative lower price. The numeric optimization works in thousands of loans and thousands of dollars per loan. Integer row multipliers are stored in units of one hundred-millionth of a cent. Dividing integer_bound by 10^19 gives billions of dollars before averaging targets.

In each certificate the specification gives the geography, terminal date, observation frequency and any departures from the defaults in model.py. The date rows store multipliers for total headcount, the upper age moment and each consecutive union of age groups. A row named in02 for example charges the definitely-inside count in the first two groups. A row named near24 uses the possibly-inside count in the last two. A null fee requires monotone paths. Other fees are dollars per unit of upward change. The checker recalculates the cheapest prefix or the cheapest binary path of each vintage.

In histories.json the two arrays at each geography have suffix a and b. Each dated vector holds interleaved low and high counts by origination month starting in January 1998, before the expansion of twenty. The function pair in witness.py reconstructs the common initial book exactly, including the rule for ties. The checker uses rational arithmetic for survivor means and signs. No identifiers are needed.

| Output | Reading |
|---|---|
| [geography](results/geography.csv) | Table 2. Baseline bounds by geography and history, plus quarterly sensitivities. |
| [bounds](results/bounds.csv) | Tables 2 and 3. Decimal floors of aggregate certificates. Single, years and quarters change prior reports. Eight averages 2020–21 quarter stocks. |
| [year_ends](results/year_ends.csv) | Figure 1. Every year-end uses December reports through its own endpoint. |
| [increases](results/increases.csv) | Table 4. The last column rounds necessary movements up using full precision. |
| [scale](results/scale.csv) | Per-loan, threshold and randomization bounds at the 2021 endpoint. Tail probabilities round up and require the stated dispersion ceiling. |
| [examples](results/examples.csv) | Table 6. Synthetic gaps and changes. Table 5 is decoded from the July 2016 pair of sample counts. |

Scenarios with the q prefix use quarterly observations. Exact uses zero age drift, two allows two months, wide doubles the reporting intervals, minus and plus shift calendar age by a fixed month, noage omits the mean row and nobins omits the band rows. In all variants the closing stock retains the initial face amount. Negative lower bounds leave the sign open.

## Paper

Run XeLaTeX twice on paper.tex with Times New Roman, TeX Gyre Termes Math and the listed LaTeX packages installed. The manuscript contains its tables and figure as source. Numerical replication is independent of the PDF build environment.