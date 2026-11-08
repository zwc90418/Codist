import tempfile, shutil
from pathlib import Path
from codist import arch_impact, milestones
from codist.canonical import prd_hash
from tests import design_chain_support as support

NOW="2026-11-08T21:00:00+08:00"
FIX=Path("tests/fixtures/audit")
tmp=tempfile.TemporaryDirectory(); root=Path(tmp.name)
prd=support.write_prd_doc(root); d=prd_hash(prd)
arch=dict(support.arch_block(revision=4), prd={"id":"PRD-0001","rev":19,"hash":d})
inst=support.append_arch(root,arch); support.append_prd(root,19,digest=d)
support.write_impact(root, level="major", prd_rev=19, arch_rev=4,
    affected={"components":[],"modules":[],"milestones":["M6"],"drawings":[]})
src=FIX/"grant-channel"/"arch"/"grants"/"GRANT-001.json"
dst=root/"arch"/"grants"/"GRANT-001.json"; dst.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(src,dst)
events=support.events(root)
for point in ("milestone_confirm","milestone_close"):
    v=arch_impact.point_verdict(root,point,events=events,prd_id="PRD-0001",prd_rev=19,
        arch_id="ARCH-0001",arch_rev=4,milestone="M6",milestones=["M6"],now=NOW)
    print(point, "HOLD=",[i["code"] for i in v["hold"]], "GATE=",v["gate"])
tmp.cleanup()
