P0=0 P1=0 P2=0 P3=1

[P3] run/gates.log:13 新增 07 证据仅有注释，没有命令与 SHA256 记录，无法完成声明哈希比对；修法：由工具追加准确命令、退出码和文件 SHA256，保留旧行。

复核结果：

- r2 的 P2 已修复：两条 @2 入口仅跳过合法且不同的 type；`custom`、空字符串、未知字符串均进入统一校验并返回 2。未发现其他 @2 类型过滤绕过入口。
- AC-152 c1–c5 仍调用真实入口；新增两条 CLI 断言有效。未知字符串的结论来自代码静态核对，本轮未执行测试。
- 收口豁免仍要求注册版本、内容哈希及历史 pin 匹配。六图均列入 historical，findings/gaps/stale_drawings 为空；原夹具断言保持 `2/2/2/0`。
- 日志中 8 份输出的 SHA256 全部匹配。全量记录为 2953 tests，仅指定 P2 债失败，无 errors；07 记录五类均 exit 0。`dispatch/FIX-P2A/report.md` 不存在。

本次计算的 SHA256：

```text
07-review-check-five.out
787baee904a31c40686e3ce6627b3fa94a48ff6ae32a7e65b1211ad19fdca50d
gates.log
b10e3fec382f13a6baac812198f827785c506c66316a7fc0192be0dd5138fea5
```

本轮未运行测试、未修改文件、未调用 Git。缺少施工前逐文件快照，无法独立证明禁改目录未动、旧测试未删改及日志仅追加；哈希一致不证明执行真实性。