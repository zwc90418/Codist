**结论：暂不可进入督导复核。P0=0，P1=5，P2=3。** 特别审查的 `checklist.py` 改动存在可复现的棘轮绕过，属于 P1。

已核实 HEAD、图纸 rev2、完整 `drawing_hash` 与 seq188 一致。全程未修改文件、未执行 Git 写操作。

**P1**

1. **施工收据与报告缺失。**  
   位置：`dispatch/DRW-0015/T01…T08/receipt.md`、`dispatch/M5/D2/report.md`。这九个文件目前均不存在。七项 AC 确实逐字绑定了对应 `steps[].run`，但无法核对施工轮实际退出码、stdout、全量测试数及零 skip；不能认定已完成，也没有依据指控伪造运行。  
   **修复：**施工方逐项实跑并补齐收据；写盘命令在规定副本执行，记录每个 C-xx 的命令、实际退出码、摘要及验证对象。否则不满足 M1 和 T08 收口条件。

2. **派生基线会自动放行未经认领的新能力。**  
   位置：[checklist.py:354](/F:/codist/src/codist/checklist.py:354)、`repo_capability_claims()`。  
   纯内存加入不存在的 `cli:codist.next#check` 后，实际结果是：
   ```text
   claimed_by = AC-09
   claim issues = []
   inventory equality = True
   ratchet findings = []
   ```
   原因是只搜索子命令 token `check`，命中无关 AC，再自动加入基线。当前已有错配：`next --json → AC-08`、`prd confirm → AC-114`。无条件 `__main__ → AC-128` 回退也缺少关联验证。  
   **修复：**取消“当前枚举缺什么就自动补什么”；采用独立、明确的增量能力清单，并逐项验证完整命令与已注册图纸任务、REQ/AC 的关联。否则 REQ-63 棘轮失效。

3. **图纸漂移会使影响下限检查由拒绝变成通过。**  
   位置：[impact.py:122](/F:/codist/src/codist/impact.py:122)、[impact_prd.py:162](/F:/codist/src/codist/impact_prd.py:162)。  
   原始 `lower-bound-bad` 夹具退出 **2**；仅在内存中把图纸 revision 从 1 改为未注册的 2，检查就退出 **0**。`_drawing_scopes()` 静默跳过该图，候选下限变空，消费者随即放行。  
   **修复：**从已验证的注册快照读取 scope；已有注册记录却无法恢复对应内容时，明确报错退出 2，不能降格为“无映射”。补图纸漂移、注册数据不可读的消费者反例。否则 AC-131 的下限可被绕过。

4. **`next` 混用注册事件与未验证正文，且冷启动预检漏报。**  
   位置：[next.py:71](/F:/codist/src/codist/next.py:71)、[next.py:251](/F:/codist/src/codist/next.py:251)、[next_model.py:144](/F:/codist/src/codist/next_model.py:144)。  
   `_read_drawing()` 未核对正文 hash/revision。内存中将 T01 改成 T99 后，输出建议派工 **DRW-0015/T99**，且 `missing=[]`。此外，尚未注册的 PRD/ARCH 无法产生 review fact；已有候选文档但缺评审时，会漏掉评审/占位缺口。  
   **修复：**注册任务只取匹配事件的可信快照；漂移应形成阻塞。候选制品另建明确的预检事实，不能因未注册而省略缺口。补实际采集层测试，不能只测试手工构造的 facts。影响 AC-49/126。

5. **增量合并未实现承诺的原子写。**  
   位置：[claims.py:56](/F:/codist/src/codist/claims.py:56)、[claims_store.py:30](/F:/codist/src/codist/claims_store.py:30)。  
   有新增条款时仍直接 `Path.write_text()` 截断原文件；写入失败或进程中断可能丢失全部既有 verdict/摘要。正常路径的值保留与幂等不能覆盖此问题。  
   **修复：**完整序列化后写同目录临时文件，再原子替换；增加写入/替换失败时原文件字节不变的测试。图纸 T06/D-02 明确要求原子写，且关系到 AC-130 的既有判定保护。

**P2**

1. **图纸声明的三个符号不存在。**  
   位置：[prd.py:317](/F:/codist/src/codist/prd.py:317)、[impact.py:226](/F:/codist/src/codist/impact.py:226)。运行时确认缺少 `prd.confirm`、`impact.prd_candidates`、`impact.check`。  
   **修复：**实现声明的函数并让 CLI 真正调用，增加消费者测试。CLI 可运行不等于图纸 wiring/produces 已交付。

2. **新增确认命令缺参数退出 3。**  
   位置：[prd.py:393](/F:/codist/src/codist/prd.py:393)、[test_cli_errors.py:64](/F:/codist/tests/test_cli_errors.py:64)。实跑 `codist prd confirm` 返回 **3**，不满足本次要求的 2。  
   **修复：**在模块入口明确处理新增 `confirm` 的用法错误，统一入口继续透传；补直接入口与统一入口均退出 2 的测试。不要将所有返回 3 粗暴转换为 2。

3. **安装验证允许 skip，且只比较 help 首行。**  
   位置：[test_cli_install.py:85](/F:/codist/tests/test_cli_install.py:85)、[test_cli_install.py:119](/F:/codist/tests/test_cli_install.py:119)。  
   安装命令确实离线，也清除了 `PYTHONPATH`；但缺 setuptools 时 unittest 可成功退出并跳过关键证明，不符合 T08 零 skip 条件。  
   **修复：**验收环境预备离线构建依赖，缺失时明确失败；比较完整 help，并增加安装后的实际子命令与错误退出码等价检查。

关于“不改 `docs/**`”的具体替代方案：保留冻结文件与摘要，在 `src/checklist.py` 中维护可审查的八项增量映射：统一入口→AC-128、init→AC-127、reset→AC-130、prd-candidates→AC-131、next→AC-49、next 的 json/preflight→AC-126、prd confirm→AC-129。每项验证真实 PRD 链接及注册图纸关联；清单不随 inventory 自动增长。这样可保留现有集合相等测试，并新增上述 `next#check` 必须拒绝的反例，无需修改冻结文档。

七项核对结果如下：

| 检查项 | 判定 |
|---|---|
| AC 与 step | 静态绑定齐全；施工实跑收据缺失 |
| 范围纪律 | 当前改动路径符合限定；未见禁区文件变更 |
| T06 合并 | 正常合并保留值；真实 1217 条记录无新增，文件与 HEAD 字节相同；无确认 reset 退出 2；原子性不合格 |
| T04 等价性 | 已测转发等价；缺参退出码有例外；安装验证未实跑 |
| T02 预检 | 排序、只读及五类人工 facts 测试通过；真实采集层有上述缺口 |
| T07 候选集 | diff/排序测试通过；正常坏夹具退出 2；漂移可绕过下限 |
| T08 收口 | 无收据，不能确认全量、七入口及计划再生完成 |

本次两批共运行 **60 项测试：59 项通过，1 项因只读权限无法验证**——`plan --check` 尝试打开 `ledger/.lock` 被拒，这不计为产品缺陷。四条其余门禁及图纸 `--stage list` 通过；全量、安装和写盘步骤未复跑。

**最终结论：P0=0 / P1=5，不满足进入督导复核所需的 P0=0 / P1=0。**