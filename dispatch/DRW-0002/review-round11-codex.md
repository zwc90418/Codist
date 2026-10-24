# 第 11 轮 codex 审查（T07 整体审查，只读）

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/review-round11-codex.log`。

**不能收：发现 2 个 p1、2 个 p2；无独立 p3。** 全程未修改文件、未联网、未提交 Git。

1. **p1｜实现缺陷：baseline 被擅自增加 `@1` 豁免。**  
   [drawing_relations.py:217](/F:/codist/src/codist/drawing_relations.py:217) 整段跳过额外约束，导致 `@1` baseline 同时缺“不得改实现”、交付 `command` 仍无 finding。合同 D-03 与任务书 §5.4 都没有这项豁免；“不判声明闭集”不能推出“不判 baseline”。[测试:148](/F:/codist/tests/test_drawing_relations.py:148) 反而锁定了错误行为，收据 §1 的概括也因此不完整。反例 A 见下。建议删除版本短路，由督导授权补齐旧 kind 测试的合法 `must_not`。这项缺陷**不等于**新 `@1` 能绕过另一个首次注册门禁。

2. **p1｜实现缺陷：重复编号能掩盖未处置缺口。**  
   [drawing_relations.py:303](/F:/codist/src/codist/drawing_relations.py:303) 用后一行覆盖前一行；同一编号先写 `open`、后写“已处置”，最终直接放行。[第279行](/F:/codist/src/codist/drawing_relations.py:279) 还会合并重复缺口编号，使两个不同缺口共用一条处置。反例 B1/B2 均返回 `[]`。建议重复缺口编号、重复或冲突处置行报 `E_DRY_RUN_OPEN`，并补拒绝测试。收据虽披露此边界，披露不能替代“逐条处置”门禁。

3. **p2｜测试/夹具问题：两份负例含额外错误，测试只查目标码存在。**  
   [module-unreachable.md:170](/F:/codist/tests/fixtures/relations/module-unreachable.md:170) 额外报 `E_ORPHAN_AUTHORITY`；[entrypoint-created-twice.md:252](/F:/codist/tests/fixtures/relations/entrypoint-created-twice.md:252) 也有孤立 authority，且结构层先报 `E_ID_DUPLICATE`。[测试:84](/F:/codist/tests/test_drawing_relations.py:84) 的 `assertIn` 无法发现这些附带错误。反例 D 可复跑。建议清掉孤立 authority，并断言完整错误集合；重复入口的 `E_ID_DUPLICATE` 是现有唯一性规则的必然结果，应明确允许双码，不能为夹具放宽规则。

4. **p2｜合同/口径问题：“这一稿”采用子串匹配，旧稿能冒充本稿。**  
   [drawing_relations.py:360](/F:/codist/src/codist/drawing_relations.py:360) 会让 revision 1 接受仅写 `rev10` 的记录，反例 C 返回 `[]`。实现符合[任务书:72](/F:/codist/dispatch/DRW-0002/T07/prompt.md:72) 的字面口径，因此应由督导改口径：至少精确匹配版本 token，更可靠的是明确干跑对象并校验完整 hash，再同步实现和测试。

以下脚本只在内存里模拟文件，可直接复跑上述反例：

```powershell
$env:PYTHONPATH='src'
@'
import json
from pathlib import Path
from unittest.mock import patch
from codist.drawing_relations import check_relations
from codist import drawing

root = Path.cwd() / "__t07_memory_probe__"
def codes(block):
    findings = []
    check_relations(block, findings, root)
    return [f["code"] for f in findings]

# A：@1 同时违反两项 baseline 约束，仍返回 []
for version in (1, 2):
    print("A", version, codes({
        "schema": f"codist/drawing@{version}",
        "tasks": [{"task_id": "T01", "kind": "baseline",
                   "must_not": [], "deliverables": [{"kind": "command"}]}]
    }))

block = {"schema": "codist/drawing@2",
         "drawing_id": "DRW-9991", "revision": 1, "tasks": []}
original = Path.read_text
def dry(text):
    files = {
        root/"drawings/DRW-9991.md":
            "```codist-drawing\n"+json.dumps(block)+"\n```",
        root/"dispatch/DRW-9991/dry-run.md": text
    }
    def read(path, *args, **kwargs):
        if path in files:
            return files[path]
        return original(path, *args, **kwargs)
    with patch.object(Path, "read_text", read):
        return codes(block)

table = "| # | 处置 |\n|---|---|\n"
print("B1", dry("rev1\n## 缺口\n1. x\n"+table+
                "|1|open|\n|1|已处置|\n"))
print("B2", dry("rev1\n## 缺口\n1. x\n1. y\n"+table+
                "|1|已处置|\n"))
print("C", dry("rev10\n## 缺口\n1. x\n"+table+
               "|1|已处置|\n"))

