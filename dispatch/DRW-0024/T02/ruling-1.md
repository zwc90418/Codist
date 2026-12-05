# T02 裁定一：图 rev1 的 `consumes` 边是图纸缺陷，按"域层不依赖服务"施工

- 时间：2026-11-23T23:35+08:00
- 依据：T02 按「只申请不自裁」停手，指出 `drawings/DRW-0024.md` 的 `T02/D-01.consumes` 把 domain 模块
  `review_lenses` 声明为 service 符号 `code_bundle#CodeBundle` 的消费者——**它是对的，这是图纸缺陷**：
  第三次干跑 P1-5 已经点出这条，我当时只把它写进任务书，没有改机器块。
- 我要在这里把口径钉死，免得两处真相：**以本条裁定为准，机器块那条边作废。**

## 裁定

1. `review_lenses` 是 **domain 纯判定**：**不许** import `code_bundle` 或任何 service 模块。
   它只接收调用方注入的纯数据：`code_facts`、`changed[]`、`declared[]`、`diff`、报告 `input`。
2. 清单的**读取与绑定**归 `review run`（T01 已交付的 CLI 层）：它读 `code-bundle.json`、核字节、把纯数据交给
   `review_lenses`。机器图里"谁消费清单"应是 `review.py` 的调用层，不是 `review_lenses`。
3. 因此 T02 **跳过** `D-01.consumes: code_bundle#CodeBundle` 这条边；在回执里写明"按裁定一未实现该边"。
4. 图纸机器块的两处缺陷（本条的 `consumes` 边、以及 `M8B-DRW0024-MODIFIED` 的 T01 夹具迁移授权）合并挂账
   `M8B-DRW0024-REV2`（owner=supervisor，due=M8b 收口前）：下一次升版一次性修掉，并把 T01 三个测试文件补进
   `modified`。**在补之前，以本条裁定为准，不以机器块为准。**
5. 其余交付与验收不变：6 条 case 逐字跑、`review run` 真链路（假通道一次调用、结构化作答落进报告）、
   预筛红零调用、delta sha256 绑定、arch 栏依赖已确认清单。

## 为什么不再做 amend

`drawing amend` 被影响面 hold 拦（`DRW-0024` 在 `affected.drawings` 里，升版要求重钉/授权，而授权要 grant 形态
与注入时钟）。为一条错误边把一次材料性修订耗在记账上不值得；裁定 + 挂账更诚实，也更省时间。
