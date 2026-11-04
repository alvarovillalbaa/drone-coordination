"""v3 export: type-preserving denied socket supports stdlib SSL imports."""
import argparse
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time
from common import ROOT,write,read,digest


def check(python):
    for name,sha in read(ROOT/"experiments/source-export-v3.json")["source_bindings"].items():
        if digest(ROOT/name)!=sha:raise ValueError("export source digest mismatch")
    start=time.perf_counter()
    logs=[]
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    with tempfile.TemporaryDirectory(prefix="ae04-export-v3-") as temp:
        tmp=Path(temp);archive=tmp/"source.tar";exported=tmp/"source";exported.mkdir()
        subprocess.run(["git","archive","--format=tar","HEAD","-o",str(archive)],cwd=ROOT,check=True)
        with tarfile.open(archive) as tar:tar.extractall(exported,filter="data")
        blocker=tmp/"blocker";blocker.mkdir()
        (blocker/"sitecustomize.py").write_text("import socket\ndef deny(*a,**k): raise RuntimeError('AE04 network disabled')\nclass DeniedSocket(socket.socket):\n def __new__(cls,*a,**k): return deny()\nsocket.socket=DeniedSocket\nsocket.create_connection=deny\nsocket.getaddrinfo=deny\n")
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONPATH=str(blocker)+os.pathsep+str(exported/"src"))
        commands=[["-c","import socket,ssl;\ntry: socket.socket()\nexcept RuntimeError: print('PASS network denial')\nelse: raise AssertionError('socket creation allowed')"],
                  ["-m","unittest","discover","-s","tests/unit"],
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
    result={"status":status,"source_revision":revision,"protocol":"ae04-source-export-v3",
            "python":subprocess.check_output([python,"--version"],text=True).strip(),
            "network":"socket creation and DNS denied","source":"git archive without .git or siblings",
            "elapsed_s":time.perf_counter()-start,"commands":logs,"temporary_export":"removed on exit",
            "fresh_installation":False,"fresh_timing_replication":False,"physical_validation":False}
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--python",required=True);p.add_argument("--save",action="store_true");a=p.parse_args()
    result=check(a.python)
    if a.save:write(ROOT/"docs/source-export-v3.json",result)
    print(result["status"],result["python"])
    if result["status"]!="PASS":raise SystemExit(1)
