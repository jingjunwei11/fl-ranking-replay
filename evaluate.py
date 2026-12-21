"""Recompute published evaluation stages. Python 3.9+, standard library."""
from pathlib import Path
import csv
import json
import pickle
import pickletools
import sys
from statistics import mean

ROOT = Path(sys.argv[1] if len(sys.argv)>1 else "data")
OUT = Path("results")
OUT.mkdir(exist_ok=True)

def save(name,header,rows):
    with (OUT/(name+".csv")).open("w",newline="",encoding="utf8") as f:
        out=csv.writer(f,lineterminator="\n")
        out.writerow(header.split())
        out.writerows(rows)

def load(p):
    return json.loads(p.read_text(encoding="utf8"))

def split(n,parts,start=0):
    # Same sizes and order as numpy.array_split
    q,r=divmod(n,parts)
    for j in range(parts):
        end=start+q+(j<r)
        yield start,end
        start=end

def llmao():
    folds=[]
    totals=[]
    for ds,parts,thresholds,sizes in [
            ("defects4j",14,(.2,.1,.05),["350M","6B","16B"]),
            ("bugsinpy",15,(.3,.2,.1),["16B"])]:
        for model in sizes:
            runs=[]
            for path in sorted((ROOT/"LLMAO"/"model_logs_tenfold"/ds).glob(f"{ds}_{model}_512_*/*.json")):
                d=load(path)
                p,y=d["prob"],d["label"]
                assert len(p)==len(y) and set(y)<={0,1}
                windows=[(u,v) for i,j in split(len(p),15) for u,v in split(j-i,parts,i)]
                maxima=[max((p[i] for i in range(u,v) if y[i]==1),default=-1) for u,v in windows]
                counts=[sum(m>t for m in maxima) for t in thresholds]
                runs.append([len(p),len(windows),sum(m>=0 for m in maxima),*counts])
                folds.append([ds,model,path.parent.name.split("_")[-1],*runs[-1]])
            totals.append([ds,model,len(runs),*map(sum,zip(*runs))])
    fields=" points windows positive hit1 hit3 hit5"
    save("folds","dataset model fold"+fields,folds)
    save("llmao","dataset model folds"+fields,totals)

def hits(ranks):
    return [sum(x<=k for x in ranks) for k in range(1,6)]

def autofl():
    root=ROOT/"autofl"
    rows=[]
    inf=float("inf")
    audit=[]
    for ds,longname in [("d4j","defects4j"),("bip","bugsinpy")]:
        with (root/"data"/(longname+"_bug_validity.csv")).open() as f:
            valid=sorted(r["bug"] for r in csv.DictReader(f) if r["validity"]=="ok")
        for file in sorted((root/"combined_fl_results").glob(ds+"_*.json")):
            obj=load(file)
            truth=obj["buggy_methods"]
            assert set(valid)==set(truth)
            ranks=[min((m["autofl_rank"] for m in truth[b].values()),default=inf) for b in valid]
            computed=hits(ranks)
            assert computed==[obj["summary"]["acc@"+str(k)] for k in range(1,6)]
            rows.append([ds,file.stem[4:],len(valid),ranks.count(inf),*computed])
        if ds=="bip":
            for method in ["ochiai","dstar"]:
                ranks=[]
                for b in valid:
                    snippets=load(root/"data"/longname/b/"snippet.json")
                    key="pseudo_"+method+"_susp"
                    scores=[x["susp"][key] for x in snippets]
                    order=sorted(range(len(scores)),key=lambda i:-scores[i])
                    ordinal={idx:j+1 for j,idx in enumerate(order)}
                    marked=[ordinal[i] for i,x in enumerate(snippets) if x["is_bug"]]
                    # RQ1_Efficacy.ipynb selects the first labelled item in input order.
                    ranks.append(marked[0] if marked else inf)
                    if len(marked)>1:
                        audit.append([method,b,*[len(marked),marked[0],min(marked)]])
                rows.append([ds,method,len(valid),ranks.count(inf),*hits(ranks)])
    save("autofl","dataset model n empty hit1 hit2 hit3 hit4 hit5",rows)
    save("multi","method bug count first best",audit)

def parse_rows(path):
    return [(s,float(v)) for s,v in (line.rsplit(maxsplit=1) for line in path.read_text().splitlines())]

def ranks(records,labels):
    first={}
    last={}
    for i,(line,v) in enumerate(records,1):
        first.setdefault(line,v)
        last[v]=i
    return [min(last[first[line]] for line in group if line in first)
            for group in labels if any(line in first for line in group)]

def faultscape():
    root=ROOT/"FaultScape"/"LLM_FL_Result"/"FL"
    rr=root/"pairwise_rerank"
    # Accept only a dictionary of lists of lists of strings.
    buf=(root/"ranking_task"/"faulty_statement_set.pkl").read_bytes()
    allowed="LONG_BINPUT BINUNICODE EMPTY_LIST APPEND MARK APPENDS BINPUT PROTO EMPTY_DICT SETITEMS STOP".split()
    if any(op.name not in allowed for op,_,_ in pickletools.genops(buf)):
        raise ValueError("unexpected ground truth format")
    truth=pickle.loads(buf)
    archived={}
    for file in sorted((rr/"result").glob("*.txt")):
        for block in file.read_text().split("===")[1:]:
            bug,*values=block.split()
            assert bug not in archived
            archived[bug]=list(map(int,values))
    assert len(archived)==395
    details=[]
    for bug,archive in sorted(archived.items()):
        path=Path(bug)/"ranking.txt"
        before=parse_rows(root/"ranking_task"/"run_model"/"sus_pos_rerank_new"/path)
        pcr=parse_rows(rr/"sus_pos_rerank_new_PCR"/path)[:10]
        after=parse_rows(rr/"sus_pos_rerank_new_all"/path)
        head=[(s,float(f"{v+1:.10f}")) for s,v in pcr]
        merged=head+after[len(head):]
        a=ranks(before,truth[bug])
        b=ranks(merged,truth[bug])
        details.append([bug,len(truth[bug]),len(b),min(a,default=None),min(b,default=None),
                        min(archive,default=None),int(merged!=after),int(b!=archive),
                        int(before[len(head):]!=after[len(head):]),
                        int(set(s for s,_ in before[:len(head)])!=set(s for s,_ in head)),
                        mean(b) if b else None])
    save("cases","bug groups matched base merged archive listDiff rankDiff tailDiff setDiff avg",details)
    rows=[]
    for proj in ["Chart","Closure","Lang","Math","Mockito","Time","All"]:
        data=[r for r in details if proj=="All" or r[0].startswith(proj+"_")]
        for col,name in [(3,"base"),(4,"merged"),(5,"archive")]:
            vs=[r[col] for r in data if r[col] is not None]
            rows.append([proj,name,len(data),len(vs),*hits(vs),round(mean(vs),2)])
    save("faultscape","project stage n matched hit1 hit2 hit3 hit4 hit5 mfr",rows)

if __name__=="__main__":
    llmao()
    autofl()
    faultscape()
    for key in ("llmao","autofl","faultscape"):
        print((OUT/(key+".csv")).read_text())
