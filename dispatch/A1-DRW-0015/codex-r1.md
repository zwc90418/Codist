finding:
  id: F2
  severity: P1
  path: [drawings/DRW-0015.md](/F:/codist/drawings/DRW-0015.md:2123)
  message: X-05 把缺少无映射声明的消费者断言绑定到 C-05，但现有 `tests/test_impact_affected_lower_bound.py` 只测 affected 下限，没有断言 `no_drawing_mapping` 或「无图纸可映射」声明；D-07 又要求改这个测试文件，与本轮唯一允许加强的 `tests/test_impact_prd_no_mapping.py` 不符。干跑 G-5 也将该分支留给后续施工轮。建议把消费者拒收及声明后通过的用例纳入允许修改的测试交付物，并让 X-05 指向实际承接它的 run。
  summary: 候选侧标志与文案已由两版 PRD 夹具断言；影响记录消费者拒收仍未落到允许的测试证据中。

finding:
  id: F1
  severity: P2
  path: [drawings/DRW-0015.md](/F:/codist/drawings/DRW-0015.md:814)
  message: 判据、`next` 实现归属和 `tests/test_next.py` 验证归属已明确，且文字明确说明 `tests.test_next_stage` 只证明一致分支；但 X-03 的 `run` 仍指向 C-03，容易把尚未执行的不一致分支断言错误关联到一致性测试。建议将不一致分支标为 T01 后续证据，不绑定 C-03。干跑 G-4 已说明该分支本轮没有可执行测试。
  summary: F1 的契约与归属已补齐；机器证据映射仍有歧义。

conclusion: fail  
计数：P0=0，P1=1，P2=1，P3=0。

其余核对通过：F3 的测试保留既有断言，并新增两版 PRD 注册夹具、字段级 exact diff 与注册索引来源断言；命令传入临时目录中的 head 绝对路径。图纸字节数和 SHA-256 符合给定值；38 步字段齐全且 intent 均为 green，15 条 wiring 均有 `error_code`，45 个交付物均有归属，7 个入口、PRD pin、ARCH rev19 pin 与 confirmation 中的 drawing hash 一致。干跑列出 38/38 条记录及证据路径，引用证据均存在；G-1..G-5 有处置记录，未发现 TODO/open 文字。未运行测试套件，未修改文件。