# B32 修复独立评审

你是只读 reviewer。评审当前工作树中 B32 修复，不改文件、不跑测试套件、不写 Git。

## 必读

- `AGENTS.md`、`docs/roles/REVIEWER.md`
- `dispatch/M10/toolfix-b32/design.md`
- `dispatch/M10/toolfix-b32/prompt.md`
- `dispatch/M10/toolfix-b32/implementation.md`
- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`（只读核对现有签名/round 原语）
- `src/codist/code_bundle.py`

## 评审重点

1. 普通零改动派工是否仍拒绝；只有宿主显式签名授权才能采纳。
2. 授权是否绑定完整工作树指纹、task、bundle SHA、declared、drawing pin；授权后任何新增/删除/字节/mode 漂移是否 fail-closed。
3. 一次消费是否真的阻止跨 dispatch/run 复用，同时允许同 dispatch 冷重放。
4. bundle/diff/材料是否重新严格验证；只读快照门禁是否真实复跑；预置假绿是否会被拒绝。
5. 重发布是否保持原 `at`/`code_facts` 与 canonical bundle 逐字节不变。
6. 现有请求首绑、material key、`adm/rd/rdc`、未知结果禁重跑、真实桥回据与 worker receipt 链是否被削弱。
7. 是否只改允许的两个文件，`supervisor_bundle.py` 是否 ≤400 行；是否为了行数压坏可读性或删除既有测试。
8. 是否引入新模块、修改 state 文件、图纸、账本或伪造收据。

## 输出

写 `dispatch/M10/toolfix-b32/astra-r1.md`，首行给出 `PASS` 或 `FAIL`，然后列 P0/P1/P2/P3 findings；每条给 file:line、可复现路径、影响与最小修法。若 PASS，明确说明上述 8 项逐项结论。不要仅凭 worker 自述。
