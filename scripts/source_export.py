"""Gitless second-interpreter replay with sockets denied; task-owned temp teardown."""
import argparse
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time
from common import ROOT, write


def check(python):
    started=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="ae04-source-") as temp:
        tmp=Path(temp)
        archive=tmp/"source.tar"
        subprocess.run(["git","archive","--format=tar","HEAD","-o",str(archive)],cwd=ROOT,check=True)
        exported=tmp/"source";exported.mkdir()
        with tarfile.open(archive) as tar:tar.extractall(exported,filter="data")
        blocker=tmp/"blocker";blocker.mkdir()
        (blocker/"sitecustomize.py").write_text("import socket\ndef deny(*a,**k): raise RuntimeError('AE04 network disabled')\nsocket.socket=deny\nsocket.create_connection=deny\nsocket.getaddrinfo=deny\n")
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONPATH=str(blocker)+os.pathsep+str(exported/"src"))
        commands=[[python,"-m","unittest","discover","-s","tests/unit"],
                  [python,"-m","drone_coordination","--fleet","4"],
                  [python,"scripts/study.py","replay","pilot-v1"],
                  [python,"scripts/study.py","replay","main-v1"],
                  [python,"scripts/analyze.py","main-v1","--check"],
                  [python,"scripts/verify.py"]]
        logs=[]
        for command in commands:
            r=subprocess.run(command,cwd=exported,env=env,capture_output=True,text=True)
            logs.append({"command":command[1:],"exit_code":r.returncode,"stdout_tail":r.stdout[-5000:],"stderr_tail":r.stderr[-1500:]})
            print(command[1:],r.returncode,flush=True)
            if r.returncode:raise ValueError(logs[-1])
        return {"status":"PASS","python":subprocess.check_output([python,"--version"],text=True).strip(),
                "source":"git archive HEAD without .git or sibling repositories", "network":"socket creation and DNS denied",
                "elapsed_s":time.perf_counter()-started,"commands":logs,"temporary_export":"removed on exit",
                "fresh_installation":False,"physical_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--python",required=True);p.add_argument("--save",action="store_true");a=p.parse_args()
    result=check(a.python)
    if a.save:write(ROOT/"docs/source-export.json",result)
    print(result["status"],result["python"],"gitless offline reproduction")
