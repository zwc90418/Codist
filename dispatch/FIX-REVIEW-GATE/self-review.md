第三轮复核通过：两条 P2 均已消除，本任务范围内未发现可从代码或夹具证明的新 P0/P1/P2/P3。仅做只读静态审查，未修改文件、未运行测试套件；你提供的执行结果未独立重跑。

1. **快照逐字节等价。** [read_source](/F:/codist/src/codist/prd.py:97) 使用 `read_bytes().decode("utf-8")`，不剥除 BOM、不转换 CRLF，也不做 Unicode 规范化；重新编码可还原合法 UTF-8 原字节。注册提交使用同一次读取解析出的 `block`。最终落盘是机器块的 JSON 封装，快照对应其来源 Markdown。

2. **根外路径已关闭回退。** [路径检查](/F:/codist/src/codist/prd.py:488) 在无法取得根内相对路径时直接返回 block finding `E_FIELD_MISSING /artifact/path`。根内绝对路径、工作目录位于项目根时的 `prd/PRD-0001.md`，以及 `path=None` 拼出的默认路径均成立。显式相对路径仍按当前工作目录解释，与首次读取一致。

3. **stale 判据仍集中于 `gates`。** [绑定检查](/F:/codist/src/codist/review_checks.py:1484) 同时核对报告与当前文件、报告与首次读取快照。PRD 层只提供独立事实，没有新增第二套 stale 判定。这里仍会读取当前文件；修复取消的是构造快照时的再次读取。

4. **兼容性保留。** `_review_gate` 的三参、四参、五参调用均成立；仅精确匹配 `codist/review@2` 才进入新分支。其余仍交给 `require_record`，`ReviewGateWiringTest` 的无报告夹具仍会命中该调用。原有生效点和重放逻辑未放宽。

5. **t6/t7 有效断言目标缺陷。** [t6/t7](/F:/codist/tests/test_prd_register_review_gate.py:296) 均要求拒绝、对应错误码、无注册事件且无 REGISTRY。t6 只替换读取时机，真实 gate 未被 mock；t7 准备了根内同名同字节文件及有效报告，恢复 basename 回退即可重新形成放行条件。静态检查未发现使当前两例假绿的其他提前拒绝条件。

P0=0 P1=0 P2=0 P3=0