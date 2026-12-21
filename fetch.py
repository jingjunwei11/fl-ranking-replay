"""Fetch only the paths used by the scoring pipeline, pinned by commit."""
from pathlib import Path
import subprocess
import sys

SOURCES = {
    "LLMAO": ("squaresLab/LLMAO","60f9e5c7dfaab920aed22a33b596299c5ce3c429",
              ["top_scores.py","model_logs/defects4j","model_logs_tenfold/defects4j","model_logs_tenfold/bugsinpy"]),
    "autofl": ("coinse/autofl","477190e2513b10be2b6079f6fc1ca132ab839e60",
               ["combined_fl_results","data/*_bug_validity.csv","data/bugsinpy/*/snippet.json","notebooks/RQ1_Efficacy.ipynb"]),
    "FaultScape": ("Repository2026/FaultScape","0da9fc7e426fe2d4ad3b10a7ceec5722283e6962",
                   ["LLM_FL_Result/FL/"+s for s in ("ranking_task/faulty_statement_set.pkl",
                    "ranking_task/run_model/sus_pos_rerank_new","pairwise_rerank")])
}

def acquire(root):
    for name,(repo,rev,files) in SOURCES.items():
        dest = root/name
        dest.mkdir(parents=True,exist_ok=True)
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=dest,text=True).strip()
        if not (dest/".git").exists():
            git("init","-q")
        if subprocess.run(["git","rev-parse","--quiet","--verify","HEAD"],cwd=dest,
                          stdout=subprocess.DEVNULL).returncode:
            print("Downloading",repo,flush=True)
            git("sparse-checkout","set","--no-cone",*["/"+p for p in files])
            git("fetch","-q","--depth=1","https://github.com/"+repo+".git",rev)
            git("checkout","-q","--detach",rev)
        if git("rev-parse","HEAD")!=rev or git("status","--porcelain","--untracked-files=no"):
            raise RuntimeError(f"Expected clean checkout at {rev} in {dest}")
        print(name,rev,flush=True)

if __name__=="__main__":
    acquire(Path(sys.argv[1] if len(sys.argv)>1 else "data"))
