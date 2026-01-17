import cv2
import os
from typing import List, Tuple
from app.config import settings

class FrameExtractor:
    """Extrai frames de vídeo em intervalos específicos"""
    
    def __init__(self, interval: int = None):
        self.interval = interval or settings.frame_interval
    
    def extract_frames(self, video_path: str, output_dir: str = "/tmp") -> List[Tuple[float, str]]:
        """
        Extrai frames do vídeo a cada N segundos
        
        Returns:
            Lista de tuplas (timestamp, caminho_do_frame)
        """
        frames = []
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise ValueError(f"Não foi possível abrir o vídeo: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps == 0:
            cap.release()
            raise ValueError("Não foi possível determinar o FPS do vídeo")
        
        frame_interval = int(fps * self.interval)
        frame_count = 0
        
        os.makedirs(output_dir, exist_ok=True)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % frame_interval == 0:
                timestamp = frame_count / fps
                frame_filename = f"frame_{int(timestamp)}_{frame_count}.jpg"
                frame_path = os.path.join(output_dir, frame_filename)
                
                # Salvar frame
                cv2.imwrite(frame_path, frame)
                frames.append((timestamp, frame_path))
            
            frame_count += 1
        
        cap.release()
        return frames
    
    def extract_frame_at(self, video_path: str, timestamp: float, output_path: str) -> bool:
        """Extrai um frame específico em um timestamp"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_number = int(timestamp * fps)
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            cv2.imwrite(output_path, frame)
            return True
        return False
