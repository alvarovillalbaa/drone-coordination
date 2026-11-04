"""Read-only external FND-01 verifier; runtime does not import siblings."""
import argparse
from copy import deepcopy
import sys
from common import ROOT, read


def check(repo):
    sys.path.insert(0,str(repo.resolve()/"src"))
    from research_contracts import validate,validate_bundle
    out=ROOT/"results/contracts"; count=0
    for p in sorted(out.glob("*.json")):
        if p.name=="bundle.json":continue
        kind="artifact" if p.name.endswith(".artifact.json") else "result" if p.name.endswith(".result.json") else p.stem
        errors=validate(read(p),kind,root=ROOT)
        if errors:raise ValueError((p.name,errors))
        count+=1
    bundle=read(out/"bundle.json")
    errors=validate_bundle(bundle,root=ROOT)
    if errors:raise ValueError(errors)
    bad=deepcopy(bundle);bad["result"]["arm_id"]="unknown"
    assert validate_bundle(bad,root=ROOT)
    artifact=read(out/"scenarios.artifact.json")
    bad=deepcopy(artifact);bad["payload_sha256"]="0"*64
    assert validate(bad,"artifact",root=ROOT)
    bad=deepcopy(artifact);bad["payload_path"]="../escape.json"
    assert validate(bad,"artifact",root=ROOT)
    return {"status":"PASS","envelopes":count,"linked_bundle":"PASS","tamper_rejections":3,
            "environment":"Existing compatible read-only FND-01 validator, no installation"}


if __name__=="__main__":
    from pathlib import Path
    from common import write
    p=argparse.ArgumentParser();p.add_argument("--contracts-repo",type=Path,required=True);p.add_argument("--save",action="store_true");a=p.parse_args()
    result=check(a.contracts_repo)
    if a.save:write(ROOT/"docs/contracts-verification.json",result)
    print(result)
