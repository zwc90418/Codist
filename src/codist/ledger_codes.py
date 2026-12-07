"""账本拒绝码闭集；E_USAGE 只属于 CLI。"""

from __future__ import annotations

from . import flow_model, ledger_time_view

LEDGER_CODES = {
    "E_LEDGER_MISSING": {"fix": "指定含 ledger/current.jsonl 的账本根；缺段交由恢复任务处理，不创建空段冒充。"},
    "E_SEGMENT_TAMPERED": {"fix": "按段名与 seq 找回原始段并复验完整链；不要编辑已归档段。"},
    "E_HEAD_MISMATCH": {"fix": "先验证所有事件段，再从可信链尾重建 HEAD 缓存。"},
    "E_CAPABILITY": {"fix": "使用 allowed_roles 为该事件登记的角色申请操作。"},
    "E_LEDGER_BUSY": {"fix": "另一个写者正持有账本锁；等它释放后重试。退出码 4 表示可重试，不要当成篡改。"},
}


def spec(code: str) -> dict[str, str]:
    """查询已登记的码；未知码硬失败。"""
    return LEDGER_CODES[code]


class LedgerError(RuntimeError):
    """带闭集拒绝码的账本错误；保留旧异常类型与单参数调用。"""

    def __init__(self, detail: str, *, code: str = "E_SEGMENT_TAMPERED") -> None:
        if code not in {"E_LEDGER_SCHEMA", flow_model.FIELD_OUT_OF_RANGE}:
            spec(code)
        self.code = code
        self.detail = detail
        super().__init__(detail)


class CapabilityError(LedgerError):
    """发起者无权产生该类事件。"""

    def __init__(self, detail: str, *, path: str | None = None) -> None:
        super().__init__(detail, code="E_CAPABILITY")
        self.path = path


def validate_append_at(at: str | None) -> None:
    if at is None:
        return
    try:
        if not isinstance(at, str):
            raise TypeError("expected an ISO-8601 string")
        ledger_time_view.require_at(at)
    except (TypeError, ValueError) as exc:
        raise LedgerError("at must be ISO-8601 with a time zone offset", code=flow_model.FIELD_OUT_OF_RANGE) from exc
