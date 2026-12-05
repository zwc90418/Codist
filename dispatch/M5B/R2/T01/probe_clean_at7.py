"""探查：用真实 ``drawing.check_file(stage='full')`` 跑干净 @7 图，打印 warning。"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

from codist import drawing
from tests.test_m5b_checks import _clean_at7_root

with _clean_at7_root() as (root, path):
    findings = drawing.check_file(path, stage="full", root=root)
print("total findings:", len(findings))
for item in findings:
    print(item["severity"], item["code"], item["path"], item["message"][:80])
