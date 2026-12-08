import os
import shutil
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from app.chunk import procesar_ruta
from app.embed import embed_query, embed_texts
from app.generate import generar_respuesta_rag
from app.store import CHROMA_PATH, add_chunks, count_chunks, query_similar

load_dotenv()
app = FastAPI(
    title="Chocoyogo's IA",
    description="Sistema RAG con FastAPI, ChromaDB y Google AI (Embeddings + Gemini)",
    version="1.10.02",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, description="pregunta del usuario en español")
    top_k: int = Field(default=3, ge=1, le=10, description="cantidad de chunks a recuperar")

class CitationItem(BaseModel):
    id: int
    chunk_id: str
    source: str
    title: str
    text: str
    score: float

class QueryResponse(BaseModel):
    answer: str
    citations: list[CitationItem]
    abstained: bool

@app.get("/health")
def health_check():
    try:
        total_chunks = count_chunks()
        return {
            "status": "ok",
            "chroma_accessible": True,
            "chroma_path": CHROMA_PATH,
            "indexed_chunks": total_chunks,
            "google_api_key_loaded": bool(os.getenv("GOOGLE_API_KEY")),
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"ChromaDB no disponible: {e}")


@app.post("/ingest")
async def ingest_documents(
    files: list[UploadFile] | None = File(default=None),
    directory_path: str | None = Form(default=None),
    chunk_size: int = Form(default=250),
    overlap: int = Form(default=50),
):

    if overlap < 0 or overlap >= chunk_size:
        raise HTTPException(
            status_code=400,
            detail="Parámetros inválidos: overlap debe ser >= 0 y menor que chunk_size.",
        )
    temp_dir = None
    try:
        archivos_validos = [f for f in (files or []) if f.filename]
        if archivos_validos:
            temp_dir = Path(tempfile.mkdtemp(prefix="chocoyogos_ingest_"))
            for archivo in archivos_validos:
                ext = Path(archivo.filename).suffix.lower()
                if ext not in {".txt", ".md", ".pdf"}:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Formato no soportado en '{archivo.filename}'. Usa .txt, .md o .pdf.",
                    )
                destino = temp_dir / Path(archivo.filename).name
                contenido = await archivo.read()
                destino.write_bytes(contenido)

            ruta_a_procesar = temp_dir
        else:
            ruta_a_procesar = Path(directory_path.strip() if directory_path else "data")
            if not ruta_a_procesar.exists():
                raise HTTPException(
                    status_code=400,
                    detail=f"No se encontró la ruta '{ruta_a_procesar}' y no se subieron archivos.",
                )

        docs_count, chunks = procesar_ruta(
            ruta_objetivo=ruta_a_procesar,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No se encontró texto válido para indexar en los documentos proporcionados.",
            )

        vectores = embed_texts([c["text"] for c in chunks])
        chunks_guardados = add_chunks(chunks, vectores)

        return {
            "status": "ok",
            "documents_indexed": docs_count,
            "chunks_indexed": chunks_guardados,
            "total_chunks_in_index": count_chunks(),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error durante la ingesta: {e}")
    finally:
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


@app.post("/query", response_model=QueryResponse)
def query_rag(payload: QueryRequest):
    pregunta = payload.question.strip()
    if not pregunta:
        raise HTTPException(status_code=400, detail="La pregunta no puede estar en blanco.")

    try:
        if count_chunks() == 0:
            return QueryResponse(
                answer="No tengo evidencia suficiente porque el índice está vacío. Por favor carga documentos primero.",
                citations=[],
                abstained=True,
            )

        vector_pregunta = embed_query(pregunta)
        chunks_similares = query_similar(vector_pregunta, top_k=payload.top_k)
        resultado = generar_respuesta_rag(pregunta, chunks_similares)

        return QueryResponse(
            answer=resultado["answer"],
            citations=[CitationItem(**c) for c in resultado["citations"]],
            abstained=resultado["abstained"],
        )

    except HTTPException:
        raise
    except Exception as e:
        # Evitar devolver 500 ante fallos inesperados y responder de forma controlada
        return QueryResponse(
            answer=f"No fue posible completar la consulta por falta de evidencia o error de servicio: {e}",
            citations=[],
            abstained=True,
        )