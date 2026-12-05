import tempfile, shutil
from pathlib import Path
from codist import arch_impact
tmp=tempfile.TemporaryDirectory(); root=Path(tmp.name)
p=root/"arch"/"grants"; p.mkdir(parents=True)
shutil.copyfile("tests/fixtures/audit/grant-channel/arch/grants/GRANT-001.json", p/"GRANT-001.json")
for now in ("2026-11-08T21:00:00", "not-a-time", "2026-11-08T21:00:00Z"):
    try:
        g,f=arch_impact.active_grants(root, now)
        print(repr(now), "->", [x["grant_id"] for x in g], [x["code"] for x in f])
    except Exception as e:
        print(repr(now), "RAISED", type(e).__name__, e)
tmp.cleanup()
