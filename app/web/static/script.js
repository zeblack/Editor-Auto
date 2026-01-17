const API_BASE = '/api/v1';

// Elementos DOM
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const uploadProgress = document.getElementById('uploadProgress');
const progressFill = document.getElementById('progressFill');
const jobsList = document.getElementById('jobsList');

// Event listeners
uploadArea.addEventListener('click', () => fileInput.click());
uploadArea.addEventListener('dragover', handleDragOver);
uploadArea.addEventListener('dragleave', handleDragLeave);
uploadArea.addEventListener('drop', handleDrop);
fileInput.addEventListener('change', handleFileSelect);

// Drag and drop
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

// Upload de arquivo
async function handleFile(file) {
    if (!file.type.startsWith('video/')) {
        alert('Por favor, selecione um arquivo de vídeo');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    uploadProgress.style.display = 'block';
    progressFill.style.width = '10%';
    progressFill.textContent = 'Enviando...';
    
    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Erro ao fazer upload');
        }
        
        const data = await response.json();
        progressFill.style.width = '100%';
        progressFill.textContent = 'Upload concluído! Processando...';
        
        // Aguardar um pouco e recarregar jobs
        setTimeout(() => {
            uploadProgress.style.display = 'none';
            progressFill.style.width = '0%';
            loadJobs();
        }, 2000);
        
    } catch (error) {
        alert(`Erro: ${error.message}`);
        uploadProgress.style.display = 'none';
        progressFill.style.width = '0%';
    }
}

// Carregar lista de jobs
async function loadJobs() {
    jobsList.innerHTML = '<p class="loading">Carregando jobs...</p>';
    
    try {
        const response = await fetch(`${API_BASE}/jobs`);
        const data = await response.json();
        
        if (data.jobs.length === 0) {
            jobsList.innerHTML = '<p class="empty">Nenhum job encontrado</p>';
            return;
        }
        
        jobsList.innerHTML = data.jobs.map(job => createJobCard(job)).join('');
        
        // Adicionar event listeners aos botões
        data.jobs.forEach(job => {
            if (job.status === 'completed') {
                const downloadBtn = document.getElementById(`download-${job.job_id}`);
                if (downloadBtn) {
                    downloadBtn.addEventListener('click', () => downloadVideo(job.job_id));
                }
            }
            
            const deleteBtn = document.getElementById(`delete-${job.job_id}`);
            if (deleteBtn) {
                deleteBtn.addEventListener('click', () => deleteJob(job.job_id));
            }
        });
        
        // Auto-refresh para jobs em processamento (mais frequente)
        const processingJobs = data.jobs.filter(j => 
            j.status === 'pending' || j.status === 'analyzing' || j.status === 'processing'
        );
        
        if (processingJobs.length > 0) {
            setTimeout(loadJobs, 1500); // Atualizar a cada 1.5 segundos para feedback mais rápido
        }
        
    } catch (error) {
        jobsList.innerHTML = `<p class="empty">Erro ao carregar jobs: ${error.message}</p>`;
    }
}

// Criar card de job
function createJobCard(job) {
    const statusClass = `status-${job.status}`;
    const statusText = {
        'pending': 'Pendente',
        'analyzing': 'Analisando',
        'processing': 'Processando',
        'completed': 'Concluído',
        'failed': 'Falhou'
    }[job.status] || job.status;
    
    const progress = Math.round((job.progress || 0) * 100);
    const createdDate = new Date(job.created_at).toLocaleString('pt-BR');
    
    let copyrightIssuesHtml = '';
    if (job.copyright_issues && job.copyright_issues.length > 0) {
        copyrightIssuesHtml = `
            <div class="copyright-issues">
                <div class="issues-title">⚠️ Problemas de Copyright Detectados: ${job.copyright_issues.length}</div>
                ${job.copyright_issues.slice(0, 3).map(issue => `
                    <div class="issue-item">
                        <div class="issue-timestamp">${formatTime(issue.timestamp)}s</div>
                        <div class="issue-description">${issue.description.substring(0, 100)}${issue.description.length > 100 ? '...' : ''}</div>
                    </div>
                `).join('')}
                ${job.copyright_issues.length > 3 ? `<p style="font-size: 0.85em; color: #666; margin-top: 8px;">+${job.copyright_issues.length - 3} mais...</p>` : ''}
            </div>
        `;
    }
    
    return `
        <div class="job-card">
            <div class="job-header">
                <div class="job-id">ID: ${job.job_id.substring(0, 8)}...</div>
                <span class="job-status ${statusClass}">${statusText}</span>
            </div>
            
            <div class="job-info">
                <div class="info-item">
                    <span class="info-label">Criado em</span>
                    <span class="info-value">${createdDate}</span>
                </div>
                ${job.video_duration ? `
                    <div class="info-item">
                        <span class="info-label">Duração</span>
                        <span class="info-value">${formatTime(job.video_duration)}</span>
                    </div>
                ` : ''}
                ${job.file_size_mb ? `
                    <div class="info-item">
                        <span class="info-label">Tamanho</span>
                        <span class="info-value">${job.file_size_mb.toFixed(2)} MB</span>
                    </div>
                ` : ''}
            </div>
            
            ${(job.status === 'analyzing' || job.status === 'processing' || job.status === 'pending') ? `
                <div class="job-progress">
                    <div class="progress-text">
                        <span>${job.status_message || 'Processando...'}</span>
                        <span>${progress}%</span>
                    </div>
                    <div class="progress-bar-small">
                        <div class="progress-fill-small" style="width: ${progress}%"></div>
                    </div>
                    ${job.status_message ? `
                        <div class="status-message" style="font-size: 0.85em; color: #666; margin-top: 8px; font-style: italic;">
                            ${job.status_message}
                        </div>
                    ` : ''}
                </div>
            ` : ''}
            
            ${copyrightIssuesHtml}
            
            ${job.error ? `
                <div style="background: #f8d7da; color: #842029; padding: 10px; border-radius: 6px; margin-top: 15px;">
                    <strong>Erro:</strong> ${job.error}
                </div>
            ` : ''}
            
            <div class="job-actions">
                ${job.status === 'completed' ? `
                    <a href="${API_BASE}/download/${job.job_id}" class="btn btn-primary" id="download-${job.job_id}">
                        ⬇️ Download
                    </a>
                ` : ''}
                <button class="btn btn-danger" id="delete-${job.job_id}">
                    🗑️ Deletar
                </button>
            </div>
        </div>
    `;
}

// Download de vídeo
function downloadVideo(jobId) {
    window.location.href = `${API_BASE}/download/${jobId}`;
}

// Deletar job
async function deleteJob(jobId) {
    if (!confirm('Tem certeza que deseja deletar este job?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/jobs/${jobId}`, {
            method: 'DELETE'
        });
        
        if (!response.ok) {
            throw new Error('Erro ao deletar job');
        }
        
        loadJobs();
    } catch (error) {
        alert(`Erro ao deletar: ${error.message}`);
    }
}

// Formatar tempo
function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// Carregar jobs ao carregar a página
document.addEventListener('DOMContentLoaded', loadJobs);
