from pydantic import BaseModel
from enum import Enum
from typing import Optional, List, Dict
from datetime import datetime

class JobStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class CopyrightIssue(BaseModel):
    timestamp: float
    description: str
    confidence: float
    region: Optional[Dict] = None
    action: Optional[str] = None  # "cut" ou "blur"

class ProcessingJob(BaseModel):
    job_id: str
    status: JobStatus
    input_file: str
    output_file: Optional[str] = None
    copyright_issues: List[CopyrightIssue] = []
    progress: float = 0.0
    status_message: Optional[str] = None  # Mensagem de status detalhada
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    video_duration: Optional[float] = None
    file_size_mb: Optional[float] = None
