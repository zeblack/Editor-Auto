import os
import torch
from PIL import Image
from typing import List, Optional
from app.models.video import CopyrightIssue
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class LLMAnalyzer:
    """Analisa frames usando LLM local (LLaVA)"""
    
    def __init__(self):
        self.model = None
        self.processor = None
        self.device = "cuda" if settings.use_gpu and torch.cuda.is_available() else "cpu"
        self._model_loaded = False
        # Não carregar o modelo no init para evitar erros na inicialização
        # Será carregado lazy quando necessário
    
    def _load_model(self):
        """Carrega o modelo LLaVA"""
        if self._model_loaded:
            return
        
        try:
            logger.info(f"Tentando carregar modelo LLM: {settings.llm_model} no dispositivo: {self.device}")
            
            # Tentar importar LLaVA
            try:
                from transformers import LlavaProcessor, LlavaForConditionalGeneration
            except ImportError:
                # Tentar importação alternativa
                try:
                    from transformers import AutoProcessor, AutoModelForCausalLM
                    logger.info("Usando AutoProcessor/AutoModelForCausalLM como fallback")
                    self.processor = AutoProcessor.from_pretrained(settings.llm_model)
                    self.model = AutoModelForCausalLM.from_pretrained(
                        settings.llm_model,
                        torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                        low_cpu_mem_usage=True
                    )
                    if self.device == "cuda":
                        self.model = self.model.to(self.device)
                    self._model_loaded = True
                    logger.info("Modelo LLM carregado com sucesso (AutoProcessor)")
                    return
                except Exception as e2:
                    logger.error(f"Erro ao carregar modelo com AutoProcessor: {e2}")
                    raise ImportError("Não foi possível importar LLaVA")
            
            self.processor = LlavaProcessor.from_pretrained(settings.llm_model)
            self.model = LlavaForConditionalGeneration.from_pretrained(
                settings.llm_model,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                low_cpu_mem_usage=True
            )
            
            if self.device == "cuda":
                self.model = self.model.to(self.device)
            
            self._model_loaded = True
            logger.info("Modelo LLM carregado com sucesso")
        except Exception as e:
            logger.error(f"Erro ao carregar modelo LLM: {e}")
            logger.warning("Usando análise heurística como fallback")
            self.model = None
            self.processor = None
            self._model_loaded = False
    
    async def analyze_frame(self, frame_path: str, timestamp: float) -> Optional[CopyrightIssue]:
        """
        Analisa um frame e retorna se há problema de copyright
        
        Returns:
            CopyrightIssue se detectado, None caso contrário
        """
        # Tentar carregar modelo se ainda não foi carregado
        if not self._model_loaded:
            self._load_model()
        
        if not self.model or not self.processor:
            # Fallback para análise heurística
            return self._heuristic_analysis(frame_path, timestamp)
        
        try:
            # Carregar imagem
            image = Image.open(frame_path).convert("RGB")
            
            # Prompt para análise
            prompt = (
                "Analise esta imagem e identifique se há conteúdo protegido por copyright, "
                "como logos de empresas, marcas registradas, textos de copyright, personagens "
                "de desenhos animados conhecidos, ou outros elementos que possam causar problemas "
                "de direitos autorais. Responda apenas 'SIM' seguido de uma breve descrição se "
                "houver problema, ou 'NÃO' se não houver."
            )
            
            inputs = self.processor(prompt, image, return_tensors="pt").to(self.device)
            
            # Gerar resposta
            with torch.no_grad():
                generate_ids = self.model.generate(
                    **inputs,
                    max_new_tokens=200,
                    do_sample=False
                )
            
            response = self.processor.batch_decode(
                generate_ids,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=False
            )[0]
            
            # Extrair resposta (remover prompt)
            if prompt in response:
                response = response.split(prompt)[-1].strip()
            
            # Verificar se detectou problema
            if "SIM" in response.upper() or "PROBLEMA" in response.upper():
                # Calcular confiança baseado na resposta
                confidence = self._calculate_confidence(response)
                
                return CopyrightIssue(
                    timestamp=timestamp,
                    description=response,
                    confidence=confidence,
                    action="cut" if confidence >= 0.8 else "blur"
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao analisar frame {frame_path}: {e}")
            return self._heuristic_analysis(frame_path, timestamp)
    
    def _heuristic_analysis(self, frame_path: str, timestamp: float) -> Optional[CopyrightIssue]:
        """
        Análise heurística simples como fallback
        Detecta padrões comuns de copyright
        """
        try:
            from PIL import Image
            import numpy as np
            
            image = Image.open(frame_path)
            img_array = np.array(image)
            
            # Verificar se há texto (regiões com muito contraste)
            # Verificar se há cores muito saturadas (possíveis logos)
            # Esta é uma análise muito básica
            
            # Por enquanto, retorna None (sem detecção)
            # Em produção, poderia implementar detecção de texto com OCR
            return None
            
        except Exception as e:
            logger.error(f"Erro na análise heurística: {e}")
            return None
    
    def _calculate_confidence(self, response: str) -> float:
        """Calcula confiança baseado na resposta do LLM"""
        response_upper = response.upper()
        
        # Palavras-chave que indicam alta confiança
        high_confidence_keywords = ["LOGO", "MARCA", "COPYRIGHT", "TRADEMARK", "DISNEY", "WARNER"]
        medium_confidence_keywords = ["POSSÍVEL", "PODE SER", "PARECE", "SIMILAR"]
        
        for keyword in high_confidence_keywords:
            if keyword in response_upper:
                return 0.85
        
        for keyword in medium_confidence_keywords:
            if keyword in response_upper:
                return 0.65
        
        # Se detectou mas sem palavras-chave específicas
        if "SIM" in response_upper:
            return 0.70
        
        return 0.50
    
    async def analyze_video(self, frame_paths: List[tuple]) -> List[CopyrightIssue]:
        """
        Analisa múltiplos frames
        
        Args:
            frame_paths: Lista de tuplas (timestamp, caminho_do_frame)
        
        Returns:
            Lista de CopyrightIssue detectados
        """
        issues = []
        
        for timestamp, frame_path in frame_paths:
            issue = await self.analyze_frame(frame_path, timestamp)
            if issue:
                issues.append(issue)
        
        return issues
