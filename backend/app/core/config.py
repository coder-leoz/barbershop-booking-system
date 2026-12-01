"""应用配置：从 .env 读取环境变量"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全局配置，所有字段可用同名环境变量覆盖"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # 应用
    APP_NAME: str = "barbershop-booking-system"
    DEBUG: bool = True

    # 数据库
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "123456"
    DB_NAME: str = "barbershop_booking"

    # JWT
    JWT_SECRET_KEY: str = "change-me-to-a-long-random-string"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    # 跨域白名单（逗号分隔）
    CORS_ORIGINS: str = "http://127.0.0.1:5173"

    @property
    def database_url(self) -> str:
        """拼接 SQLAlchemy 连接串（PyMySQL 驱动，utf8mb4）"""
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        """把逗号分隔的字符串拆成列表"""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
