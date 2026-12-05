import json
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import supervisor_preview

TEXT = """# DRW-0045/T01 修复轮要点（上一轮自审 2 P1 + 3 P2）

## 本班职责

上一轮 T01 的九门与回归已全绿，但第 3 轮自审判定 fail：2 条 P1（F-12、F-13）与 3 条 P2（F-16、F-17、F-18）未清。
本轮是新派工（新 dispatch，轮次从 1 重新计），只做这 5 条的修复与验证；不改已通过的部分，不放宽任何门禁，不扩大写集。

## 逐条要做的事

1. **F-12（P1）超限请求的回执没有可匹配身份**：请求超过读取上限时，拒绝回执里的请求身份与摘要为空，
   而 worker 侧要求四个字段全匹配才处理失败，于是 worker 会一直等。要让「无法完整读取请求」的拒绝
   也带双方都能验证的关联：固定 dispatch、run、轮次的匹配规则，摘要字段按同一规则处理（超限时不得
   退化成空串后仍要求相等），并给 worker 侧一个显式的拒绝分支。读取上限与跨 run 隔离保留。
   用例覆盖：超过上限的普通文件、目录项、以及不可读的普通文件。
2. **F-13（P1）迟到报告仍可能被收口采用**：宿主在报告已落盘之后判超时，只清空了回执里的报告路径，
   正式报告本身仍在原处，收口扫描会把它选中；回执缺失时当前实现默认放行。要让启用桥的运行以
   宿主确认的完成为唯一放行条件：回执缺失或状态不是完成，一律不许采用该报告；超时之后新出现的
   报告不得用于收口。未启用桥的既有直调路径要显式区分，不能靠「回执不存在」来兼容。
   用例覆盖：报告先落盘、随后判超时；以及回执替换失败时只在内存里的情形。
3. **F-16（P2）回执读取上限与写入不匹配**：写端把请求里被忽略的未知键原样带进回执，合法但很长的
   未知键会让回执超过读端固定的截读上限，成功执行被判成不可用。要给回执单独定大小合同：写端
   保证序列化后不超过读取上限（超长未知键截断或省略并留标记），读端用同一常量校验并在越界时给出
   可区分的拒绝，而不是解析异常后直接判不可用。用例：让被忽略的键接近请求上限，断言执行成功且回执可读。
4. **F-17（P2）重复投递撤销已完成轮次**：同一轮第二次投递返回拒绝回执并覆盖了该轮已完成的结果，
   收口端据此把原本可用的报告判成不可用。拒绝回执不得改写该轮首次成功执行的结果：要么独立命名，
   要么保留成功内容并在拒绝回执里标明拒绝原因；收口判定只认该轮首次成功执行的结论。
   用例：成功之后重复投递，再按收口条件核对，必须仍然允许采用。
5. **F-18（P2，R20）摘要读取没有绑定到已验收的对象**：摘要函数收到路径后重新打开文件，
   类型与大小检查针对的是先前一次解析得到的对象，哈希针对后来打开的对象，二者可能不是同一个。
   要从已验收的目录句柄打开输入，并在同一个打开对象上完成类型、大小检查与有界读取后再算摘要；
   不得用路径二次解析。用例：用目录符号链接或替换竞态证明会被拒绝。

## 验收与收尾

- 先红后绿：5 条各写能复现现状的用例，先落红证再改实现；红证 mtime 必须早于实现文件。
- 全部回归跑道照旧跑：既有自审用例与评审通道用例、以及上一轮的 185 条回归，一条都不许改断言。
- 架构检查必须干净，findings 为空；通道文件先腾再增，净增不得超过棘轮余量；两个 400 行文件的净增为 0。
- 自审按桥的新流程走：写请求文件、等宿主执行、读结论修复、下一轮；轮次上限 3。第 3 轮仍不过就
  写报告说明卡在哪条判据，不许自行豁免或改判，也不许退回在 worker 里直接执行评审进程。
- 评审落地后再写报告；报告里逐条写 5 条的状态、红证与绿证路径、以及最后一轮评审结论。

## 只读引用

- src/codist/review_channel.py
- src/codist/worker.py
- src/codist/worker_prompt.py
- tests/test_review_bridge.py
- tests/test_review_channel.py
- tests/test_worker_contract.py
- reviews/D-56a741e4cccc4f7abe0b33089f03eaa6-r3.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0045", "T01", TEXT, now=now)
print(json.dumps(receipt.__dict__ if hasattr(receipt, "__dict__") else receipt, ensure_ascii=False, indent=2, default=str))
path = root / "dispatch" / "DRW-0045" / "T01" / "task_guidance.md"
print("written:", path, path.stat().st_size, "bytes")
