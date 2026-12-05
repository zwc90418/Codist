"""RV-12 探针：命名正则只接受轮次后缀，不再接受任意多后缀。"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

from tests.test_artifact_review import REVIEW_NAME

for name in (
    "DRW-0017.rev1.review.r1.md",
    "DRW-0017.rev1.review.r2.md",
    "DRW-0017.rev1.review.md",
    "DRW-0017.rev1.md",
    "DRW-0017.rev1.123.bad.extra.md",
    "DRW-0017.rev1.review.r1.extra.md",
):
    print(f"{name:42} -> {bool(REVIEW_NAME.match(name))}")
