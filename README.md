# Mortgage size selection within origination months

**Zirun Nie · Qiuzhen College, Tsinghua University · Preprint 1.0 · 18 December 2026**

[Paper](paper.pdf) · [Explore the bounds](https://ghoulrabbit.github.io/mortgage-vintage-selection/) · [Data and reproduction](REPLICATION.md) · [Full version](https://github.com/GhoulRabbit/mortgage-vintage-selection/tree/v1.0)

Did larger mortgages leave the pool sooner? A small average initial balance among active loans can reflect a shift toward older or less expensive origination months. The calculation gives that explanation every advantage allowed by the count and age margins, then asks how much selection is still required within the same month.

## What the US mortgage stock reveals

For each surviving loan, replace its initial face amount by the mean of the cohort in which it was originated. The gap measures the resulting increase in aggregate original principal. Earlier cohorts with no observed origination data contribute zero to the target and receive conservative treatment in the bound. All amounts refer to the expanded sample.

| End of 2021, in billions of dollars | Single stock | December history | Full quarterly history |
|---|---:|---:|---:|
| National origination months | 226.81 | 253.09 | 271.26 |
| Sum over months within Census divisions | −4.43 | 22.43 | 40.79 |

These are lower bounds rounded down. The two rows measure different forms of selection. The baseline allows a month of age uncertainty plus half a reporting unit of rounding. Widen the age allowance to two months and the division sum loses its sign certificate. National selection remains positive. The data mix refinancing, maturity, home sales and other terminations.

A [short proof](code/line.py) with just a line in age certifies $49.6218 billion using no earlier reports, no age bands and no numerical optimization. The [full verifier](code/verify.py) uses integer arithmetic. A two-state recurrence allows cohorts to grow again. At least 1,757,982 expanded upward count units are required to explain away the division result under the remaining baseline conditions.

## Why the timing question has two answers

Two integer histories hold the book of originated loans fixed. Both match the selected nationwide input rows, including all 52 quarterly stock amounts. In one, the gap falls by $81.30 billion between the ends of 2019 and 2021. In the other it rises by $723.72 billion. [Audit the constructions](code/witness.py) or [compare the outcomes](results/examples.csv). The nine separate division panels have their own pairs. These are synthetic examples and never disclose individual borrower records.

## Related questions

Do small balance loans stay outstanding longer? Can a mortgage prepayment pattern be recovered from public aggregate stocks? How do origination month, geography and mean loan age constrain the original principal of survivors? The paper studies sorting among all surviving mortgages. A specific refinancing channel would require additional data.

同一个月放款，大额房贷会更早退出吗？固定放款月份再区分美国人口普查分区，2021 年末九个分区的净差额下界为 407.9 亿美元。这里看的是存续贷款最初借了多少钱。两组逐笔构造都符合公开表，在 2020 至 2021 年间却给出相反的变化方向。各分区的年龄口径对结果有明显影响。

## Citation

Nie, Zirun. 2026. *Mortgage size selection within origination months*. Version 1.0, December 18. [Fixed release](https://github.com/GhoulRabbit/mortgage-vintage-selection/tree/v1.0).

Zirun Nie initiated the research program. Astra, an OpenAI Codex assistant, proposed the question, developed the proofs and constructions, reviewed related work, assembled the data, wrote and ran the programs, and drafted the paper.

[Public agency tables](https://www.fhfa.gov/data/nmdb), released September 30, 2026. FHFA and NMDB are federally registered trademarks of the Federal Housing Finance Agency. This independent work has no agency affiliation or endorsement.