"""RV-08 小探针：verbose 为何仍命中。"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

from codist.drawing_checks import (
    STDLIB_MODULES,
    TECH_COMMON_WORDS,
    _package_shaped,
    _tech_candidate_ok,
    _tech_from_command,
    _tech_from_text,
)

print("shaped:", _package_shaped("verbose"), "ok:", _tech_candidate_ok("verbose"))
print("common:", "verbose" in TECH_COMMON_WORDS, "stdlib:", "verbose" in STDLIB_MODULES)
text = "`{python} -m unittest tests.test_m5b_checks --verbose` 退出 0"
print("command:", _tech_from_command(text))
print("text:", sorted(_tech_from_text(text)))
