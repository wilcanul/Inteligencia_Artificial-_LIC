import os
from pathlib import Path
from dotenv import load_dotenv
import chromadb
load_dotenv()
CHROMA_PATH = os.getenv("CHROMA_PATH", "chroma")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "chocoyogos_rag")


def get_collection():
    #Abre o crea la colección persistente de ChromaDB usando distancia coseno
    Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

def count_chunks() -> int:
    #Devuelve el total de chunks almacenados actualmente en ChromaDB
    return get_collection().count()

def add_chunks(chunks: list[dict], embeddings: list[list[float]]) -> int:
    
    #Guarda chunks, vectores y metadatos en ChromaDB, reemplaza sus chunks previos para evitar duplicados si ya existia.
    if not chunks:
        return 0
    if len(chunks) != len(embeddings):
        raise ValueError("La cantidad de chunks y embeddings no coincide.")

    collection = get_collection()

    # Limpiar versiones anteriores de los mismos archivos antes de agregar
    fuentes = {c["metadata"]["source"] for c in chunks}
    for fuente in fuentes:
        collection.delete(where={"source": fuente})

    ids = [c["chunk_id"] for c in chunks]
    documents = [c["text"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(chunks)

def query_similar(query_embedding: list[float], top_k: int = 3) -> list[dict]:
    #Busca los top-k chunks más parecidos al vector, convierte la distancia coseno en un score de similitud
    collection = get_collection()
    total = collection.count()
    if total == 0:
        return []
    n_results = max(1, min(top_k, total))
    resultados = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    chunks_recuperados = []
    ids = resultados["ids"][0]
    docs = resultados["documents"][0]
    metas = resultados["metadatas"][0]
    dists = resultados["distances"][0]

    for idx, (cid, doc, meta, dist) in enumerate(zip(ids, docs, metas, dists), start=1):
        # Con hnsw:space="cosine", distancia = 1 - similitud_coseno
        score = round(max(0.0, min(1.0, 1.0 - float(dist))), 4)
        chunks_recuperados.append({
            "rank": idx,
            "id": cid,
            "source": meta.get("source", "desconocido"),
            "title": meta.get("title", ""),
            "chunk_index": meta.get("chunk_index", 0),
            "text": doc,
            "score": score,
        })

    return chunks_recuperados

if __name__ == "__main__":
    import sys
    from app.chunk import procesar_ruta
    from app.embed import embed_texts, embed_query

    # Si se pasa "--solo-consulta", no reindexa: verifica que Chroma conservó los datos en disco
    if "--solo-consulta" not in sys.argv:
        print("1. Procesando documentos de 'data/' y generando embeddings...")
        docs, chunks = procesar_ruta("data", chunk_size=250, overlap=50)
        vectores = embed_texts([c["text"] for c in chunks])
        agregados = add_chunks(chunks, vectores)
        print(f"   Se indexaron {agregados} chunks desde {docs} documentos.")

    print(f"\nTotal de chunks persistidos en '{CHROMA_PATH}/': {count_chunks()}")

    pregunta = "¿Puedo comprar solo 2 donitas sueltas y cuánto cuesta el cuarto de cheesecake?"
    print(f"2. Consultando top-3 para: '{pregunta}'\n")
    vec_pregunta = embed_query(pregunta)
    resultados = query_similar(vec_pregunta, top_k=3)

    for r in resultados:
        print(f"[{r['rank']}] score={r['score']} | fuente={r['source']} (chunk {r['chunk_index']})")
        print(f"    {r['text'][:180]}...\n")