"""Optional cross-check, after inspecting upstream top_scores.py. Requires NumPy."""
import csv
import sys
from evaluate import ROOT, OUT, load
repo = ROOT/"LLMAO"
sys.path.insert(0,str(repo))
from top_scores import top_scores

with (OUT/"folds.csv").open() as f:
    rows=list(csv.DictReader(f))
for r in rows:
    ds=r["dataset"]
    sub=f"{ds}_{r['model']}_512_{r['fold']}"
    path,=(repo/"model_logs_tenfold"/ds/sub).glob("*.json")
    d=load(path)
    assert tuple(int(r[k]) for k in ("hit5","hit3","hit1"))==top_scores(d["prob"],d["label"],ds)
print(f"Verified {len(rows)} folds against upstream top_scores().")
