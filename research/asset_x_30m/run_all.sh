#!/usr/bin/env bash
# Usage: bash run_all.sh [path/to/asset_x_30m.csv]
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
DATA="${1:-$D/data/asset_x_30m.csv}"
C="$D/code"; R="$D/results"; mkdir -p "$R"
run(){ echo ">> $1" >&2; shift; "$@"; }
run "data quality"        python3 "$C/dq.py" "$DATA"                          > "$R/01_data_quality.txt"
run "diagnostics"         python3 "$C/diag.py" "$DATA"                        > "$R/02_diagnostics.txt"
run "rank-IC scan"        python3 "$C/ic_scan.py" "$DATA" "$C" "$R/ic.csv"    > "$R/03_ic_scan.txt"
run "tail scan"           python3 "$C/tail_scan.py" "$DATA" "$C" "$R/tail.csv" > "$R/04_tail_scan.txt"
run "slow factor HAC"     python3 "$C/slow_check.py" "$DATA" "$C"             > "$R/05_slow_factor_hac.txt"
run "strategy grid"       python3 "$C/strat_grid.py" "$DATA" "$C" "$R/grid.csv" > "$R/06_strategy_grid.txt"
run "robustness"          python3 "$C/robust.py" "$DATA" "$C"                 > "$R/07_robustness.txt"
run "walk-forward"        python3 "$C/walkforward.py" "$DATA" "$C"            > "$R/08_walkforward.txt"
run "stops & funding"     python3 "$C/stops_funding.py" "$DATA" "$C"          > "$R/09_stops_funding.txt"
run "MAE"                 python3 "$C/mae.py" "$DATA" "$C"                    > "$R/10_mae.txt"
run "event contract 1"    python3 "$C/event_contract.py" "$DATA" "$C" "$R/ec_rules.csv" > "$R/11_event_scan.txt"
run "event contract 2"    python3 "$C/event_contract2.py" "$DATA" "$C"        > "$R/12_event_rules_ml.txt"
run "event contract 3"    python3 "$C/event_contract3.py" "$DATA" "$C"        > "$R/13_event_union_rule.txt"
run "final system"        python3 "$C/final_system.py" "$DATA" "$C" "$R"      > "$R/14_final_system.txt" 2>/dev/null
echo "done -> $R"
