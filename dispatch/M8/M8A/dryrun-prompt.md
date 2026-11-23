# 任务：对 DRW-0023 rev1（M8a 图纸草稿）做**只读干跑**

你是独立干跑者，没有参与这张图的起草。目标：在它被注册前，把「按这张图施工会不会做错」查出来。

## 硬约束

- **只读**：不许改任何文件；不许跑 `unittest discover` 或全量套件（会挂死）。
- 允许只读命令：`py -m codist.drawing check drawings/DRW-0023.md --stage full`（需要 `PYTHONPATH=src`）。
- 每条判定都要能指到具体字段路径或行号；说不清触发条件的不要报。

## 必读

1. `drawings/DRW-0023.md`：散文 + `codist-drawing` 机器块（7 个任务、8 个模块、8 个入口、8 条 wiring）。
2. `arch/ARCH-0001.md` 的 `target_state` 第 4 行（`M8`）与 13 个 planned 模块；本图只做其中 8 个。
3. `prd/PRD-0001.md` 的 `REQ-160/161/162/163/164/165/167/168` 与 `AC-186..191/193/194`。
4. `docs/MILESTONES.draft.md` 的 `M8` 行。
5. 母本 `drawings/DRW-0022.md`（M7B，同一批工具的上一张图），比对它的任务粒度与 `declarations` 写法。

## 要判的五件事

1. **可执行性**：7 个任务的步骤顺序、`depends_on`、`done_when.evidence` 是否自洽；有没有「先消费后生产」或死锁；
   每一步的 `run` 命令是否真能跑（测试目标存在性由本图创建，检查它是否出现在 `declarations.created`）。
2. **AC 覆盖**：8 条 AC 的每个 case 是否都被某一步真的执行、被某条 `expected` 绑定；有没有漏 case 或只是措辞覆盖。
3. **装配真实性**：8 个模块各自被 wiring 指到真实符号；`worker` 是否真的消费其余模块（`consumes` 是否说了实话）；
   `config`/`worker` 标 `not_consumed` 的理由是否成立。
4. **边界**：这张图有没有偷偷把 M9 的活（督导 tick、L3/L4 投影）或 M8b 的活（评审三透镜、code-bundle、教学卡）算进来。
5. **风险**：按这张图施工，最可能在哪一步返工；有没有哪条 AC 只能靠人读才知道对不对。

## 输出（只输出这一段 JSON）

```json
{
  "conclusion": "clean 或 issues",
  "brief": "120 字以内：这张图现在能不能开工，主要问题是什么",
  "findings": [
    {"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
     "message": "问题是什么", "fix": "可执行修法"}
  ]
}
```
