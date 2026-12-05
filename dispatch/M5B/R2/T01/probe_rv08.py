"""RV-08 r2 探针：技术选型误判/漏判边界。"""
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from codist.drawing_checks import _tech_from_text, _tech_mentions, check_tech_subset
from tests import arch_support
from tests.test_m5b_checks import _clean_at7_block

with tempfile.TemporaryDirectory() as tmp:
    arch_support.install(Path(tmp))

for text in [
    "run `{python} -m codist.arch_register`",
    "`{python} -m unittest tests.test_m5b_checks --verbose` 退出 0",
    "import concurrent.futures",
    "pip install requests",
    "import requests",
    "{python} -m uvicorn app:app",
    "use requests for HTTP",
]:
    print(repr(text), "->", sorted(_tech_from_text(text)))

b = _clean_at7_block()
b["tasks"][0]["steps"][0]["do"] = "run `{python} -m codist.arch_register`"
print("mentions:", _tech_mentions(b))
