import ffmpeg
import os
from typing import List, Tuple, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class VideoProcessor:
    """Processa vídeos usando FFmpeg"""
    
    def __init__(self):
        pass
    
    def get_video_info(self, video_path: str) -> Dict:
        """Obtém informações do vídeo"""
        try:
            probe = ffmpeg.probe(video_path)
            video_info = next(
                (s for s in probe['streams'] if s['codec_type'] == 'video'),
                None
            )
            
            if not video_info:
                raise ValueError("Nenhum stream de vídeo encontrado")
            
            duration = float(probe['format'].get('duration', 0))
            width = int(video_info.get('width', 0))
            height = int(video_info.get('height', 0))
            
            # Calcular FPS
            r_frame_rate = video_info.get('r_frame_rate', '30/1')
            if '/' in r_frame_rate:
                num, den = map(int, r_frame_rate.split('/'))
                fps = num / den if den > 0 else 30
            else:
                fps = float(r_frame_rate)
            
            return {
                'duration': duration,
                'width': width,
                'height': height,
                'fps': fps,
                'codec': video_info.get('codec_name', 'unknown')
            }
        except Exception as e:
            logger.error(f"Erro ao obter informações do vídeo: {e}")
            raise
    
    def cut_video_segments(self, input_path: str, output_path: str, 
                          cuts: List[Tuple[float, float]]) -> str:
        """
        Remove segmentos do vídeo
        
        Args:
            input_path: Caminho do vídeo de entrada
            output_path: Caminho do vídeo de saída
            cuts: Lista de tuplas (start, end) em segundos a serem removidos
        """
        if not cuts:
            # Sem cortes, apenas copia
            try:
                (
                    ffmpeg
                    .input(input_path)
                    .output(output_path, codec='copy')
                    .overwrite_output()
                    .run(quiet=True)
                )
                return output_path
            except Exception as e:
                logger.error(f"Erro ao copiar vídeo: {e}")
                raise
        
        try:
            # Ordenar cortes por timestamp
            cuts = sorted(cuts, key=lambda x: x[0])
            
            # Obter informações do vídeo
            info = self.get_video_info(input_path)
            duration = info['duration']
            
            # Construir filtro complexo para concatenar segmentos mantidos
            segments = []
            last_end = 0
            
            for start, end in cuts:
                # Segmento antes do corte
                if start > last_end:
                    segments.append({
                        'start': last_end,
                        'end': start
                    })
                last_end = max(last_end, end)
            
            # Último segmento
            if last_end < duration:
                segments.append({
                    'start': last_end,
                    'end': duration
                })
            
            if not segments:
                # Todos os segmentos foram cortados, criar vídeo vazio curto
                (
                    ffmpeg
                    .input(input_path, t=0.1)
                    .output(output_path, vcodec='libx264', acodec='aac')
                    .overwrite_output()
                    .run(quiet=True)
                )
                return output_path
            
            # Se há apenas um segmento, usar método simples
            if len(segments) == 1:
                seg = segments[0]
                (
                    ffmpeg
                    .input(input_path, ss=seg['start'], t=seg['end'] - seg['start'])
                    .output(output_path, vcodec='libx264', acodec='aac', 
                           preset='medium', crf=23)
                    .overwrite_output()
                    .run(quiet=True)
                )
                return output_path
            
            # Múltiplos segmentos - usar concat
            concat_file = output_path.replace('.mp4', '_concat.txt')
            with open(concat_file, 'w') as f:
                for seg in segments:
                    f.write(f"file '{input_path}'\n")
                    f.write(f"inpoint {seg['start']}\n")
                    f.write(f"outpoint {seg['end']}\n")
            
            try:
                (
                    ffmpeg
                    .input(concat_file, format='concat', safe=0)
                    .output(output_path, vcodec='libx264', acodec='aac',
                           preset='medium', crf=23)
                    .overwrite_output()
                    .run(quiet=True)
                )
            finally:
                if os.path.exists(concat_file):
                    os.remove(concat_file)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Erro ao cortar vídeo: {e}")
            raise
    
    def apply_blur(self, input_path: str, output_path: str,
                   blur_regions: List[Dict]) -> str:
        """
        Aplica blur no vídeo
        
        Args:
            input_path: Caminho do vídeo de entrada
            output_path: Caminho do vídeo de saída
            blur_regions: Lista de dicts com {timestamp, duration, x, y, width, height}
                         Se x, y, width, height não fornecidos, aplica blur em toda a tela
        """
        if not blur_regions:
            # Sem blur, apenas copia
            try:
                (
                    ffmpeg
                    .input(input_path)
                    .output(output_path, codec='copy')
                    .overwrite_output()
                    .run(quiet=True)
                )
                return output_path
            except Exception as e:
                logger.error(f"Erro ao copiar vídeo: {e}")
                raise
        
        try:
            # Obter informações do vídeo
            info = self.get_video_info(input_path)
            
            # Construir filtro de blur
            # Aplicar blur em intervalos específicos
            filter_parts = []
            
            for i, region in enumerate(blur_regions):
                timestamp = region.get('timestamp', 0)
                duration = region.get('duration', 1.0)
                end_time = timestamp + duration
                
                # Aplicar blur em toda a tela no intervalo especificado
                filter_parts.append(
                    f"boxblur=20:enable='between(t,{timestamp},{end_time})'"
                )
            
            if filter_parts:
                # Combinar filtros
                vf = ",".join(filter_parts)
            else:
                vf = "boxblur=20"
            
            (
                ffmpeg
                .input(input_path)
                .output(
                    output_path,
                    vf=vf,
                    vcodec='libx264',
                    acodec='aac',
                    preset='medium',
                    crf=23
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            return output_path
            
        except Exception as e:
            logger.error(f"Erro ao aplicar blur: {e}")
            raise
    
    def process_video(self, input_path: str, output_path: str,
                       cuts: Optional[List[Tuple[float, float]]] = None,
                       blur_regions: Optional[List[Dict]] = None) -> str:
        """
        Processa vídeo aplicando cortes e blur
        
        Args:
            input_path: Caminho do vídeo de entrada
            output_path: Caminho do vídeo de saída
            cuts: Segmentos a serem cortados
            blur_regions: Regiões para aplicar blur
        """
        temp_path = output_path.replace('.mp4', '_temp.mp4')
        current_input = input_path
        
        try:
            # Aplicar cortes primeiro
            if cuts:
                logger.info(f"Aplicando {len(cuts)} cortes no vídeo")
                self.cut_video_segments(current_input, temp_path, cuts)
                if current_input != input_path and os.path.exists(current_input):
                    os.remove(current_input)
                current_input = temp_path
            
            # Aplicar blur
            if blur_regions:
                logger.info(f"Aplicando blur em {len(blur_regions)} regiões")
                self.apply_blur(current_input, output_path, blur_regions)
                if current_input != input_path and os.path.exists(current_input):
                    os.remove(current_input)
            else:
                # Sem blur, apenas renomeia/move
                if current_input != output_path:
                    os.rename(current_input, output_path)
            
            return output_path
            
        except Exception as e:
            # Limpar arquivos temporários em caso de erro
            if os.path.exists(temp_path) and temp_path != output_path:
                try:
                    os.remove(temp_path)
                except:
                    pass
            raise
