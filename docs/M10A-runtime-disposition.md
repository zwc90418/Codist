# M10A 运行期缺陷处置

范围：DRW-0057/T02，REQ-196 / AC-222；来源为 `docs/M10-BACKLOG.md` §D、§G 和本图的承接表。这里记证据与承接，不批准延期、不替督导销账。C-06～C-09 的逐命令收据见 T02 回执。

## D1–D12

| 条目 | 处置、证据及承接 |
|---|---|
| D1 评审产物 ACL | 未验清偿。既有 EPERM 见 BACKLOG D1；权限与评审产物运输不归 T02。督导在宿主重验只读交付，必要时出通道权限修图。 |
| D2 扫描误报越界 | 未验清偿。DRW-0047/T05 的 `BLOCK_WORKER_DENYLIST` 为原证据。worker 扫描写集不在本班；由 worker 门禁属主用不可读目录夹具复验。 |
| D3 陈旧在途残留 | T01 有恢复/锁拒绝反例（`tests/test_m10_rituals.py`）；未证明历史目录已清理，督导在启动对账中逐项核验，不手工删除。 |
| D4 check 隐式注册 | T01 已受理；`drawing check --stage list` 本轮为只读证据，不改注册或 amend。 |
| D5 宿主 Git 与沙箱写根 | 环境约束，不在 T02 改宿主配置。由 REQ-192/doctor 预检与派工器承接；改写集前先复现 Git 及仓外 TEMP。 |
| D6 UnknownIssuer | C-09：doctor 按现有脱敏探针收据区分颁发者未知与其他 TLS 失败。绕行已健康的评审组或可信宿主的只读评审；不改信任链、不关验证。 |
| D7 仓外 TEMP | 未验清偿。预算配置套件在本沙箱仍两次报 `E_INTERNAL: /agents.json: cannot write configuration`（回执）；督导以 REQ-192 的派工预检和有写权的仓外 TEMP 复验，不改为仓内 TEMP。 |
| D8 长证据超时 | 保留既有单条/整套时限，closure 相关套件覆盖超时选择；没有现场墙钟复测。由收口证据属主按实际时延校准，T02 不延长预算。 |
| D9 测试读真状态 | C-07 及隔离下的 `tests.test_next_stage`：三处迁为离线快照/夹具。门继续拒绝存量漏网，不豁免；精确写集候选见下节。 |
| D10 摘要飘移 | C-06：新 decision@2 摘要使用判据事实，新写 closure@2 取证投影保留运行输出哈希；旧事件按冻结口径比对，字节不回填。 |
| D11 已闭里程碑任务重派 | 不用 close 包绕过冻结。按已注册的显式重派合同及其权限由督导另验；T02 不派工、不代办历史任务。 |
| D12 无界 wait / 仓内 TEMP | T01 负责无 timeout 拒绝与遗留唤醒归档；TEMP 的宿主整改同 D7，本轮不改 runner 环境契约。 |

## G1–G18

- **G1**：四笔紧急契约债 → T03，实际收口日逐笔独立核验；不改 due。
- **G2**：集中到期债 → T03；46 条历史占位仅核到期格式，非清偿。
- **G3**：文档独立评审 → 独立评审链属主；BACKLOG P/Q 仍有非 code 通道缺口，本班不把占位当独评。
- **G4**：历史批次与脏工作树 → T04 核四批；本班不提交、不改其他人工作。
- **G5**：非 code 自动派工 → 督导分阶段授权合同；close 只交接建议，不扩派工轴。
- **G6**：拒绝码修复提示 → ERR/FIX 合同属主；C-08 验无目标拒绝码，不声称全局 fix 已补。
- **G7**：改稿连锁过期 → T01 的 rebind 分流；重评审、重确认、重注册仍由权威入口执行。
- **G8**：环境预检 → REQ-192 的 doctor；本班仅增加评审 TLS 诊断，未实测宿主全项。
- **G9**：启动瞬断 → T01；现役 adapter 有 `CHANNEL_STARTUP_TRANSIENT` 和有界重试，不在 T02 复跑线上通道。
- **G10**：两条现役 close 路由 → C-08：活动图给真实关图 argv，已覆全计划的队列给里程碑 check/confirm argv；拒无可核目标，不写关图事件。旧队列断言及死 helper 不在写集，见下节。
- **G11**：软预算停机/extend → 独立预算回归，BACKLOG 标待核；本班既有预算套件结果不证明生产路径清偿。
- **G12**：评审缺时钟 → 评审调用合同属主；不虚构 `--at` 或采用异步结论。
- **G13**：已受理旧图升版边界 → 督导按 T01 机械重绑/重新确认分流；不放宽旧任务保留规则。
- **G14**：PROGRESS 从事件派生 → T04；本班不改生成器或投影。
- **G15**：M9 旧交接乱码 → T04/文档属主核归档编码；此历史派工记录不在写集。
- **G16**：发布文件与仓根残留 → T04；先列清单后由督导按归属清理。
- **G17**：TODO 对账 → T04；M2 尚存入口同族与引用链上限沿原 owner/触发点，不在本图重开。
- **G18**：冷启动教学实测 → T04 教学件与操作员验收；此离线施工不伪造墙钟数据。

## 隔离门与需另授权的写集

- 收口复跑调用系统解释器的隔离 unittest 入口；可单独用 `{python} -m codist.test_isolation . -- -m unittest <目标>`。普通裸 unittest 不自动安装进程级门；手工收据使用显式入口。该门约束 Python 测试与其受控 Python 子进程，不是供不可信程序使用的 OS 沙箱；不能验证的其他进程启动拒绝。
- 正本读取的静态候选（须在隔离门下确认后逐文件授权迁移）包括 `tests/test_arch_registry_complete.py`、`tests/test_artifact_review.py`、`tests/test_audit_fixes.py`、`tests/test_contract_checklist.py`、`tests/test_decision_record.py`、`tests/test_declaration_at2.py`、`tests/test_declaration_tightening.py`、`tests/test_drawing_audit.py`、`tests/test_drawing_registry_rebuild.py`、`tests/test_event_payload_shapes.py`、`tests/test_gitignore_lock_rule.py`、`tests/test_impact_cone.py`、`tests/test_impact_prd_readonly.py`、`tests/test_ledger_busy_real.py`、`tests/test_ledger_head.py`、`tests/test_m10_close_basis.py`、`tests/test_m10_ratchet_config.py`、`tests/test_m5_progress.py`、`tests/test_m5b_checks.py`。不把这份样本当作全仓已清扫。
- 已实证首项：隔离入口运行 `tests.test_arch_registry_complete`，exit 1，打开账本前即因 `os.stat ledger/` 命中 `E_TEST_ISOLATION`。
- `tests/test_supervisor_queue.py:416` 要求旧硬编码字段，现应按真实目标/argv/缺口断言；`src/codist/supervisor_queue.py:224` 的旧 helper 已无现役调用。仅后续获准可改上述两文件；不为旧用例恢复假字段。
- 尚不能把这些未授权续项当作 0.1.0 已结清；T03 债务与 T04 发布/教学须保持各自收据。
