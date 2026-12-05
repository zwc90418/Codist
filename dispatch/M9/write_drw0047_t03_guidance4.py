import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T03 第四轮：评审照旧发起，读不到不算阻塞

## 先解释你两轮报的 EPERM

查实是**文件权限**，不是你的判断错：宿主的评审子进程在沙箱里写出正式报告与 `candidate.json`，
生成的是「只有 SYSTEM、Administrators、OWNER RIGHTS 三类」的受限 DACL。督导已经把已有报告和
`review-runs` 目录的读权限补上了；但**新评审写出的报告仍可能沿用受限 DACL**，所以本轮这样处理：

- 读得到：照常核对结论与 findings。
- 读不到：**不算阻塞**。以桥回执里的 dispatch、run、轮次、请求 sha256、报告路径、报告 sha256 为凭证，
  在 `report.md` 里写明「报告正文未读取，结论分类留给督导验收时复核」，然后照常收尾。

督导验收时会自己读那份报告并分类 findings（上一份是 `pass-with-notes`，只有 1 条不阻断的 P3：
累计预算用例区分不了「读取前拒绝」与「读完再拒绝」）。你不必替督导做这一步，也不许把没读到的报告写成已核对。

## 本轮做这些

1. 向宿主桥发起**本轮绑定**的自审第 1 轮（只读，评审人不会跑测试套件）。
2. 等回执 `completed` 后，按上面两条处理结果。
3. 更新 `report.md` 与 `receipt.md` 为本轮内容：引用本轮回执与报告 sha256；门禁表逐行写全
   （每行首列只写门禁编号，同行恰好一个证据文件、一个退出码、一个 sha256），照抄既有原证。
4. 发布 `ready_to_accept`。

## 三条红线不变

- 不改 `src/codist/review_channel.py` 与测试：实现已定稿（1402 行，净减 8）。
- `C-01` 是改实现之前的原始红证：不重跑、不覆盖。
- 三处报告夹具是已登记的图纸例外：不回退、不改回两字段。

## 只读引用

- reviews/D-dbccef5612404842b869be2051835b0e.json
- dispatch/DRW-0047/T03/review-result-1.json
- dispatch/DRW-0047/T03/report.md
- dispatch/DRW-0047/T03/receipt.md
- src/codist/review_channel.py
- tests/test_review_bridge.py
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T03", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T03/task_guidance.md").stat().st_size, "bytes")
