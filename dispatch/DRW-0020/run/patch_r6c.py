"""One-off: r6 P2 — §5.3 prose must name require_receipt_for_submit for c4."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")
old = (
    "本图的测试只断言这两侧**自身**的拒绝面（`Receipt.test_c4` 断言空/坏收据被 `check_receipt` 拒，\n"
    "`Authority` 断言 worker 写 coverage 最终判定被 `require_role` 拒）；“提交入口真的调用了它们”由\n"
    "DRW-0021 的 Submit 类证明。"
)
new = (
    "本图的测试只断言这两侧**自身**的判定（`Receipt.test_c4` 直接验证 "
    "`require_receipt_for_submit(submission, requested)`：无收据 / 收据与 requested 不符 → 拒绝，"
    "合法收据 → 放行；`check_receipt` 只是它的前置形状校验，不在 c4 里冒充判定），"
    "`Authority` 断言 worker 写 coverage 最终判定被 `require_role` 拒；"
    "“提交入口真的调用了它们”由 DRW-0021 的 Submit 类证明。"
)
if old not in t:
    print("MISS")
t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
