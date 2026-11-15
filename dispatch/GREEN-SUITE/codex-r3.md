**r3 最终判定：两项均接受，关闭对应评审项。**

- **P1①：接受。** [新用例](/F:/codist/tests/test_t12fix2_write_isolation.py:457) 通过真实 `_run_command` 执行 C-04/C-07/C-08，逐条断言 `isolated`、`actual_exit=0`，并保留副本 `prd.resigned` 数量与 resign 夹具字节不变的检查。结合原 docstring，接受将其定位为“写隔离回归”，不再要求绑定 M6 整体收口成功。AC-152/c2/c5 产品缺口仍须在回执登记“应另派”；2940 条通过不能证明该缺口完成。此接受不依赖“其它用例覆盖全部原收口计数”的说法。

- **P2③：接受为数据配置范围例外。** [豁免表](/F:/codist/docs/PORTABILITY-EXEMPTIONS.json:55) 的 15 条均对应已跟踪的 `@2` 历史评审记录，具备 `owner: supervisor`、证据说明及 `due: 2027-06-30`；扫描器已有到期重扫机制。接受保留这些冻结项。`report.md` 须明确该文件超出原允许清单，并请操作员追认；本次评审接受不代表追认已经完成。

仅做只读核对，未运行测试、未修改文件。现有日志记录 `Ran 2940 tests`、`OK`，portability 为 `EXIT=0`、冻结 95 处。