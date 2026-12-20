"""Create detailed thesis tables from the locked sourced-profile statistics."""
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = (ROOT / "results" / "01_Computational_Results" / "data" /
          "locked_run" / "tables" / "final_statistics.csv")
OUTPUT = HERE / "chapters" / "numeric_tables"
OUTPUT.mkdir(exist_ok=True)
with SOURCE.open(encoding="utf-8", newline="") as stream:
    rows = list(csv.DictReader(stream))

SPECS = {
    "rq1": ("RQ1", [
        "GW-ONLY vs JOINT", "OD-ONLY vs JOINT",
        "GW-FIRST vs JOINT", "OD-FIRST vs JOINT",
    ]),
    "rq2": ("RQ2", [
        "B1 vs B3", "B2 vs B3", "HEUR vs B3", "B3 vs B4",
    ]),
    "rq3": ("RQ3", [
        "VCG payout premium vs pab", "VCG payout premium vs posted",
        "pab system-cost loss vs VCG", "posted system-cost loss vs VCG",
    ]),
}
all_selected = []
for name, (family, comparisons) in SPECS.items():
    lines = []
    for n in (10, 15, 20):
        for ng, nd in ((2, 2), (2, 3), (3, 2), (3, 3)):
            cells = []
            for contrast in comparisons:
                matches = [
                    r for r in rows if r["family"] == family
                    and r["contrast"] == contrast and r["profile"] == "base"
                    and float(r["alignment"]) == 0.9 and int(r["n_orders"]) == n
                    and int(r["n_gw"]) == ng and int(r["n_od"]) == nd
                ]
                if name == "rq2" and contrast == "B3 vs B4" and n == 20:
                    assert not matches
                    cells.append("--")
                    continue
                assert len(matches) == 1, (family, n, ng, nd, contrast, len(matches))
                r = matches[0]
                assert int(r["n"]) == 25 and int(r["undefined"]) == 0
                value = 100.0 * float(r["mean"])
                cells.append("{:.2f}".format(value))
                all_selected.append({
                    "family": family, "n": n, "n_gw": ng, "n_od": nd,
                    "contrast": contrast, "mean_percent": value,
                    "low_percent": 100.0 * float(r["mean_ci_low"]),
                    "high_percent": 100.0 * float(r["mean_ci_high"]),
                })
            lines.append("{} & ({},{}) & {} \\\\".format(n, ng, nd, " & ".join(cells)))
    # The enclosing table supplies the final row terminator, so that
    # booktabs' \bottomrule follows it directly outside the \input.
    lines[-1] = lines[-1][:-2].rstrip()
    (OUTPUT / (name + "_rows.tex")).write_text("\n".join(lines) + "\n", encoding="utf-8")

with (OUTPUT / "selected_statistics.csv").open("w", encoding="utf-8", newline="") as stream:
    fields = ["family", "n", "n_gw", "n_od", "contrast", "mean_percent",
              "low_percent", "high_percent"]
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(all_selected)
(OUTPUT / "source_manifest.json").write_text(
    json.dumps({"source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
                "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                "selected_rows": len(all_selected)}, indent=2), encoding="utf-8")
print("Generated {} statistics from {}".format(len(all_selected), SOURCE))
