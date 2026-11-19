"""全仓拒绝码登记表：``negative.error_code`` 允许集合的唯一权威（M6 N1）。

背景（``dispatch/RUN7/verdict.md`` N1）：``check_wiring_negative_codes`` 原来只认
``DRAWING_CODES``，账本码（``E_SEGMENT_TAMPERED`` / ``E_HEAD_MISMATCH`` /
``E_CAPABILITY``）与 PRD 码因此不能作为负例证据，负例只能退化成“闭集允许”。

本模块**只做并集**：分表仍是各自码的唯一权威（R4），这里不新增码、不手写重复
清单；任何一张表新增码都会自动进入 ``KNOWN_REJECT_CODES``。来源：

- ``codist.codes.CODES``：PRD 校验码；
- ``codist.drawing_codes.DRAWING_CODES``：图纸码；
- ``codist.drawing_codes.OTHER_CODES``：其他入口的既有终态码（账本/可移植/PRD 侧/越界）；
- ``codist.flow_model.FLOW_CODES``：流程死路与失败档位检查的拒绝码；
- ``codist.ledger_codes.LEDGER_CODES``：账本拒绝码；
- ``codist.closure.InputError.ALLOWED``：收口入口的输入错误闭集；
- ``codist.sources_model.SOURCE_CODES``：需求来源账本的拒绝码（``E_SRC_*`` 等）；
- ``codist.milestones.CODES``：里程碑校验码（``E_MS_*``）；
- ``codist.prd_consistency.LEDGER_CODES``：PRD 证据里认的账本码（含 ``E_USAGE``）；
- ``codist.scope_drift.SCOPE_CODES``：越界码（当前是 ``OTHER_CODES`` 的子集）。
- ``codist.claims.CLAIM_SHAPE_CODE`` / ``codist.plan.PROGRESS_STALE_CODE``：
  claims 输入与派生进度漂移的既有 CLI 拒绝码。

不纳入 ``flow_model.BLOCKED_CODES``：那是流程状态阻塞码（``BLOCK_*``），不是
校验器返回的拒绝码。``ledger_core.ENVELOPE_CODES`` 是 ``OTHER_CODES`` 的子集，
重复导入没有新码，故不单列。``codist.note`` 用 ``NoteError.kind`` 分类，没有自己的
``E_*`` 拒绝码；flow CLI 的 ``E_USAGE`` 已由 PRD 证据账本码表覆盖。

依赖方向：本模块只依赖码表（``closure`` 只借它的闭集常量），**不依赖**
``drawing_checks`` / ``drawing_selfproof`` 等判据层，避免 import 环。
"""

from __future__ import annotations

from .closure import InputError
from .claims import CLAIM_SHAPE_CODE
from .codes import CODES, is_known as is_known
from .drawing_codes import DRAWING_CODES, OTHER_CODES
from .flow_model import FLOW_CODES
from .ledger_codes import LEDGER_CODES
from .milestones import CODES as MILESTONE_CODES
from .plan import PROGRESS_STALE_CODE
from .prd_consistency import LEDGER_CODES as PRD_EVIDENCE_LEDGER_CODES
from .scope_drift import SCOPE_CODES
from .sources_model import SOURCE_CODES

#: 全仓已登记的拒绝码（含 ``W_*`` warning 码；本判据不按 severity 过滤）。
#: 只拼既有表，不在这里新增字面量。
KNOWN_REJECT_CODES: frozenset[str] = frozenset(
    set(CODES)
    | set(DRAWING_CODES)
    | set(OTHER_CODES)
    | set(FLOW_CODES)
    | set(LEDGER_CODES)
    | set(InputError.ALLOWED)
    | set(SOURCE_CODES)
    | set(MILESTONE_CODES)
    | set(PRD_EVIDENCE_LEDGER_CODES)
    | set(SCOPE_CODES)
    | {CLAIM_SHAPE_CODE, PROGRESS_STALE_CODE}
)


def is_known_reject_code(code: str) -> bool:
    """``code`` 是否是全仓已登记的拒绝码。

    只判“这个码存在”，不判调用方会不会真的返回它；负例命令是否真的返回该码仍由
    收口执行证明（与 ``E_WIRING_NEGATIVE_CODE_UNKNOWN`` 的既有口径一致）。
    """
    return is_known(code, KNOWN_REJECT_CODES)
