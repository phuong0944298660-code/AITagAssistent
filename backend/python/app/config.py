import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "Qwen3-Omni-30B-A3B-Instruct"
    embedding_model: str = "bge-m3"
    vector_db_path: str = "./data/chroma_db"
    excel_path: str = "../../docs/DMP标签宽表_20250724_全量标签_在线标签(临时).xlsx"
    redis_host: str = ""
    redis_port: int = 6379
    redis_db: int = 10
    redis_password: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
