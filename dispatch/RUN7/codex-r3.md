r2 **P1-01 在图纸声明层面关闭，P2-03 的历史快照标注问题关闭**。另发现 rev3 的进度摘要尚有残留：实际是 **10 个夹具**，不是 11 个。

本次仅只读比对文件、计算摘要；未运行测试套件或 `codist drawing check`。

**Findings（按严重度排列）**

1. **P1｜tool 合同｜原 P1-03 未关闭：负例错误码闭集无法表达账本业务码。**  
   [drawing_checks.py:1624](/E:/codist_run7/tool/src/codist/drawing_checks.py:1624) 强制 `negative.error_code ∈ DRAWING_CODES`，而 [ledger_codes.py:7](/E:/codist_run7/tool/src/codist/ledger_codes.py:7) 登记的 `E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH`、`E_CAPABILITY` 不在该集合中。[码表 §8.22](/E:/codist_run7/docs/DRAWING-CODES.md:375) 又要求填写真实返回码。  
   **责任归工具维护者**。当前统一填写 `E_FIELD_MISSING` 只能证明静态闭集允许，不能证明实际返回正确；不能要求图纸作者伪造业务码来消除此项。

2. **P2｜图纸配套文档｜rev3 当前事实摘要未完全同步。**  
   [progress.md:378](/E:/codist_run7/docs/progress.md:378)、[progress.md:382](/E:/codist_run7/docs/progress.md:382) 仍写“11 个夹具”；rev2 有 11 个，rev3 删除 `missing_sql.json` 后实际为 **10 个**。此外，[progress.md:363](/E:/codist_run7/docs/progress.md:363) 仍宣称“当前 M1 图纸以 rev2 为准”。  
   **作者可修复**：更新数量和当前版本指向即可；没有发现夹具漏声明或多余夹具。此项是当前摘要残留，不重开原 §3–§6 历史快照标注问题。

3. **P2｜tool/plugin 合同｜原 P2-02 未关闭：插件入口不自动记录门禁调用。**  
   [插件入口:10](/E:/codist_run7/plugins/codist/bin/codist.cmd:10) 执行后直接退出；[工具入口:24](/E:/codist_run7/tool/bin/codist.cmd:24) 才追加 `gates.log`。[rev3 日志:69](/E:/codist_run7/run/gates.log:69) 的两条记录明确标为 `ANNOTATION (not an invocation)`。  
   **责任归入口维护者**。作者已如实标注，现有注释不能提升为自动调用收据，也不应补造历史调用行。

4. **P2｜tool 合同文档｜原 P2-05 未关闭：AST 说明遗漏冷启动例外。**  
   [码表:359](/E:/codist_run7/docs/DRAWING-CODES.md:359) 和其源常量 [drawing_codes.py:476](/E:/codist_run7/tool/src/codist/drawing_codes.py:476) 无条件要求方法按 AST 存在；实现 [drawing_checks.py:1132](/E:/codist_run7/tool/src/codist/drawing_checks.py:1132) 明确允许已声明、尚未创建的文件将方法验证留到实现阶段。  
   **责任归工具合同维护者**。图纸作者可记录边界，无须预写测试满足过时说明。

5. **P2｜skill 合同｜字段教程与 schema 冲突仍存在。**  
   [SKILL.md:136](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:136) 示例使用 `arch.id`，实际要求 `architecture.arch.arch_id`；[SKILL.md:251](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:251) 要求任务 `scope`，但 [drawing_schema.py:33](/E:/codist_run7/tool/src/codist/drawing_schema.py:33) 的任务闭集不允许该字段。  
   **责任归 skill 维护者**。rev3 使用合法 pin 和 `declarations`，不应要求作者改回不合法字段。两个字段冲突合计一项教程一致性 finding。

**其余复核结果**

| 检查项 | 结果与证据 |
|---|---|
| P1-01：命令与目标边 | [W-01](/E:/codist_run7/drawings/DRW-0001.md:371) 已声明 `hash --content`／缺 content → canonical；[W-02、W-03](/E:/codist_run7/drawings/DRW-0001.md:386) 分别缺 actor、hash → 封套校验；[W-12](/E:/codist_run7/drawings/DRW-0001.md:536) 已改成 query 缺 `--sql`。其余负例与追加、轮转、恢复、读取、CLI 参数责任相符，未发现新的声明层面无关命令。实际到达函数和返回码仍属于未来执行证据。 |
| 可达性、重复、夹具 | W-01 仍消费 `canonical#content_hash`，W-02/W-03 消费 `ledger_shapes#validate_envelope`；全部 authority 有消费边，六个模块均从入口可达。13 条 negative 命令互不相同；引用的 **10 个夹具**全部被对应任务 `declarations.created` 覆盖，无闲置项。 |
| P2-03 | [progress.md:28](/E:/codist_run7/docs/progress.md:28) 明确限定 §3–§6 为 run5 前快照、未按 rev3 重算，并指定 §2/RUN7 为当前口径。历史的“未认领”数据因此不再冒充 rev3 事实；当前范围仍为 10 REQ／13 AC／26 case。 |
| 修订忠实性 | 对比两版 JSON，七个任务的 `steps`、`expected`、`done_when`、`must_not`、`traces` 均未改变。26 个 PRD case 均保留原命令和退出码，并出现在所属任务的 green 步骤；13 red／51 green 未互换。除负例、W-03 目标和删除夹具外，还同步为 [D-21:2255](/E:/codist_run7/drawings/DRW-0001.md:2255) 补入 `hash` 子命令，属于修复配套声明。 |
| 执行真实性 | [图纸:29](/E:/codist_run7/drawings/DRW-0001.md:29)、[progress.md:390](/E:/codist_run7/docs/progress.md:390) 均明确这些是未来施工判据。未发现把未执行测试写成已执行的声明。 |

**注册证据自洽。** 按源码口径重新计算，rev3 内容哈希为：

`fcf90ee72a4337733da42c52bcfe18fe9f76954078a243dc489ac2491325de51`

它与 [confirmation](/E:/codist_run7/drawings/DRW-0001.md:2372)、[registry](/E:/codist_run7/drawings/REGISTRY.json:1) 的 `/entries/2/drawing_hash`、[账本 seq 7](/E:/codist_run7/ledger/current.jsonl:7) 的 `/payload/drawing_hash` 及 placeholder 一致。rev2、rev3 快照的实际字节摘要分别匹配账本 `7f561ed6…ed13`、`f5d005e0…a365`；rev1 也保留且匹配。seq 1–7 的事件摘要、前驱链及 HEAD 一致。

PRD rev1 正文、注册快照与注册摘要一致；ARCH rev1 正文与快照字节相同，其内容摘要、快照摘要、计划 pin 和图纸 pin 均一致。**未见手改造成的不一致痕迹，但静态哈希自洽不能单独证明历史写入者身份，也不能排除整体重写。**

结论：**pass-with-notes（本次图纸评审）**；图纸及配套文档 **P0/P1/P2＝0/0/1**，tool/skill 合同 **P0/P1/P2＝0/1/3**，P3＝0；外部 P1 仍未关闭，本结论不代表具备开工条件。