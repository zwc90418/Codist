# B32 r1 修复独立复审（r2）

你是只读 reviewer。评审当前工作树中的 B32 r1 修复，不改文件、不跑测试套件、不写 Git。

## 必读

- `AGENTS.md`、`docs/roles/REVIEWER.md`
- `dispatch/M10/toolfix-b32/design.md`（r1 评审后修订：单条身份绑定 `ca-*`）
- `dispatch/M10/toolfix-b32/prompt-r1.md`
- `dispatch/M10/toolfix-b32/implementation-r1.md`
- `dispatch/M10/toolfix-b32/astra-r1.md`（上一轮 FAIL：F-01/F-02/F-03）
- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`（只读核对签名、baseline、round 与门禁原语）
- `src/codist/code_bundle.py`

## 本轮必须逐项裁决

1. **F-01 是否根治**：`ca-*` 是否在键与载荷两层绑定 `(task,bundle_sha256,dispatch_id,run_id)`；A 的授权保留、删除、复制到 B 键、仅换 dispatch 或仅换 run 时，B 是否均无法采纳；同派工冷重放是否仍幂等。
2. **F-02 是否根治**：首次 admission 前，`.codist/agents.json`、gates 或相关账本门禁事实变化但门禁仍绿时，是否在写入 admission 前拒绝；签名摘要是否来自该派工真实 persisted baseline 的 gates。
3. **F-03 是否根治**：模块型门禁在宿主预设绝对 `PYTHONPATH` 时，是否确实从只读快照内导入；`PYTHONPATH/PYTHONHOME/PYTHONUSERBASE` 是否清除；两种目录布局是否有真实断言。
4. 普通零改动派工是否仍拒绝；只有本派工宿主签名授权才能采纳。
5. 授权后工作树新增/删除/字节/mode、baseline、diff、bundle、declared、drawing pin、门禁输入漂移是否 fail-closed。
6. bundle/diff/材料是否重新严格验证；只读快照门禁是否真实复跑；预置假绿是否被拒绝。
7. 重发布是否保持原 `at`/`code_facts` 与 canonical bundle 逐字节不变。
8. 原请求首绑、material key、`adm/rd/rdc`、未知结果禁重跑、真实桥回据与 worker receipt 链是否被削弱。
9. 是否只改允许的两个文件，`supervisor_bundle.py` 是否 ≤400 行；是否为了行数压坏安全逻辑、删除既有测试或引入新模块/state 文件改动。
10. P3 可读性是否仍可接受为 pass-with-notes；若形成新的 P0/P1，必须 FAIL。

## 输出

写 `dispatch/M10/toolfix-b32/astra-r2.md`。首行给出 `PASS` 或 `FAIL`，然后列 P0/P1/P2/P3 findings；每条给 file:line、可复现路径、影响与最小修法。若 PASS，明确说明上述 10 项逐项结论，并特别指出 F-01/F-02/F-03 是否关闭。不要仅凭 worker 自述。
