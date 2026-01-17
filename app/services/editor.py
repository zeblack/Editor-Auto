import os
import asyncio
from datetime import datetime
from typing import Dict, Optional, List
import logging

from app.models.video import ProcessingJob, JobStatus, CopyrightIssue
from app.services.llm_analyzer import LLMAnalyzer
from app.services.video_processor import VideoProcessor
from app.services.frame_extractor import FrameExtractor
from app.config import settings
from app.utils.file_utils import get_file_size_mb, ensure_directory

logger = logging.getLogger(__name__)

class VideoEditor:
    """Orquestra o processo completo de edição de vídeo"""
    
    def __init__(self):
        self.llm_analyzer = LLMAnalyzer()
        self.video_processor = VideoProcessor()
        self.frame_extractor = FrameExtractor(interval=settings.frame_interval)
        self.jobs: Dict[str, ProcessingJob] = {}
        
        # Garantir que diretórios existem
        ensure_directory(settings.upload_dir)
        ensure_directory(settings.processed_dir)
    
    async def process_video(self, job_id: str, input_path: str):
        """Processa vídeo completo"""
        try:
            # Criar job
            job = ProcessingJob(
                job_id=job_id,
                status=JobStatus.PENDING,
                input_file=input_path,
                created_at=datetime.now(),
                status_message="Inicializando processamento..."
            )
            self.jobs[job_id] = job
            
            logger.info(f"🚀 Iniciando processamento do job {job_id}")
            
            # Obter informações do vídeo
            job.status = JobStatus.PENDING
            job.progress = 0.05
            job.status_message = "Analisando informações do vídeo..."
            logger.info(f"📹 Analisando informações do vídeo: {input_path}")
            
            try:
                video_info = self.video_processor.get_video_info(input_path)
                job.video_duration = video_info['duration']
                job.file_size_mb = get_file_size_mb(input_path)
                logger.info(f"✅ Vídeo: {job.video_duration:.2f}s, {job.file_size_mb:.2f}MB")
                job.status_message = f"Vídeo carregado: {job.video_duration:.1f}s, {job.file_size_mb:.2f}MB"
            except Exception as e:
                logger.error(f"❌ Erro ao obter informações do vídeo: {e}")
                raise
            
            # Análise com LLM
            job.status = JobStatus.ANALYZING
            job.progress = 0.10
            job.status_message = "Extraindo frames do vídeo..."
            logger.info("🎞️ Extraindo frames para análise")
            
            frames = self.frame_extractor.extract_frames(input_path)
            logger.info(f"✅ Extraídos {len(frames)} frames para análise")
            job.status_message = f"Extraídos {len(frames)} frames. Iniciando análise com IA..."
            job.progress = 0.20
            
            # Analisar frames
            logger.info("🤖 Analisando frames com LLM para detectar copyright...")
            total_frames = len(frames)
            analyzed_count = 0
            
            job.copyright_issues = []
            for idx, (timestamp, frame_path) in enumerate(frames):
                # Atualizar progresso durante análise
                analyzed_count += 1
                progress_base = 0.20
                progress_range = 0.40  # 20% a 60%
                frame_progress = (analyzed_count / total_frames) * progress_range
                job.progress = progress_base + frame_progress
                job.status_message = f"Analisando frame {analyzed_count}/{total_frames} com IA..."
                
                issue = await self.llm_analyzer.analyze_frame(frame_path, timestamp)
                if issue:
                    job.copyright_issues.append(issue)
                    logger.info(f"⚠️ Copyright detectado em {timestamp:.1f}s: {issue.description[:50]}")
            
            logger.info(f"✅ Análise concluída: {len(job.copyright_issues)} problemas de copyright detectados")
            job.status_message = f"Análise concluída: {len(job.copyright_issues)} problemas detectados"
            job.progress = 0.60
            
            # Limpar frames temporários
            logger.info("🧹 Limpando arquivos temporários...")
            for _, frame_path in frames:
                try:
                    if os.path.exists(frame_path):
                        os.remove(frame_path)
                except:
                    pass
            
            job.progress = 0.65
            
            # Preparar edições
            job.status = JobStatus.PROCESSING
            job.status_message = "Preparando edições (cortes e blur)..."
            logger.info("✂️ Preparando edições...")
            
            cuts, blur_regions = self._prepare_edits(job.copyright_issues)
            
            logger.info(f"✅ Edições preparadas: {len(cuts)} cortes, {len(blur_regions)} regiões para blur")
            job.status_message = f"Preparando: {len(cuts)} cortes e {len(blur_regions)} blur"
            job.progress = 0.70
            
            # Processar vídeo
            output_path = os.path.join(settings.processed_dir, f"{job_id}_final.mp4")
            job.status_message = "Processando vídeo com FFmpeg (isso pode levar alguns minutos)..."
            logger.info(f"🎬 Iniciando processamento FFmpeg: {output_path}")
            
            self.video_processor.process_video(
                input_path,
                output_path,
                cuts=cuts if cuts else None,
                blur_regions=blur_regions if blur_regions else None
            )
            
            job.progress = 0.95
            job.status_message = "Finalizando processamento..."
            logger.info("✅ Processamento FFmpeg concluído")
            
            job.progress = 1.0
            job.status = JobStatus.COMPLETED
            job.output_file = output_path
            job.status_message = f"✅ Processamento concluído! {len(cuts)} cortes e {len(blur_regions)} blur aplicados."
            job.completed_at = datetime.now()
            
            logger.info(f"🎉 Processamento concluído com sucesso: {output_path}")
            
        except Exception as e:
            logger.error(f"❌ Erro no processamento do job {job_id}: {e}")
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.status_message = f"❌ Erro: {str(e)}"
            job.completed_at = datetime.now()
    
    def _prepare_edits(self, issues: List[CopyrightIssue]) -> tuple:
        """
        Prepara lista de cortes e blur baseado nos problemas detectados
        
        Returns:
            Tupla (cuts, blur_regions)
        """
        cuts = []
        blur_regions = []
        
        for issue in issues:
            # Decidir ação baseado na confiança
            if issue.action == "cut" or issue.confidence >= settings.copyright_confidence_cut:
                # Cortar segmento (2 segundos antes e depois)
                start = max(0, issue.timestamp - 2)
                end = issue.timestamp + 2
                cuts.append((start, end))
            elif issue.action == "blur" or issue.confidence >= settings.copyright_confidence_blur:
                # Aplicar blur (3 segundos de duração)
                blur_regions.append({
                    'timestamp': max(0, issue.timestamp - 1),
                    'duration': 3.0
                })
        
        # Remover cortes sobrepostos
        cuts = self._merge_overlapping_cuts(cuts)
        
        return cuts, blur_regions
    
    def _merge_overlapping_cuts(self, cuts: List[tuple]) -> List[tuple]:
        """Mescla cortes sobrepostos"""
        if not cuts:
            return []
        
        # Ordenar por start
        cuts = sorted(cuts, key=lambda x: x[0])
        merged = [cuts[0]]
        
        for current in cuts[1:]:
            last = merged[-1]
            # Se sobrepõe ou está próximo (menos de 1 segundo), mesclar
            if current[0] <= last[1] + 1:
                merged[-1] = (last[0], max(last[1], current[1]))
            else:
                merged.append(current)
        
        return merged
    
    def get_job_status(self, job_id: str) -> Optional[ProcessingJob]:
        """Retorna status do job"""
        return self.jobs.get(job_id)
    
    def list_all_jobs(self) -> List[Dict]:
        """Lista todos os jobs"""
        return [job.model_dump() for job in self.jobs.values()]
