"""Verify input provenance and count transitions within the published runs."""
import csv
import json
from evaluate import ROOT, OUT, load, parse_rows

def audit():
    ll=ROOT/"LLMAO"
    for p in (ll/"model_logs/defects4j").glob("*/*.json"):
        q=ll/"model_logs_tenfold/defects4j"/p.parent.name/p.name
        assert load(p)==load(q)
    with (ROOT/"autofl/data/defects4j_bug_validity.csv").open() as f:
        valid={r["bug"] for r in csv.DictReader(f) if r["validity"]=="ok"}
    root=ROOT/"FaultScape/LLM_FL_Result/FL"
    rr=root/"pairwise_rerank"
    with (OUT/"cases.csv").open() as f:
        rows=list(csv.DictReader(f))
    counts={"long":0,"long_equal_base":0,"short":0,"same_order":0}
    for r in rows:
        bug=r["bug"]
        name=bug+"/ranking.txt"
        pcr=parse_rows(rr/"sus_pos_rerank_new_PCR"/name)
        base=parse_rows(root/"ranking_task/run_model/sus_pos_rerank_new"/name)
        assert (len(pcr)>10)==(bug not in valid)
        counts["long"]+=len(pcr)>10
        counts["long_equal_base"]+=len(pcr)>10 and pcr==base
        counts["short"]+=len(pcr)<10
        counts["same_order"]+=[s for s,v in pcr[:10]]==[s for s,v in base[:10]]
    for k in [1,3,5]:
        before={r["bug"] for r in rows if r["base"] and int(r["base"])<=k}
        after={r["bug"] for r in rows if r["merged"] and int(r["merged"])<=k}
        counts["top"+str(k)]={"both":len(before & after),"gained":len(after-before),
                              "lost":len(before-after),"changed_outside_353":sorted((before^after)-valid)}
    print(json.dumps(counts,indent=2))
    assert not any(int(r["listDiff"]) or int(r["rankDiff"]) for r in rows)

if __name__=="__main__":
    audit()
