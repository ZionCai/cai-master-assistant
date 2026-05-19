from pydantic_settings import BaseSettings
from pathlib import Path
import tempfile


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./data/papers.db"
    log_level: str = "INFO"

    # DeepSeek API (OpenAI 兼容)
    llm_api_url: str = "https://api.deepseek.com/v1/chat/completions"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"

    search_max_results: int = 50
    crawler_request_delay_min: float = 3.0
    crawler_request_delay_max: float = 8.0

    data_dir: Path = Path("./data")
    pdf_dir: Path = Path("./data/pdfs")
    ppt_dir: Path = Path("./data/ppts")

    # 临时目录（上传文件、生成的PPT等）
    temp_dir: Path = Path(tempfile.gettempdir()) / "paper-assistant"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# 确保目录存在
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.pdf_dir.mkdir(parents=True, exist_ok=True)
settings.ppt_dir.mkdir(parents=True, exist_ok=True)
settings.temp_dir.mkdir(parents=True, exist_ok=True)
