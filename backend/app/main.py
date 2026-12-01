"""FastAPI 应用入口"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import appointments, auth, members, service_items, technicians, workstations
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.response import success

app = FastAPI(
    title=settings.APP_NAME,
    description="理发店会员预约系统 API",
    version="0.2.0",
    docs_url="/docs",
)

# 跨域配置：允许前端开发服务器访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局异常处理：统一错误响应结构
register_exception_handlers(app)

# 注册业务路由
app.include_router(auth.router, prefix="/api")
app.include_router(members.router, prefix="/api")
app.include_router(service_items.router, prefix="/api")
app.include_router(technicians.router, prefix="/api")
app.include_router(workstations.router, prefix="/api")
app.include_router(appointments.router, prefix="/api")


@app.get("/api/health", tags=["系统"])
def health_check():
    """健康检查接口，用于验证服务是否启动"""
    return success({"status": "ok", "app": settings.APP_NAME})
