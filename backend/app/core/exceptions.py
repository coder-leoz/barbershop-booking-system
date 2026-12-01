"""业务异常与全局异常处理（统一响应结构）"""
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


class BizException(Exception):
    """业务异常：抛出后由全局处理器转为统一错误响应"""

    def __init__(self, message: str, code: int = 40000, http_status: int = status.HTTP_400_BAD_REQUEST):
        self.message = message
        self.code = code              # 业务码，前端按 code 判断
        self.http_status = http_status  # HTTP 状态码
        super().__init__(message)


def _err(code: int, message: str) -> dict:
    """统一错误响应体"""
    return {"code": code, "message": message, "data": None}


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器（在 main.py 中调用）"""

    @app.exception_handler(BizException)
    async def biz_exception_handler(_: Request, exc: BizException):
        return JSONResponse(status_code=exc.http_status, content=_err(exc.code, exc.message))

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError):
        # 取第一个字段错误信息，避免把整串细节抛给前端
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(p) for p in first.get("loc", []) if p not in ("body", "query"))
        message = f"参数校验失败：{loc} {first.get('msg', '')}".strip()
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_err(42200, message),
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(_: Request, exc: IntegrityError):
        # 数据库唯一约束/外键冲突兜底（正常应在 service 层提前捕获并给出更友好的提示）
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=_err(40900, "数据冲突：违反唯一性约束或关联数据不存在"),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception):
        # 未预期异常统一兜底，避免把堆栈暴露给前端
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_err(50000, "服务器内部错误"),
        )
