from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from typing import Optional
import uuid
import os
import logging

from app.services.editor import VideoEditor
from app.models.video import ProcessingJob, JobStatus
from app.config import settings
from app.utils.file_utils import is_video_file, sanitize_filename, get_file_size_mb

logger = logging.getLogger(__name__)

router = APIRouter()

# Instância global do editor
editor = VideoEditor()

@router.post("/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload de vídeo e início do processamento"""
    
    # Validar tipo de arquivo
    if not is_video_file(file.filename):
        raise HTTPException(
            status_code=400,
            detail="Arquivo deve ser um vídeo (MP4, AVI, MKV, etc.)"
        )
    
    # Gerar ID único para o job
    job_id = str(uuid.uuid4())
    
    # Sanitizar nome do arquivo
    safe_filename = sanitize_filename(file.filename)
    upload_path = os.path.join(settings.upload_dir, f"{job_id}_{safe_filename}")
    
    # Salvar arquivo
    try:
        with open(upload_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Verificar tamanho
        file_size_mb = get_file_size_mb(upload_path)
        if file_size_mb > settings.max_video_size_mb:
            os.remove(upload_path)
            raise HTTPException(
                status_code=400,
                detail=f"Arquivo muito grande. Máximo: {settings.max_video_size_mb}MB"
            )
        
        logger.info(f"Vídeo recebido: {upload_path} ({file_size_mb:.2f}MB)")
        
        # Iniciar processamento em background
        background_tasks.add_task(editor.process_video, job_id, upload_path)
        
        return {
            "job_id": job_id,
            "status": "processing",
            "message": "Vídeo recebido e processamento iniciado",
            "file_size_mb": round(file_size_mb, 2)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao fazer upload: {e}")
        if os.path.exists(upload_path):
            try:
                os.remove(upload_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=f"Erro ao processar upload: {str(e)}")

@router.get("/status/{job_id}")
async def get_status(job_id: str):
    """Verificar status do processamento"""
    job = editor.get_job_status(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job não encontrado")
    
    return job.model_dump()

@router.get("/download/{job_id}")
async def download_video(job_id: str):
    """Download do vídeo processado"""
    job = editor.get_job_status(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job não encontrado")
    
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Vídeo ainda não está pronto. Status: {job.status}"
        )
    
    if not job.output_file or not os.path.exists(job.output_file):
        raise HTTPException(status_code=404, detail="Vídeo processado não encontrado")
    
    return FileResponse(
        job.output_file,
        media_type="video/mp4",
        filename=f"{job_id}_edited.mp4"
    )

@router.get("/jobs")
async def list_jobs():
    """Listar todos os jobs"""
    jobs = editor.list_all_jobs()
    # Ordenar por data de criação (mais recentes primeiro)
    jobs.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    return {
        "total": len(jobs),
        "jobs": jobs
    }

@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """Deletar job e arquivos associados"""
    job = editor.get_job_status(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job não encontrado")
    
    # Remover arquivos
    deleted_files = []
    
    if job.input_file and os.path.exists(job.input_file):
        try:
            os.remove(job.input_file)
            deleted_files.append(job.input_file)
        except Exception as e:
            logger.error(f"Erro ao deletar arquivo de entrada: {e}")
    
    if job.output_file and os.path.exists(job.output_file):
        try:
            os.remove(job.output_file)
            deleted_files.append(job.output_file)
        except Exception as e:
            logger.error(f"Erro ao deletar arquivo de saída: {e}")
    
    # Remover do dicionário de jobs
    if job_id in editor.jobs:
        del editor.jobs[job_id]
    
    return {
        "message": "Job deletado com sucesso",
        "deleted_files": deleted_files
    }
