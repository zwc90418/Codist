from pathlib import Path

p = Path("dispatch/DRW-0002/dry-run.md")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "12053f6abf1b9b2679b1d5f787ff8921d72347e2c7725ef0900623e0b98e2f25",
    "89c02af6a951a370c2d8b2e083148669d12188ead46cd1f5146956cbedfec4fa",
)
s = s.replace(
    "`reviews/DRW-0003.rev17.review.json` 仍有盘符，EP-04 `portability` 退 2 由 `test_contract_e2e` 的 `expected_exits` 记录。",
    "`reviews/DRW-0001.rev29/rev30` 与 `reviews/DRW-0003.rev17` 仍有盘符，EP-04 `portability` 退 2 由 `test_contract_e2e` 的 `expected_exits` 与外部文件/码集合断言记录。",
)
p.write_text(s, encoding="utf-8")
print("updated")