for name in ("module-unreachable", "entrypoint-created-twice"):
    findings = drawing.check_file(
        f"tests/fixtures/relations/{name}.md", stage="list")
    print("D", name, [f["code"] for f in findings])
'@ | & E:\python\python.exe -B -
```

其余审查结果：

- **关系判据**：直接造块验证了闭包缺创建者时报错，补 `depends_on`、`prerequisite` 或传递依赖后不报；`unittest` 不误命中；双 creator 报错并点名双方。同 creator 重复不报关系码，符合钉死口径，但完整校验仍有重复 ID 检查。
- **flag 签名**：`codist.plan --write` / `--check` 视为同一入口，符合 §5.1，作为模块入口的保守判断可以接受；不能据此声称两种操作具有相同能力。
- **模块触达**：不同前缀、均无 wiring 时分别报错；共享前缀归并已获 R1/F2 裁决，收据明确写了“合同待补口径”。两张真图的每个模块 ID 本身都有 wiring，均不依赖这项归并才能通过。
- **干跑**：三个内存 root 分别得到“不报／不报／`E_DRY_RUN_MISSING`”。五份模拟记录覆盖了四种未处置词、缺行、有效处置、重复编号、无缺口标题、已注册重复；已注册重复保留处置检查。无缺口标题会按零缺口放行，符合已披露边界。DRW-0001 实际枚举到 **0** 个缺口，DRW-0002 为 **13** 个。
- **夹具与收据**：C-03/C-04/C-05 确实各只报目标码。baseline 正例完整校验只报 `E_CONFIRMATION_MISSING`，只能算 baseline 约束放行；任务书允许无关码，因此不另列缺陷。两份假 dry-run 已删除、无残留，§R1 与删除记录相符，§7 未保留已作废的“支撑文件 created”条目。
- **无伤验证**：指定核心文件、码表及共享夹具均未动；新模块 **387 行**。两图完整校验、六项注册门禁、`stage list` 均无 finding；进度重新派生与文件一致；账本校验、doctor 退出 0；portability 清理 **0**、冻结 **69**；scope 自审 **0 条**。
- **测试限制**：T07 **24 tests OK / 0 skip**，使用内存文件系统替身；全仓收集到 **726** 条，未执行会写临时文件的全量测试。`drawing check` full 和 `plan --check` 原样 CLI 会创建锁或进入写入流程，本轮使用其校验/比较函数，没有将其表述为原样 CLI 复跑。

不能收；p1：baseline `@1` 未授权豁免、重复编号/处置覆盖导致未处置缺口放行。
tokens used
93,582
**不能收：发现 2 个 p1、2 个 p2；无独立 p3。** 全程未修改文件、未联网、未提交 Git。

1. **p1｜实现缺陷：baseline 被擅自增加 `@1` 豁免。**  
   [drawing_relations.py:217](/F:/codist/src/codist/drawing_relations.py:217) 整段跳过额外约束，导致 `@1` baseline 同时缺“不得改实现”、交付 `command` 仍无 finding。合同 D-03 与任务书 §5.4 都没有这项豁免；“不判声明闭集”不能推出“不判 baseline”。[测试:148](/F:/codist/tests/test_drawing_relations.py:148) 反而锁定了错误行为，收据 §1 的概括也因此不完整。反例 A 见下。建议删除版本短路，由督导授权补齐旧 kind 测试的合法 `must_not`。这项缺陷**不等于**新 `@1` 能绕过另一个首次注册门禁。

2. **p1｜实现缺陷：重复编号能掩盖未处置缺口。**  
   [drawing_relations.py:303](/F:/codist/src/codist/drawing_relations.py:303) 用后一行覆盖前一行；同一编号先写 `open`、后写“已处置”，最终直接放行。[第279行](/F:/codist/src/codist/drawing_relations.py:279) 还会合并重复缺口编号，使两个不同缺口共用一条处置。反例 B1/B2 均返回 `[]`。建议重复缺口编号、重复或冲突处置行报 `E_DRY_RUN_OPEN`，并补拒绝测试。收据虽披露此边界，披露不能替代“逐条处置”门禁。

3. **p2｜测试/夹具问题：两份负例含额外错误，测试只查目标码存在。**  
   [module-unreachable.md:170](/F:/codist/tests/fixtures/relations/module-unreachable.md:170) 额外报 `E_ORPHAN_AUTHORITY`；[entrypoint-created-twice.md:252](/F:/codist/tests/fixtures/relations/entrypoint-created-twice.md:252) 也有孤立 authority，且结构层先报 `E_ID_DUPLICATE`。[测试:84](/F:/codist/tests/test_drawing_relations.py:84) 的 `assertIn` 无法发现这些附带错误。反例 D 可复跑。建议清掉孤立 authority，并断言完整错误集合；重复入口的 `E_ID_DUPLICATE` 是现有唯一性规则的必然结果，应明确允许双码，不能为夹具放宽规则。

4. **p2｜合同/口径问题：“这一稿”采用子串匹配，旧稿能冒充本稿。**  
   [drawing_relations.py:360](/F:/codist/src/codist/drawing_relations.py:360) 会让 revision 1 接受仅写 `rev10` 的记录，反例 C 返回 `[]`。实现符合[任务书:72](/F:/codist/dispatch/DRW-0002/T07/prompt.md:72) 的字面口径，因此应由督导改口径：至少精确匹配版本 token，更可靠的是明确干跑对象并校验完整 hash，再同步实现和测试。

以下脚本只在内存里模拟文件，可直接复跑上述反例：

```powershell
$env:PYTHONPATH='src'
@'
import json
from pathlib import Path
from unittest.mock import patch
from codist.drawing_relations import check_relations
from codist import drawing

