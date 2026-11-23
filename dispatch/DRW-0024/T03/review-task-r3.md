# DRW-0024/T03 独立自评审，第三轮

范围同 `review-task-r1.md`；只读，不跑测试、不写文件、Git 或账本。以 `review-r2.json` 的三条 findings 为复审重点：用带 `now` 的真实注册门证明自报且未过期的豁免不能伪装成当前反例的未清 P1；证据匹配包含完整 module/design_point/observation（两定位并存时不得部分匹配）；biz/break 的证据不能是空白字符串或空表。复核是否仍有 P0/P1/P2，不要重报已在 `related-final.out` 及 `migration-final.out` 区分的写集外旧夹具迁移。

返回原始 JSON 一份：`{"conclusion":"pass|pass-with-notes|fail","findings":[{"severity":"P0|P1|P2|P3","path":"相对路径","line":1,"message":"可复核证据与最小修复"}],"summary":"结论"}`。
