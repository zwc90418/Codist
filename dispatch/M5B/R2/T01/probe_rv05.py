"""RV-05 r2 探针：reviewer 的两个反例 + 真实入口。"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

from codist.drawing_checks import check_tech_subset, check_steps
from tests.test_m5b_checks import _clean_at7_block


def show(title, findings, keys=("code", "path")):
    print(title, [(tuple(i[k] for k in keys)) for i in findings])


b = _clean_at7_block()
b["tasks"][0]["steps"][0]["expect"] = "maybe"
f = []
check_steps(b, f, version=7)
show("green maybe:", [i for i in f if i["code"] == "E_STEP_INTENT"])

b2 = _clean_at7_block()
s = b2["tasks"][0]["steps"][1]
s["intent"] = "red"
s["expect"] = "entrypoint:EP-01 返回 2"
s["run"]["cmd"] = '{python} -c "raise SystemExit(2)" # codist.demo run'
s["run"]["expect_exit"] = 2
f = []
check_steps(b2, f, version=7)
show("red comment:", [i for i in f if i["code"] == "E_STEP_INTENT"])

b3 = _clean_at7_block()
b3["tasks"][0]["steps"][0]["do"] = "run `{python} -m codist.arch_register`"
b3["tasks"][0]["steps"][0]["expect"] = "`{python} -m unittest tests.test_demo --verbose` 退出 0"
from codist import arch_schema, arch_snapshot
from codist.arch_snapshot import write_snapshot
from tests import arch_support
import tempfile, json
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    arch_support.install(root)
    f = []
    check_tech_subset(b3, f, version=7, root=root)
    show("tech codist/verbose:", f)
