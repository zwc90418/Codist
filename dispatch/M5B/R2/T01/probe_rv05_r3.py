"""RV-05 r3 探针：真实完整入口 vs 直接 check_steps，两条反例必须同结论。"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

from codist import drawing
from codist.drawing_checks import check_steps
from tests.test_m5b_checks import _at7_block_of, _clean_at7_root, _paths, _rewrite_at7


def show(label, findings, code="E_STEP_INTENT"):
    print(label, [(i["code"], i["path"]) for i in findings if i["code"] == code])


# ① green 的 expect 只是反引号包着的 ok
with _clean_at7_root() as (root, path):
    block = _at7_block_of(path)
    block["tasks"][0]["steps"][0]["expect"] = "`ok`"
    _rewrite_at7(root, path, block)
    direct = []
    check_steps(block, direct, version=7)
    full = drawing.check_file(path, stage="full", root=root)
show("ok direct:", direct)
show("ok full  :", full)
print("ok full blocks:", [i["code"] for i in full if i["severity"] == "block"])

# ② red 的 expect_exit = 0
with _clean_at7_root() as (root, path):
    block = _at7_block_of(path)
    step = block["tasks"][0]["steps"][1]
    step["intent"] = "red"
    step["expect"] = "entrypoint:EP-01 对坏参数返回 2"
    step["run"]["cmd"] = "{python} -m codist.demo run --bad"
    step["run"]["expect_exit"] = 0
    _rewrite_at7(root, path, block)
    direct = []
    check_steps(block, direct, version=7)
    full = drawing.check_file(path, stage="full", root=root)
show("red0 direct:", direct)
show("red0 full  :", full)
print("red0 direct codes:", [i["code"] for i in direct if i["path"].endswith("expect_exit")])
print("red0 full codes  :", [i["code"] for i in full if i["path"].endswith("expect_exit")])

# ③ 对照：合法 green 与合法 red 仍 0
with _clean_at7_root() as (root, path):
    block = _at7_block_of(path)
    full = drawing.check_file(path, stage="full", root=root)
print("clean full:", [i["code"] for i in full])
