drawing_hash: 1c73d8e12d853c82dcc3ffc825a1888ca8c84a328b01651c38d1d5f51c7dc05d
at: 2026-11-29T22:00:00+08:00
# 干跑结论：有缺口

## 缺口清单

1. [P1] **PRD rev48 还没有独立评审**：本图是第一张钉 `PRD-0001 rev48` 的图纸，注册门（REQ-78/79/80/81）要求 `reviews/PRD-0001.rev48.review.json`；现在只有 `PRD-0001.rev48.placeholder.json`（占位，不是评审）。
2. [P2] **四个测试模块尚未存在**：`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_m10_redispatch.py`、`tests/test_m10_preflight.py` 由本图 T01–T04 交付，注册侧只能按 REQ-112 的「声明即可解析」口径放行，用例要到施工后才真跑。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已升级为注册阻塞：注册前必须先补 `reviews/PRD-0001.rev48.review.json`（独立只读评审，覆盖 rev48 全部 REQ/AC）。本图不绕过该门；M10B 的 REQ-187 落地后由文档评审桥自动补同类记录。 |
| 2 | 已闭环：四个测试模块在 T01–T04 的 `declarations.created` 与 `deliverables` 里逐条声明，注册门对不可达目标只告警；每条 AC 的 case 命令与 PRD 逐字一致，施工后逐条执行。 |

## 我确认没问题的点

- 四个任务 `depends_on` 无环（T02/T03/T04 只依赖 T01），`entry=T01`；写集互不重叠：`grant.py`、`drawing.py`、`worker.py`+`flow_model.py`、`doctor.py`。
- `scope.req_refs=[REQ-186, REQ-190, REQ-192, REQ-201]` 与 `AC-212/216/218/227` 四组验收一一对应；每条 case 都由本任务某一步的 `expect` 点名（`AC-xxx/cN`）。
- 四条 wiring 的 `to` 都落在本图 `authority_of` 声明过的符号上（`grant#GrantCli`、`drawing#close_drawing`、`worker#main`、`flow_model#handle_failure`、`doctor#main`）。
- 复用模块（`drawing`/`worker`/`flow_model`/`doctor`）都写了 `handover` 条目；`grant` 是 ARCH rev49 新增的 planned 模块，本图负责落盘并转正。
- 禁写集覆盖 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/`、`run/supervisor/` 与 `.codist/agents.json`；未放宽任何门禁。
