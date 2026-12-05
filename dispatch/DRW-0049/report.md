# DRW-0049 rev1 出图回执

**候选已落盘，不能登记或派工：list 有 5 条阻断；七个 case 自查 7/7；独立评审未完成。**

## 产物

- `dispatch/DRW-0049/draft/DRAW-0049.md`：新增 728 行；未签名候选正本。
- `drawings/DRW-0049.rev1.json`：新增 698 行；与正本机器块相等，不是已验证注册投影。
- `run/m11/build_drw0049.py`：新增 180 行；按 PRD 原样提取七个命令并生成两份候选。
- `dispatch/DRW-0049/review-prompt.md`、`dispatch/DRW-0049/self-review.md`：分别新增 7、17 行；只读评审提示、失败收据及本地自评。
- 未改生产代码、测试、账本、ARCH、PRD、旧图纸或配置；未执行 Git 写操作。

## 证据

原生 `py` 报 `No installed Pythons found!`。以下以会话内 `py` 函数调用已安装的 Python 3.12.9，同样传入 `-X utf8`；未更改系统或仓库配置。`PYTHONPATH` 指向工作区 `src`，`PYTHONIOENCODING=utf-8`，禁写 bytecode。

`py -X utf8 run/m11/build_drw0049.py` → **0**

```text
rendered DRW-0049 rev1: 3 tasks, 7 cases
```

`py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0049/draft/DRAW-0049.md` → **2**

```text
E_TRACE_EMPTY /tasks/0/traces: traces 至少 1 个 req_ref + 1 个 ac_ref
  fix: 补 traces{prd:{id,rev,hash},req_refs:[...],ac_refs:[...]}，至少 1 个 req + 1 个 ac
E_TRACE_EMPTY /tasks/1/traces: traces 至少 1 个 req_ref + 1 个 ac_ref
  fix: 补 traces{prd:{id,rev,hash},req_refs:[...],ac_refs:[...]}，至少 1 个 req + 1 个 ac
E_ARCH_MODULE_UNKNOWN /architecture/modules/3/id: 模块 tests 不在 ARCH-0001 的 modules 里
  fix: 把 architecture.modules[].id 改成 ARCH 里存在的模块 id，或先在 ARCH 里登记该模块
E_ARCH_STALE /architecture/arch/revision: ARCH-0001 rev53 的消费切片无法与当前 rev54 证明等价，请核对订阅和快照，必要时升 drawing revision 重钉 rev54
  fix: 上游 ARCH 已升版则图纸升 revision 并把 architecture.arch.revision/hash 重钉到最新已注册 revision；若同版（pin 与最新同 revision）切片对不上则核对 architecture.adr 编号（两位/三位等价）与 modules/req_refs 订阅，同版不要升 revision
E_PLACEHOLDER_MISSING /: DRW-0049 rev1 既没有占位（DRW-0049.rev1.placeholder.json）也没有评审记录（DRW-0049.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
```

`py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0049/draft/DRAW-0049.md` → **2**

```json
[
  {
    "code": "E_TRACE_EMPTY",
    "severity": "block",
    "path": "/tasks/0/traces",
    "message": "traces 至少 1 个 req_ref + 1 个 ac_ref"
  },
  {
    "code": "E_TRACE_EMPTY",
    "severity": "block",
    "path": "/tasks/1/traces",
    "message": "traces 至少 1 个 req_ref + 1 个 ac_ref"
  },
  {
    "code": "E_ARCH_MODULE_UNKNOWN",
    "severity": "block",
    "path": "/architecture/modules/3/id",
    "message": "模块 tests 不在 ARCH-0001 的 modules 里"
  },
  {
    "code": "E_ARCH_STALE",
    "severity": "block",
    "path": "/architecture/arch/revision",
    "message": "ARCH-0001 rev53 的消费切片无法与当前 rev54 证明等价，请核对订阅和快照，必要时升 drawing revision 重钉 rev54"
  },
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0049 rev1 既没有占位（DRW-0049.rev1.placeholder.json）也没有评审记录（DRW-0049.rev1.review.json）：注册前必须落一条"
  }
]
```

