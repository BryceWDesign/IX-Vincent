"""Rescore matched historical world queries with a separately executed Zero replay."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent

def result(prediction, actual):
    return "withheld" if prediction is None else "correct" if prediction == actual else "wrong"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zero-live", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raw = args.zero_live.read_bytes()
    zero = json.loads(raw)
    vincent = json.loads((ROOT / "world-historical-results.json").read_bytes())
    phases = [(f"initial:{k}", v["score"]["rows"], vincent["initial"][k]["test"]["details"])
              for k, v in zero["initial"].items()]
    phases += [(k, zero[k]["rows"], vincent[v]["vincent"]["details"])
               for k, v in (("before_detection", "shift_before"), ("after_detection", "shift_after"))]
    phases.append(("recovery", zero["recovery"]["rows"], vincent["recovery"]["test"]["details"]))
    report = {"scope": "Matched held-out queries, different acquisition procedures and budgets.",
              "zero_live_sha256": hashlib.sha256(raw).hexdigest(), "phases": {}, "plans": {},
              "zero_monitor": {"observations": zero["monitor"]["observations"], "status": zero["monitor"]["status"]}}
    for phase, zrows, vrows in phases:
        assert len(zrows) == len(vrows)
        rows = []
        for z, v in zip(zrows, vrows):
            receipt = v["receipt"]
            action = ["tal" if a == "tal2" else a for a in receipt["action"]]
            assert z["input"] == [receipt["state"], action], (phase, z["input"], receipt)
            assert z["actual"] == receipt["observed"], phase
            rows.append({"input": z["input"], "expected": z["actual"],
                         "predictions": {"zero_live": z["prediction"], **v["predictions"]}})
        scores = {k: dict(Counter(result(row["predictions"][k], row["expected"]) for row in rows))
                  for k in rows[0]["predictions"]}
        report["phases"][phase] = {"rows": rows, "summary": scores}
    for phase in ("initial_plan", "recovered_plan"):
        report["plans"][phase] = {"zero_live": zero[phase]["achieved"],
                                  **{k: v["goal_achieved"] for k,v in vincent[phase].items()}}
    args.out.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:v["summary"] for k,v in report["phases"].items()}, sort_keys=True))
    print(report["plans"])

if __name__ == "__main__":
    main()
