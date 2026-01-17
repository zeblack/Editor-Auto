from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from app.api.routes import router
from app.config import settings
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Editor Auto - Automatização de Edição de Vídeos",
    description="API para processamento automático de vídeos com detecção de copyright",
    version="1.0.0"
)

# CORS para permitir acesso local
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especificar origens
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir rotas da API
app.include_router(router, prefix="/api/v1")

# Montar arquivos estáticos
try:
    app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
except:
    logger.warning("Diretório de arquivos estáticos não encontrado")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Página principal"""
    try:
        with open("app/web/templates/index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return """
        <html>
            <head><title>Editor Auto</title></head>
            <body>
                <h1>Editor Auto API</h1>
                <p>API está rodando. Acesse <a href="/docs">/docs</a> para documentação.</p>
            </body>
        </html>
        """

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.environment
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