AC 自查命令 → **0**（另以 PowerShell 读取 PRD 与期望逐字复算，亦为 7/7）：

```powershell
$code=@'
from collections import Counter
from pathlib import Path
import json
from codist.drawing import parse_document_bytes
from codist.drawing_schema import drawing_hash
root = Path('.')
block, findings = parse_document_bytes((root / 'dispatch/DRW-0049/draft/DRAW-0049.md').read_bytes())
assert not findings and block == json.loads((root / 'drawings/DRW-0049.rev1.json').read_bytes())
prd = json.loads((root / 'prd/PRD-0001.rev51.json').read_bytes())['machine']
cases = next(row for row in prd['acceptance'] if row['ac_id'] == 'AC-210')['verify']['cases']
steps = [step for task in block['tasks'] for step in task['steps']]
assert len(cases) == 7 and len({case['cmd'] for case in cases}) == 7
for case in cases:
    assert sum(step['run']['cmd'] == case['cmd'] and case['cmd'] in step['expect'] for step in steps) == 1
    assert case['cmd'].split()[-1] in block['tasks'][2]['declarations']['created']
counts = Counter(step['run']['cmd'] for step in steps if '.Ratchet.test_' in step['run']['cmd'])
assert counts == Counter(case['cmd'] for case in cases)
authorities = [item for task in block['tasks'] for item in task['declarations']['authority_of']]
assert len(authorities) == len(set(authorities)) and set(authorities) <= {edge['to'] for edge in block['architecture']['wiring']}
print('AC-210: 7/7 exact expect/run/declarations; 4/4 authorities consumed; Markdown == JSON')
print('drawing_hash=' + drawing_hash(block))
'@
py -X utf8 -c $code
```

```text
AC-210: 7/7 exact expect/run/declarations; 4/4 authorities consumed; Markdown == JSON
drawing_hash=f9c725237c9a54d0c46bfd3476dab54da73b9ca2379c211766d69928b763a1dd
```

## 评审

`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0049/review-prompt.md --out dispatch/DRW-0049/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo .` → **2**。首轮两次、项目内临时目录复试一次，均为 `exit=1 out_bytes=0`，app-server 初始化 `os error 5`。独立 P0/P1 未知；无通过结论。`self-review.md` 已先落盘，本地一轮 **P0=0 / P1=3**：可修的前置语法、非可判定命令和已有夹具复用已修；范围内无法兑现的合同留红，未标已修或通过。

## 交督导

1. **先解合同冲突**：裁决 T01/T02 如何声明间接 AC 验收而不依赖下游才创建的七个用例；为 `tests#m10-ratchet` 明确合法的测试 authority 映射。`@7` 不接受 task 顶层 `intent` 或 wiring 边上的 `resolution_by`，本候选保持步骤 `intent: green` 和入口有序 `resolution_by`。
2. **先定 REQ-184 生产承载，再派工**：不新造事件。现成 `ratchet_headroom@1` 只有可选 `milestone`，不足以承载逐文件额度、临时映射、拆分债和结算事实；需明确既有合法承载方式及真实门禁、启动和冻结接线的生产写权，而不是把 AC 降成测试标签。
3. **重钉与评审记录**：PRD rev51 canonical `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7` 不变；候选 ARCH rev53 canonical `6e05b152344a5a1e052ceceab3ed9ac840b433756118caafd287ed2a9b2edbc1`。已核对已登记 rev54 的 `0593bc1cf3de009c1dbbd08c3a609db92f769c21953d74b2a081aa7b3e001ffb`；登记前由督导重钉，若另登记测试映射则以最终合法版本为准。补 rev1 可核评审记录或占位后重跑 list；恢复独立通道后复审，不用本地自评表示放行。
4. **独立预分配**：T02 改前，按已存在的授权/棘轮门确认 `agents_config.py` 的约 +5 行有效分配、到期与拆分债；不给授权号、不拿本图新机制给自己开门。`arch_headroom.py` 和其他本图生产文件仍不超 400 行。
