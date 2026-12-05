# C7：纯重钉修订（PRD 升版 → ARCH 换 pin）不许被「空范围」判死

## 事实（已实测，别重新论证）

- PRD rev34 已注册（`prd.registered`，`prd_hash=190d9c46…`）。
- 因此 `python -m codist.arch check arch/ARCH-0001.md` 现在退 `2`，唯一阻塞 `E_ARCH_PRD_NOT_LATEST`。
- 修法是 ARCH rev21：只换 `prd.rev/hash` + `confirmation`，其余逐字不动。
- 但 `arch_register._review_scope` 的 REQ 范围是「本版组件 REQ 并集 − 上一已注册版并集」。纯重钉没有 REQ 变化 ⇒
  scope 四个面全空 ⇒ `review_checks` 报「scope 四个面全空：coverage 无从逐项核对」⇒ 注册被拒。
- 结论：**PRD 一升版，ARCH 就再也注册不了**。这是治理链的硬死锁，必须修，不能绕过（不改 ARCH 正文去凑 REQ）。

## 授权与范围

只改：`src/codist/review_checks.py`、`src/codist/arch_register.py`、`tests/test_review_record_gate.py`（或新建
`tests/test_pin_only_review.py`）、`dispatch/C7/**`。不改 ARCH/PRD/图纸/账本；不注册、不签字、不 rebuild、不跑全量套件、不调 codex。

## 要实现的规则（一条，别扩散）

**空范围只在「评审记录逐条钉住当前上游 pin」时放行。**

- 判据：`scope` 的四个面（anchors / req_refs / ac_refs / tasks）全空，**且** 报告 `input.pins` 非空，
  **且** 每条 pin 都能在仓库里复核：`kind` ∈ {prd, arch, milestones, drawing}，指向的制品**已注册**，
  且 `rev` 与 `hash` 等于账本里该制品**最新**注册版本的 revision 与内容哈希。
  三条同时成立 ⇒ 放行，并在结论里记「pin-only 评审：覆盖对象是 pin 差集，不是 REQ 差集」。
- 任一不成立 ⇒ 保持现状拒绝（空范围仍旧不算覆盖）。
- `pins` 为空、pin 未知、pin 版本/哈希对不上、制品未注册：一律拒，错误码沿用现有覆盖门那套（不要新增码）。
- **不要**改 `arch_register._review_scope` 的语义（仍旧算 REQ 差集）；只放宽「空范围的放行条件」这一处。
- **不要**放宽非空范围路径上的任何判据。

## 必须补的测试（走真实注册面，临时根）

1. 纯重钉：上一版 ARCH 组件 REQ 并集不变，只改 `prd` pin + `confirmation`；评审记录 `pins` 指新 PRD 版本与哈希
   ⇒ 注册通过（`ok: true`），并落 `arch.registered`。
2. 同上一格，但记录 `pins` 指**旧** PRD 版本/哈希 ⇒ 拒。
3. 同上一格，但 `pins` 为空 ⇒ 拒（空范围仍旧不算覆盖）。
4. 有 REQ 变化的修订 + 空 coverage（`coverage.req_refs` 不覆盖 scope）⇒ 仍拒（防放宽扩散）。
5. 图纸/里程碑类型不受影响：任取一条现有图纸评审记录，结论不变。

## 收据

`dispatch/C7/report.md`：`STATUS`、改动的函数与行号、五格测试的真实退出码、`git diff --stat` 只含授权文件。
`arch check` 仍会红（`E_ARCH_PRD_NOT_LATEST`），那是本轮之后 ARCH rev21 要解决的，不算本轮失败。
