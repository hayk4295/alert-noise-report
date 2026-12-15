# Alert Noise Report

Analyze two local JSON Lines alert exports. The report counts alerts by service and rule, ranks the highest-volume rules in the baseline, normalizes rates to alerts per hour, and highlights rules observed on only one side. No service calls or writes.

Requires Python 3.10+. Run:

    python noise.py --before before.jsonl --after after.jsonl --before-hours 2 --after-hours 2

Each object requires a nonblank `service` and `rule`. One row equals one observed notification. Use stable names, remove duplicates if the export accidentally contains duplicate rows, and supply the actual duration for each observation window. Extra fields are ignored. `--json` gives all rule rows; `--limit` caps text output. Max 100,000 physical lines, 8 KiB per line, 16 MiB per file.

A lower rate is a starting point for investigation, not proof that alerts were useless or that coverage improved. A rule absent from one export may still exist in the actual system. Exit 0 indicates a valid report; exit 2 indicates invalid input. This tool does not edit alerting rules.

## Exercise

The example has five baseline and three candidate alerts over two hours each. Change `--after-hours` to 1. See how the apparent decrease in raw count turns into a higher rate, and identify the new queue-backlog notification in the candidate.

## Tests

    python -m unittest discover -v
