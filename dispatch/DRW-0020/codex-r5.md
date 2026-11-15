r4 核对：① C-02、X-01、D-02、must_not 已更新，但接口交接尚未同步，见下列 P2；② T06/contracts 已明确新增 Docs 及断言；③ doctor 两处“第 5 行”和 C-09、X-02、D-02 的“五项／五行”均已修正。生成器对应内容一致，图纸哈希匹配 `2e0dee70…`。

现存 `_c14.json` 的 9 条全部属于评审门：8 条 PRD 评审结构问题、1 条本图评审占位缺失，没有图纸内容类 block。但不能确认“当前仍为 9 条”：检查命令返回 `No installed Python found!`，且当前 `prd_revision.py` 已增加 `review@2` 分支，晚于该检查收据。

[P2] [§5.3](/F:/codist/drawings/DRW-0020.md:214)、T04/D-01、authority_of — 机器判据要求提交入口必须调用 `require_receipt_for_submit`，接口表却仍指定 `check_receipt`，源码交付清单与符号归属也遗漏新接口，导致两图交接合同不一致 — 同步接口表、c4 说明、D-01 与 authority_of，明确新接口归 T04，提交入口接线仍归 DRW-0021。

[P2] [W-11/negative.cmd](/F:/codist/drawings/DRW-0020.md:617)、T04/D-02 — 命令调用 `Receipt.test_config_digest_shape`，交付清单却要求 `test_config_digest_not_string_rejected`；按清单实现会使指定负例命令找不到方法 — 统一测试方法名并同步生成器。

P3：仍有“四处”旧称及重复的 §5.3 编号，仅提示，不要求本轮修改。未发现其他能改在图纸里的 P0/P1/P2。

VERDICT: changes-requested