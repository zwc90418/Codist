STATUS: partial

# DRW-0056/T02 R37 施工报告

五项目标中 #1、#4、#5 全方法通过，#3、#6 越过原失败点后受阻。三项冻结失败原样，文档套件实测 38 项、5 失败、0 错误。[阻塞记录](blocked-r37.md)

## 逐项结果

| 项 | 根因与改法 | 证据 |
| --- | --- | --- |
| #1 同版前驱归并 | 归并器忽略链侧完整报告。`_merge_direct_claim` 比较两份 `canonical_bytes(report)`，差异或序列化失败进入既有冲突路径。保留 raw、facts 的单侧补全和宿主双侧绑定校验。[review_checks.py:859](../../../src/codist/review_checks.py#L859) | 通过。exec SHA、`brief`、作者通道三个冲突均报 `E_REVIEW_RECORD_STALE`、零派发。独立反序列化的等价报告合并后只核验 rev1 一次。[探针](../../../run/r37/12-same-report-probe.out) |
| #3 继承证据链 | 直接前报先于执行状态中的祖先链初始化。把归并结果提前发布给第一次 `verify_node`。[review_checks.py:1750](../../../src/codist/review_checks.py#L1750) | 缺链及改祖先 `brief` 仍报 stale，完整链继承 REQ-01、AC-01。全方法随后调用冻结 #2，在 #2 的孤儿 REQ 断言失败。[断言](../../../tests/test_doc_review_run.py#L1676) · [调用点](../../../tests/test_doc_review_run.py#L1901) |
| #4 等价换钉 | 复用提早发布。`_norm_evidence` 已按历史 pin 核对可见引文及相应已验上游快照，原始版号由 `origin_by_pair` 保留。[review_checks.py:997](../../../src/codist/review_checks.py#L997) · [review_checks.py:1664](../../../src/codist/review_checks.py#L1664) | 通过。合法换钉后的 rev3 继承 T01，非法 traces 仍被拒，关联 AC 和术语原文字节变化触发实审。[整方法输出](../../../run/r37/02-target.out) |
| #5 早跳 pin 缺订阅项 | `prove_hops` 在相邻 `pins_status` 返回 `unverifiable` 的分支保留 `pins_unverifiable`，沿用现有缺口映射。保留分流优先级和引文不可核的证据归因。[doc_delta.py:239](../../../src/codist/doc_delta.py#L239) · [review_checks.py:1700](../../../src/codist/review_checks.py#L1700) | 通过。直接换钉和早跳缺 T99 均将 T01 列为 `prior_pins_unverifiable`。早跳变更与末跳变更的反例通过。[整方法输出](../../../run/r37/02-target.out) |
| #6 历史执行事实 | 链提前发布后，历史重放能按 `exec.prior_source` 核对原包 A 的报告和收据，沿 `origin_by_pair` 取原始 clear 证据。`_s4_cur_ok` 仍只接受末跳 `cur_changed`。[review_checks.py:1641](../../../src/codist/review_checks.py#L1641) | rev4 继承 T01，另一个同版真实包 B、非 clear、继承行换来源和历史 facts 缺失仍拒。摘要计数通过。最终 ARCH 夹具缺必填材料，在到达 `/coverage/lines` 前被拒，原方法仍红。[整方法输出](../../../run/r37/02-target.out) · [ARCH 内存探针](../../../run/r37/07-digest-and-arch-probe.out) |

## 链发布时点

