# DRW-0023 rev4 / T02 第三次增量复审（只读）

按 review-task-r2.md 的 AC-194 范围复审，重点核对 review-r4.json 的两个发现。不要运行测试套件、实调 native 通道或改文件。仅输出 JSON：{"conclusion":"pass|fail","findings":[]}；每条发现给出 severity（P0/P1/P2/P3）、文件与可复核理由。

- DSH 登记路径不再做跨符号链接的词法折叠，匹配解析后的请求根时保留大小写与 ..；没有精确匹配的 workspace ID 时不调用桥。夹具包含只差大小写及 link/.. 错配、只有错配时不派发，WSL 用真实符号链接复核路径语义。
- Codex 遇到含孤立代理码位的非 UTF-8 可编码收据，保留 turn.completed 导出的 session_terminal，返回 receipt_unverifiable；不会把坏收据抛出适配器。此前 R2/R3 修复继续保留。

证据：C-01 在引入两个交付物前真实 exit 1；本轮后 C-02/C-03/C-04 分别 exit 0；Windows 72 项（适配器 3 + 邻接 69），WSL 适配器 3 项通过；arch check exit 0、只有预期的 planned 告警增量，生产模块 399 行。
