"""Turns results/main.csv into demo/results.js. Run from the project folder."""
import csv
import json
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).parents[1]
NAMES = {"wipe-one-by-one": "Erase, one by one", "one-by-one": "Test and clean, one by one", "groups-of-10": "Test and clean, ten at a time",
         "one-by-one+border": "Test and clean, one by one, clean border", "patient-zero": "Test and clean, everyone at once",
         "screen-hard": "Far more tests, everyone at once", "wipe+border": "Erase, one by one, clean border"}
back = defaultdict(list)
for r in csv.DictReader(open(ROOT / "results" / "main.csv")):
    if r["outbreak"] == "1" and r["p"] in ("0.3", "0.6"):
        back[r["cure"]].append(int(r["relapse"]))
rows = [[name, round(100 * sum(back[k]) / len(back[k]), 1)] for k, name in NAMES.items()]
n = len(back["patient-zero"])
lead = ("The same cure works or fails depending on whether the agents are treated together. Cleaning them one by one lets "
        f"{rows[1][1]}% of outbreaks return. Adding one rule, that treated agents refuse messages from untreated ones, brings that "
        f"down to {rows[3][1]}%.")
source = (f"Simulation in Python: {n} outbreaks never used during development, half with a medium and half with a strong infection. "
          "Erasing means deleting everything written since the outbreak began, which costs half to three quarters of the clean memory.")
(ROOT / "demo" / "results.js").write_text("const RESULTS=" + json.dumps({"lead": lead, "source": source, "rows": rows}, indent=1) + ";\n",
                                          encoding="utf-8", newline="\n")
print(lead, rows, n)
