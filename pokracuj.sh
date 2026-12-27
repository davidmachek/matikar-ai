#!/bin/bash
# Pouští trénink pořád dokola, dokud nedoběhne celkový čas (--hodin).
# Když spadne (chyba, došla paměť, utržený disk), naváže z posledního uložení.
#   bash pokracuj.sh --hodin 34 --out matikar-1.3.pt
#   bash pokracuj.sh --hodin 34 --out matikar-1.3.pt --spustit "torchrun --nproc_per_node=2 trenuj.py"
set -o pipefail
SPUSTIT="python -u trenuj.py"
ARGS=()
while [ $# -gt 0 ]; do
  if [ "$1" = "--spustit" ]; then SPUSTIT="$2"; shift 2; else ARGS+=("$1"); shift; fi
done
echo "== spouštím: $SPUSTIT ${ARGS[*]} =="
for i in $(seq 1 1000); do
  t0=$SECONDS
  $SPUSTIT "${ARGS[@]}" 2>&1 | tee -a trenink.log && exit 0
  if [ $((SECONDS - t0)) -lt 60 ]; then
    echo "== spadlo hned (do 60 s), nemá smysl zkoušet dál, podívej se na chybu nahoře ==" | tee -a trenink.log
    exit 1
  fi
  echo "== pokus $i skončil chybou po $((SECONDS - t0)) s, navazuji z posledního uložení ==" | tee -a trenink.log
done
