"""统一响应结构工具"""
from typing import Any


def success(data: Any = None, message: str = "success") -> dict:
    """统一成功响应：{code: 0, message, data}"""
    return {"code": 0, "message": message, "data": data}
