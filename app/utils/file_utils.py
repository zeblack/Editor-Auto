import os
from pathlib import Path
from typing import Optional

def ensure_directory(path: str) -> None:
    """Garante que o diretório existe"""
    Path(path).mkdir(parents=True, exist_ok=True)

def get_file_size_mb(file_path: str) -> float:
    """Retorna o tamanho do arquivo em MB"""
    if not os.path.exists(file_path):
        return 0.0
    size_bytes = os.path.getsize(file_path)
    return size_bytes / (1024 * 1024)

def is_video_file(filename: str) -> bool:
    """Verifica se o arquivo é um vídeo"""
    video_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'}
    return Path(filename).suffix.lower() in video_extensions

def sanitize_filename(filename: str) -> str:
    """Remove caracteres inválidos do nome do arquivo"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename
