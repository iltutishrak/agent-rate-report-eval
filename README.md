# Did the return rate really go up?

A retail operations manager asks an analytics assistant whether returns got worse. The assistant reads the web and store dashboards. Both channels report higher return rates. It drafts an alert saying the company-wide rate rose. Across all orders, returns actually fell from 46% to 24%.

## Run the example

From this folder, with Python 3.8 or later:

```sh
python3 rate_eval.py --case mix-shift
```

```text
Did the overall return rate change?
web: 1/10 -> 18/90
store: 45/90 -> 6/10
average: up | pooled: down | expected: down
```

Each fraction means returned orders divided by total orders. Web went from 10% to 20%. Stores went from 50% to 60%. The baseline averages the two percentages, so it reports a rise from 30% to 40%. But web went from 10 orders to 90. Adding the actual counts gives 46 returns in 100 orders before and 24 in 100 after. Which channel handled the orders changed the headline.

## Check all ten reports

```sh
python3 rate_eval.py
python3 rate_eval.py --test
```

| Reporting policy | Correct answers | Missed cases |
| --- | ---: | --- |
| Average the available channel percentages | 7/10 | Changing channel mix, impossible return count, spike in a small channel |
| Validate counts and pool orders across channels | 9/10 | Request to hold the channel mix fixed |

Each policy gets the same fictional records. Each decision is scored against a hand-labeled answer: up, down, flat or send for review. A missing count is different from a measured zero. An empty channel can contribute zero orders, but a period with no orders has no return rate. Four regression tests check the reversal, missing data, the fixed-mix answer and the known failure list. The entire replay runs offline with the Python standard library.

## Where the new policy fails

Run `python3 rate_eval.py --case fixed-mix-request`. The numbers are identical, but the manager now asks what would have happened **at last period’s channel mix**. Keeping web at 10% of orders and stores at 90% gives an adjusted rate of 56%, up from 46%. Pooling the current orders still answers “down.”

This evaluates two scripted calculation policies that an assistant could call. It does not run a language model or measure whether one recognizes the manager’s intent. A next experiment would give a model both questions and score its choice of calculation separately from the arithmetic. [Inspect the cases and reference checks](rate_eval.py).