root = Path.cwd() / "__t07_memory_probe__"
def codes(block):
    findings = []
    check_relations(block, findings, root)
    return [f["code"] for f in findings]

# A：@1 同时违反两项 baseline 约束，仍返回 []
for version in (1, 2):
    print("A", version, codes({
        "schema": f"codist/drawing@{version}",
        "tasks": [{"task_id": "T01", "kind": "baseline",
                   "must_not": [], "deliverables": [{"kind": "command"}]}]
    }))

block = {"schema": "codist/drawing@2",
         "drawing_id": "DRW-9991", "revision": 1, "tasks": []}
original = Path.read_text
def dry(text):
    files = {
        root/"drawings/DRW-9991.md":
            "```codist-drawing\n"+json.dumps(block)+"\n```",
        root/"dispatch/DRW-9991/dry-run.md": text
    }
    def read(path, *args, **kwargs):
        if path in files:
            return files[path]
        return original(path, *args, **kwargs)
    with patch.object(Path, "read_text", read):
        return codes(block)

table = "| # | 处置 |\n|---|---|\n"
print("B1", dry("rev1\n## 缺口\n1. x\n"+table+
                "|1|open|\n|1|已处置|\n"))
print("B2", dry("rev1\n## 缺口\n1. x\n1. y\n"+table+
                "|1|已处置|\n"))
print("C", dry("rev10\n## 缺口\n1. x\n"+table+
               "|1|已处置|\n"))

for name in ("module-unreachable", "entrypoint-created-twice"):
    findings = drawing.check_file(
        f"tests/fixtures/relations/{name}.md", stage="list")
    print("D", name, [f["code"] for f in findings])
'@ | & E:\python\python.exe -B -
```

其余审查结果：

- **关系判据**：直接造块验证了闭包缺创建者时报错，补 `depends_on`、`prerequisite` 或传递依赖后不报；`unittest` 不误命中；双 creator 报错并点名双方。同 creator 重复不报关系码，符合钉死口径，但完整校验仍有重复 ID 检查。
- **flag 签名**：`codist.plan --write` / `--check` 视为同一入口，符合 §5.1，作为模块入口的保守判断可以接受；不能据此声称两种操作具有相同能力。
- **模块触达**：不同前缀、均无 wiring 时分别报错；共享前缀归并已获 R1/F2 裁决，收据明确写了“合同待补口径”。两张真图的每个模块 ID 本身都有 wiring，均不依赖这项归并才能通过。
- **干跑**：三个内存 root 分别得到“不报／不报／`E_DRY_RUN_MISSING`”。五份模拟记录覆盖了四种未处置词、缺行、有效处置、重复编号、无缺口标题、已注册重复；已注册重复保留处置检查。无缺口标题会按零缺口放行，符合已披露边界。DRW-0001 实际枚举到 **0** 个缺口，DRW-0002 为 **13** 个。
- **夹具与收据**：C-03/C-04/C-05 确实各只报目标码。baseline 正例完整校验只报 `E_CONFIRMATION_MISSING`，只能算 baseline 约束放行；任务书允许无关码，因此不另列缺陷。两份假 dry-run 已删除、无残留，§R1 与删除记录相符，§7 未保留已作废的“支撑文件 created”条目。
- **无伤验证**：指定核心文件、码表及共享夹具均未动；新模块 **387 行**。两图完整校验、六项注册门禁、`stage list` 均无 finding；进度重新派生与文件一致；账本校验、doctor 退出 0；portability 清理 **0**、冻结 **69**；scope 自审 **0 条**。
- **测试限制**：T07 **24 tests OK / 0 skip**，使用内存文件系统替身；全仓收集到 **726** 条，未执行会写临时文件的全量测试。`drawing check` full 和 `plan --check` 原样 CLI 会创建锁或进入写入流程，本轮使用其校验/比较函数，没有将其表述为原样 CLI 复跑。

不能收；p1：baseline `@1` 未授权豁免、重复编号/处置覆盖导致未处置缺口放行。
