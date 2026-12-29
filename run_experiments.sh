#!/bin/sh
# Reproduces every reported number.
set -e
cd "$(dirname "$0")"
X="python -m patientzero.experiment --seeds 1000 1200"
$X --q 0.8 --cures nothing source filter rollback trace trace+test rolling screen-all screen-hard patient-zero \
  one-by-one one-by-one+border groups-of-5 groups-of-10 groups-of-25 wipe-one-by-one wipe+border \
  no-calibration no-surveillance contacts-first --out results/main.csv > results/main.txt
for q in 1.0 0.5; do $X --q $q --cures trace trace+test contacts-first patient-zero --out results/log-$q.csv > results/log-$q.txt; done
Y="python -m patientzero.experiment --seeds 1000 1100 --q 0.8 --cures rollback screen-hard patient-zero one-by-one one-by-one+border wipe-one-by-one wipe+border"
$Y --dilution 0.5 --out results/diluted.csv > results/diluted.txt
for e in 0.02 0.1; do $Y --evasive $e --out results/evasive-$e.csv > results/evasive-$e.txt; done
for n in teams random; do $Y --network $n --out results/network-$n.csv > results/network-$n.txt; done
python -m patientzero.vaccinate --seeds 1000 1200 --p 0.3 0.6 --out results/vaccinate.csv > results/vaccinate.txt
