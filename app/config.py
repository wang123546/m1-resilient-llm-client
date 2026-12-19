# app/config.py
"""应用配置：从项目根目录的 .env 读取 LLM 相关配置。"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录：app/config.py 的上两级目录，保证无论从哪个 cwd 启动都能找到 .env
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """LLM 服务配置项。"""

    base_url: str   # LLM API 基础地址，如 https://api.openai.com/v1
    api_key: str    # LLM API 密钥
    model: str      # 使用的模型名

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",   # 读取项目根目录 .env
        env_file_encoding="utf-8",    # .env 文件编码
        extra="ignore",               # ★ 关键：.env 中多余变量直接忽略，不报错
        case_sensitive=False,         # 变量名大小写不敏感
    )


# 全局唯一配置实例，其他模块 `from app.config import settings` 即可
settings = Settings()