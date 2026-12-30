# Should Golf-Sport open a third location?

**Keep Albuquerque closed.** In the original three-month case, the best plan with a new store ends with $64,294.12 less net worth. I solved the location decision as a binary variable, then fixed it both ways and reoptimized production, shipping and financing in each scenario.

[Read my management memo](memo/README.md) · [Mathematical formulation and original memo source](memo/memo.tex) · [Original schedule](memo/output.txt)

| Case | Closed | Open | Change from opening |
| --- | ---: | ---: | ---: |
| Original coursework | $652,211.63 | $587,917.51 | −$64,294.12 |
| Public synthetic example | $130,871.31 | $119,584.42 | −$11,286.89 |

## What the solver decides

The [Pyomo model](model.py) connects two plants, five components, four set designs and three months. It balances inventory at each location, limits labor, packing, graphite and assembly, and links Albuquerque sales to the opening decision. Quantities are continuous, so the plan can contain fractional sets. The store decision is binary.

The objective is terminal assets less liabilities. Sales of components arrive a month later, while sales of assembled sets arrive in the current month. Production costs are paid 40% now and 60% the next month. That timing determines how much cash can be invested before sales receipts arrive. End-of-horizon accounting includes outstanding receivables and payables.

## What is another ounce of graphite worth?

A shadow price depends on a fixed store decision. [The scenario runner](plan.py) solves the integer model, then solves the conditional linear programs and changes the first month's graphite limit by one ounce.

| Case | LP shadow price per ounce | Change after re-solving |
| --- | ---: | ---: |
| Original | $6.6041 | $6.6041 |
| Synthetic | $1.4505 | $1.4505 |

This check is local. Larger changes can shift the binding constraints or the preferred location decision. The tests also check feasibility, zero sales at the closed store and agreement between the mixed-integer optimum and the better conditional LP.

The memo and its appendix preserve my original case analysis. The public runner uses HiGHS duals directly and does not require the course sensitivity helper.

## Run the model

Tested with Python 3.13. The default run uses [synthetic inputs](demo.py) with a smaller graphite budget. The class workbook is excluded. The original case results were rechecked with that workbook locally.

```sh
python -m pip install -r requirements.txt
python plan.py --schedule
python -m unittest -v
```

With a copy of the original workbook, run `python plan.py --workbook Golf-Sport_information.xlsx --schedule`. Compile the complete memo from inside the memo directory with two passes of pdflatex on memo.tex, keeping output.txt beside it.
