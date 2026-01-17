import os
from typing import Optional
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings

class Settings(BaseSettings):
    """Configurações da aplicação"""
    
    # Ambiente
    environment: str = os.getenv("ENVIRONMENT", "development")
    
    # Diretórios
    upload_dir: str = "/app/uploads"
    processed_dir: str = "/app/processed"
    models_dir: str = "/app/models"
    
    # Processamento de vídeo
    frame_interval: int = int(os.getenv("FRAME_INTERVAL", "10"))  # segundos
    max_video_size_mb: int = int(os.getenv("MAX_VIDEO_SIZE_MB", "5000"))
    
    # LLM
    llm_model: str = os.getenv("LLM_MODEL", "llava-hf/llava-1.5-7b-hf")
    use_gpu: bool = os.getenv("USE_GPU", "false").lower() == "true"
    
    # Thresholds para decisão de edição
    copyright_confidence_cut: float = 0.8  # Acima disso, corta
    copyright_confidence_blur: float = 0.5  # Acima disso, aplica blur
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
