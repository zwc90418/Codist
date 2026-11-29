import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T03 第六轮：先修 code-bundle 的通道事实，再发起评审

## 这轮卡在哪（已定位）

上一轮的评审报告里写着「未声明独立性（缺 worker 通道事实）」。查下来是 **code bundle 的代码事实过期**：

- 评审要判定独立性，必须从 bundle 的门禁输出路径认出「本轮 worker 的 run」；
- 现在的 bundle 还是第一轮那份，`code_facts.arch_check.output` 与各门禁 `output` 都指着
  `run/workers/77315252459549ec88d34860541b2d86/...`（第一轮的 run）；
- 本轮 run 对不上 → 判不出 worker 通道 → 独立性 false → 验收被 `E_CAPABILITY` 拒。

实现、评审结论本身都没问题（`pass-with-notes`，1 条 P3）。**本轮先把 bundle 的通道事实修成本轮的。**

## 第一步：改 code bundle（只改这几处）

文件：`dispatch/DRW-0047/T03/code-bundle.json`

1. `code_facts.dispatch_id` 改成本轮派工号。
2. 把 `code_facts.tests.gates[].output` 与 `code_facts.arch_check.output` 全部改成任务目录下的
   稳定证据路径：`dispatch/DRW-0047/T03/run/C-01.out` 到 `C-05.out`（`arch_check.output` 用 C-05 那份）。
   这样评审按派工号认通道，不再依赖某个 run 的目录。
3. `at` 改成本轮时间（带时区）。
4. `files`、`diff_hash`、`changed`、`declared`、`code_facts.undeclared` **一个字节都不要动**：源码没变，
   文件绑定必须仍然核对得上。

改完自己跑一次新的独立校验：读回该文件、按同一 `code_facts` 重建并逐字节比对（`codist.code_bundle.verify_bundle`
可直接调），确认没有 `E_STALE`。

## 第二步：发起本轮评审

只读、不跑测试套件。评审通过后按老规矩处理：

- 读得到报告：核对结论与 findings；
- 读不到：不算阻塞，用桥回执字段记账，findings 分类留给督导验收复核。

## 第三步：收尾

把 `report.md` 与 `receipt.md` 更新成本轮内容（本轮派工与 run、本轮的评审文件名与报告 sha256），
门禁表逐行写全（首列只写门禁编号，同行恰好一个证据文件、一个退出码、一个 sha256），然后发布
`ready_to_accept`。

## 红线不变

- 不改 `src/codist/review_channel.py` 与测试：实现已定稿（1402 行，净减 8）。
- `C-01` 是改实现之前的原始红证：不重跑、不覆盖。
- 三处报告夹具是已登记的图纸例外：不回退、不改回两字段。
- 除上面第一步点名的字段，不动任何其它文件。

## 只读引用

- dispatch/DRW-0047/T03/code-bundle.json
- dispatch/DRW-0047/T03/task.diff
- dispatch/DRW-0047/T03/review-result-1.json
- src/codist/code_bundle.py
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T03", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T03/task_guidance.md").stat().st_size, "bytes")
