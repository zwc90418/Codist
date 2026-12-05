# DRW-0020 rev1 自评审题目（r4：r3 三个 P1 + 三个 P2 的修法复核）

只读评审，不改文件、不跑测试套件。允许读文件与 `py -m codist.drawing check drawings/DRW-0020.md --stage list --json`。

被评对象：`drawings/DRW-0020.md` rev1（`codist/drawing@7`，M7，pin PRD rev33 / ARCH rev19）。
生成器 `dispatch/DRW-0020/run/build_drawing.py` 与图纸同内容。

## r3 的 6 条与本次改动

1. **[P1] T02 要用 T03 才交付的事件闭集/预算（顺序倒置）** → `once` 的三事件接线与单轮预算从 T02 移到
   **T03/D-07**，T02/D-04 只剩 `parse_spec` 三轴 + 发起者判定；§5.2 拆成 5 行（第 3 行 T02、第 4 行 T03）；
   T02 的 `C-02`、`X-01`、`done_when.fail` 都删掉了“once 写 started”的断言并注明归 T03；
   排期改成“1/5 在 T01 → 2/4 在 T03 → 3 在 T02”。
2. **[P1] AC-173/c4 用接口测试冒充整条 case** → `C-02` 的 `expect` 与 `D-02` 写明“c4 本图只证接口面，
   ‘没有收据不得提交’的完整验收归 DRW-0021 的 Submit 类（§5.3）”，`X-01` 与 `done_when.fail` 同步改口径
   （“把接口测试当整条 case 通过 → 不算完成”）。
3. **[P1] T06 写权与“新增 Docs”冲突** → T06 的 `must_not` 改成“只读已注册制品；写权限于契约文件里**新增的
   Docs 类**、自己的收据与教学文档，且不改前五个任务的断言”。
4. **[P2] T01/D-02 的方法名与 W-01/W-02 不一致** → 改成 `test_worker_type_not_string_rejected` /
   `test_artifact_kind_not_string_rejected`，并写明“与 W-01…W-03 的 `negative.cmd` 逐字一致”。
5. **[P2] W-11 的形状/业务两条输入没分清** → `negative_case` 改成“`config_digest` **不是字符串** →
   `E_TYPE_MISMATCH`；合法字符串但不相等由 `Receipt.test_c2` 独立断言”。
6. **[P2] §6 第 1 条还留着“登记后 rev2 收紧”** → 删除该承诺，改成“要改 `code_registry` 的登记口径
   （经审批的 schema 变更），本图不承诺任何自动收紧”。

## 请回答（只需三件事）

1. 上面 6 条是否**真的**修完？逐条对照文件实际内容，指出任何“只改文字、合同没变”的地方。
2. 现在 `check --stage list --json` 是 10 条 block（`E_IMPACT_HOLD` 1、`E_DECISION_INCOMPLETE` 1、
   `E_DECISION_MISSING` 7、`E_PLACEHOLDER_MISSING` 1），是否全部来自本图无权写的目录？
3. 还有没有任何**能改在图纸里**的 P0/P1/P2？（P3 只说不动）

## 输出

`[P?] <位置> — <问题> — <改法>`，最后一行 `VERDICT: pass` 或 `VERDICT: changes-requested`。
只报还能改在图纸里的问题；10 条外部门禁不要再报。P3 单独列在最后，不影响 verdict。
