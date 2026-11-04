"""Second-interpreter, network-denied source export using explicit trace replay."""
import argparse
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time
from common import ROOT,write


def check(python):
    start=time.perf_counter()
    logs=[]
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    with tempfile.TemporaryDirectory(prefix="ae04-replay-v2-") as temp:
        tmp=Path(temp);archive=tmp/"source.tar";exported=tmp/"source";exported.mkdir()
        subprocess.run(["git","archive","--format=tar","HEAD","-o",str(archive)],cwd=ROOT,check=True)
        with tarfile.open(archive) as tar:tar.extractall(exported,filter="data")
        blocker=tmp/"blocker";blocker.mkdir()
        (blocker/"sitecustomize.py").write_text("import socket\ndef deny(*a,**k): raise RuntimeError('AE04 network disabled')\nsocket.socket=deny\nsocket.create_connection=deny\nsocket.getaddrinfo=deny\n")
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONPATH=str(blocker)+os.pathsep+str(exported/"src"))
        commands=[["-m","unittest","discover","-s","tests/unit"],
                  ["-m","unittest","discover","-s","tests/regression"],
                  ["-m","drone_coordination","--fleet","4"],
                  ["scripts/replay.py","pilot-v1"],["scripts/replay.py","main-v1"],
                  ["scripts/analyze.py","main-v1","--check"],["scripts/verify.py"]]
        status="PASS"
        for command in commands:
            r=subprocess.run([python,*command],cwd=exported,env=env,capture_output=True,text=True)
            logs.append({"command":command,"exit_code":r.returncode,"stdout_tail":r.stdout[-4500:],"stderr_tail":r.stderr[-1500:]})
            print(command,r.returncode,flush=True)
            if r.returncode:status="FAIL";break
    result={"status":status,"source_revision":revision,"protocol":"ae04-replay-v2",
            "python":subprocess.check_output([python,"--version"],text=True).strip(),
            "network":"socket creation and DNS denied","source":"git archive without .git or siblings",
            "elapsed_s":time.perf_counter()-start,"commands":logs,"temporary_export":"removed on exit",
            "fresh_installation":False,"fresh_timing_replication":False,"physical_validation":False}
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--python",required=True);p.add_argument("--save",action="store_true");a=p.parse_args()
    result=check(a.python)
    if a.save:write(ROOT/"docs/source-export-v2.json",result)
    print(result["status"],result["python"])
    if result["status"]!="PASS":raise SystemExit(1)
