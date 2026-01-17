# Editor Auto - Sistema de Edição Automática de Vídeos

Aplicação Docker para processamento automático de vídeos com detecção de copyright usando LLM local. O sistema analisa vídeos, identifica conteúdo protegido por direitos autorais e aplica edições automáticas (cortes e blur).

## 🎯 Funcionalidades

- **Upload de Vídeos**: Interface web para upload de vídeos
- **Análise Automática**: Detecção de conteúdo protegido por copyright usando LLM local (LLaVA)
- **Edição Inteligente**: 
  - Cortes automáticos em segmentos críticos
  - Aplicação de blur em regiões moderadas
- **Processamento Assíncrono**: Jobs em background com acompanhamento de progresso
- **Interface Web**: Interface moderna e responsiva para gerenciar processamentos

## 🏗️ Arquitetura

```
Upload → Análise LLM → Detecção Copyright → Decisão (Cortar/Blur) → Processamento FFmpeg → Download
```

## 📋 Requisitos

- Docker
- Docker Compose
- 8GB+ de RAM recomendado (para LLM local)
- GPU opcional (acelera processamento do LLM)

## 🚀 Instalação

1. **Clone o repositório** (ou crie os arquivos conforme a estrutura)

2. **Configure as variáveis de ambiente**:
   ```bash
   cp .env.example .env
   ```
   
   Edite o `.env` conforme necessário:
   ```env
   ENVIRONMENT=production
   FRAME_INTERVAL=10
   MAX_VIDEO_SIZE_MB=5000
   LLM_MODEL=llava-hf/llava-1.5-7b-hf
   USE_GPU=false
   ```

3. **Construa e inicie os containers**:
   ```bash
   docker-compose up --build
   ```

4. **Acesse a aplicação**:
   - Interface Web: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## 📖 Uso

### Via Interface Web

1. Acesse http://localhost:8000
2. Faça upload de um vídeo (arraste e solte ou clique para selecionar)
3. Aguarde o processamento (pode levar alguns minutos dependendo do tamanho)
4. Baixe o vídeo editado quando o status mostrar "Concluído"

### Via API

#### Upload de Vídeo
```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "file=@seu_video.mp4"
```

Resposta:
```json
{
  "job_id": "uuid-do-job",
  "status": "processing",
  "message": "Vídeo recebido e processamento iniciado",
  "file_size_mb": 125.5
}
```

#### Verificar Status
```bash
curl "http://localhost:8000/api/v1/status/{job_id}"
```

#### Download do Vídeo Processado
```bash
curl "http://localhost:8000/api/v1/download/{job_id}" -o video_editado.mp4
```

#### Listar Todos os Jobs
```bash
curl "http://localhost:8000/api/v1/jobs"
```

## 🔧 Configuração

### Variáveis de Ambiente

- `ENVIRONMENT`: Ambiente de execução (development/production)
- `FRAME_INTERVAL`: Intervalo em segundos para extração de frames (padrão: 10)
- `MAX_VIDEO_SIZE_MB`: Tamanho máximo de vídeo em MB (padrão: 5000)
- `LLM_MODEL`: Modelo LLM a ser usado (padrão: llava-hf/llava-1.5-7b-hf)
- `USE_GPU`: Usar GPU se disponível (true/false)

### Thresholds de Edição

O sistema decide entre cortar ou aplicar blur baseado na confiança da detecção:

- **Confiança ≥ 0.8**: Corta o segmento (2 segundos antes e depois)
- **Confiança ≥ 0.5**: Aplica blur (3 segundos de duração)
- **Confiança < 0.5**: Não edita

## 📁 Estrutura do Projeto

```
Editor-Auto/
├── app/
│   ├── main.py              # FastAPI app
│   ├── config.py            # Configurações
│   ├── models/              # Modelos Pydantic
│   ├── services/            # Serviços de processamento
│   ├── api/                 # Endpoints REST
│   ├── web/                 # Interface web
│   └── utils/               # Utilitários
├── uploads/                 # Vídeos enviados (volume Docker)
├── processed/               # Vídeos processados (volume Docker)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 🧪 Processamento

O processamento segue estas etapas:

1. **Upload**: Vídeo é salvo em `/app/uploads`
2. **Análise**: Frames são extraídos e analisados com LLM local
3. **Detecção**: Problemas de copyright são identificados com timestamps
4. **Decisão**: Sistema decide entre cortar ou aplicar blur
5. **Edição**: FFmpeg processa o vídeo aplicando as edições
6. **Export**: Vídeo final é salvo em `/app/processed`

## ⚠️ Considerações

- **Performance**: Processamento pode ser lento, especialmente com LLM local em CPU
- **Armazenamento**: Vídeos podem ocupar muito espaço (mantidos em `uploads/` e `processed/`)
- **GPU**: Recomendado para processamento mais rápido do LLM
- **Modelo LLM**: O modelo será baixado na primeira execução (pode levar tempo)

## 🐛 Troubleshooting

### Erro ao carregar modelo LLM
- Verifique se há espaço em disco suficiente
- Tente usar um modelo menor ou configurar `USE_GPU=true` se tiver GPU

### Processamento muito lento
- Considere aumentar `FRAME_INTERVAL` para analisar menos frames
- Use GPU se disponível (`USE_GPU=true`)

### Erro de memória
- Reduza `MAX_VIDEO_SIZE_MB` ou aumente os limites de memória no `docker-compose.yml`

## 📝 Licença

Este projeto é fornecido como está, para uso local.

## 🤝 Contribuindo

Sinta-se à vontade para abrir issues ou pull requests com melhorias!