`merge_prior_chain` 返回后，入口立即将同一份归并映射挂到本次操作的 `state["chain"]`，再验证直接前报。`_ensure_anc` 只从链声明或已有富节点核验结果取来源，按严格较早的已注册版本递归。`_remember_node` 统一记住富节点核验的成功、缺件和错误。[入口](../../../src/codist/review_checks.py#L1750) · [祖先核验](../../../src/codist/review_checks.py#L1633) · [缓存写入点](../../../src/codist/review_checks.py#L881)

前驱节点只有两种合法形状。富节点由 `verify_node` 产出，具备 `report`、`ref`、`verified`、`origin_by_pair`。无报告的中间版视图只证明已注册材料，可存入 `mid_cache` 做相邻跳比较。需要来源报告的分支从 `node_cache` 取核验结果，仍比对规范报告 SHA、收据、制品、分片、项摘要、clear 结果及逐跳原文。#3 中缺 `prior_chain` 的 rev3 请求仍被拒为 stale，继承结果为空。[中间版](../../../src/codist/review_checks.py#L1033) · [继承边](../../../src/codist/review_checks.py#L1655) · [缺链反例](../../../tests/test_doc_review_run.py#L1676)

## 项摘要按需计算

候选、已核前报、注册中间版和直接基线共用本次操作的 `dig_cache`。`_cached_item_digests` 只在版本键缺失时求值，基线材料缺失时直接得到空映射。实测普通 delta 的调用顺序为 `[2, 1]`，断言排序后为 `[1, 2]`。无报告中间版参与的多跳 delta 为 `[3, 1, 2]`，排序后为 `[1, 2, 3]`。独立追踪真实函数调用确认各版均恰好一次。没有增加跨操作缓存、证明协议或收据字段。[缓存函数](../../../src/codist/review_checks.py#L683) · [中间版调用](../../../src/codist/review_checks.py#L1052) · [计数证据](../../../run/r37/07-digest-and-arch-probe.out)

测试改动只涉及 #6 的计数夹具。逐行对照如下。[计数夹具](../../../tests/test_doc_review_run.py#L5015)

- 原 5016 行删去只供旧探针使用的局部 `doc_delta` 导入。
- 原 5017 行改为保存 `review_checks.item_digests`。
- 原 5022 行改为只包裹 `review_checks.item_digests`，原方法仍执行真实摘要计算。
- 原 5032 行改为在 `finally` 恢复同一公开入口。

比对了 #6 的 148 个断言调用，AST 逐个相同。测试文件在 #6 方法之外逐字节相同。`_milestone_delta_facts` 和 `_hop_objects_status` 的旧调用都在冻结的 #2 内。

## 验证与边界

| 检查 | 退出码和结果 | 原始输出 SHA-256 |
| --- | --- | --- |
| 改前 `unittest tests.test_doc_review_run` | 1，38 项、8 失败、0 错误。[输出](../../../run/r37/01-red.out) | `a9d61d927f2b32008c347ad6a8e9278aba5d712bc57dcdab824486091774cc09` |
| 定向运行表中目标及冻结方法 | 1，8 项、5 失败、0 错误。[输出](../../../run/r37/02-target.out) | `7c6230548fa1c50e6b54b0fe06b8ab06cf259858aa5f5fc6b601739cf9dbf827` |
| 改后 `unittest tests.test_doc_review_run` | 1，38 项、5 失败、0 错误。冻结子集名称与基线逐行相同，错误断言也与改前相同。[输出](../../../run/r37/03-doc.out) · [对照](../../../run/r37/11-frozen-comparison.out) | `cedb31ac87d65275c718fb91a3388d73e6b290d78dc886ca0e69c93f01167d79` |
| `unittest tests.test_m6_review` | 1，66 项、3 失败、0 错误。[输出](../../../run/r37/04-m6.out) | `e12113c47b4d1a4427a283a22642ca51f02c7ae1976d1c399a584b0fcc819a7a` |
| `unittest` 五组关联回归 | 1，93 项、15 失败、3 错误。[输出](../../../run/r37/05-regression.out) | `06e31a8b8f92fb4c7eba8d9177e6c3c8d67ce61f9fbf55250b9a15c206863675` |
| `git diff --check -- src/codist tests` | 0。[输出](../../../run/r37/06-diff-check.out) | `a882d02875de699682c4a60e0bc17b79c21b8cee7db18fb187ae84048ef5a7bf` |

五组回归为 `tests.test_review_channel`、`tests.test_review_run_path`、`tests.test_milestones`、`tests.test_review_model`、`tests.test_milestones_confirm`。所有测试按合同使用指定解释器与 `TEMP`、`TMP`、`PYTHONPATH`。两组共享回归在改动前后的失败与错误列表完全一致，现场的硬链接和 junction 权限阻塞详见记录。[回归基线对照](../../../run/r37/10-regression-comparison.out) · [阻塞记录](blocked-r37.md)

本班未改账本、图纸、ARCH 或 `reviews/`，未运行 `codist.arch register`，未提交 Git，未碰 0058/0059 及其在途文件。测试断言全部保留，测试文件只改上述公开入口接线。冻结项的实现与夹具均未修改。
