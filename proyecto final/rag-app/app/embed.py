import math
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
_client: genai.Client | None = None


def get_client() -> genai.Client:
    """Inicializa y reutiliza un único cliente de Google AI usando GOOGLE_API_KEY."""
    global _client
    if _client is None:
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Falta GOOGLE_API_KEY en el archivo .env. Configúrala antes de generar embeddings."
            )
        _client = genai.Client(api_key=api_key)
    return _client


def embed_text(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
    """Convierte un texto individual en un vector list[float] usando Google AI."""
    texto_limpio = text.strip()
    if not texto_limpio:
        raise ValueError("No se puede generar un embedding de un texto vacío.")

    client = get_client()
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texto_limpio,
        config=types.EmbedContentConfig(task_type=task_type),
    )
    return list(response.embeddings[0].values)


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
    batch_size: int = 50,
) -> list[list[float]]:
    """Convierte una lista de textos en vectores en lotes usando el mismo modelo."""
    if not texts:
        return []

    client = get_client()
    todos_los_vectores: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        lote = [t.strip() for t in texts[i : i + batch_size]]
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=lote,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        todos_los_vectores.extend(list(emb.values) for emb in response.embeddings)

    return todos_los_vectores


def embed_query(question: str) -> list[float]:
    """Vectoriza la pregunta del usuario con el mismo modelo de embeddings."""
    return embed_text(question, task_type="RETRIEVAL_QUERY")


def similitud_coseno(vec_a: list[float], vec_b: list[float]) -> float:
    """Calcula la similitud coseno entre dos vectores."""
    producto_punto = sum(a * b for a, b in zip(vec_a, vec_b))
    norma_a = math.sqrt(sum(a * a for a in vec_a))
    norma_b = math.sqrt(sum(b * b for b in vec_b))
    if norma_a == 0 or norma_b == 0:
        return 0.0
    return producto_punto / (norma_a * norma_b)


if __name__ == "__main__":
    # Prueba sugerida: dos frases parecidas y una ajena
    frase_1 = "¿Cuánto cuesta la rebanada de cheesecake en Chocoyogo's?"
    frase_2 = "Precio del pastel de queso por porción individual."
    frase_3 = "El mantenimiento preventivo de frenos requiere revisar las balatas."

    print(f"Generando embeddings con '{EMBEDDING_MODEL}'...")
    v1 = embed_text(frase_1)
    v2 = embed_text(frase_2)
    v3 = embed_text(frase_3)

    sim_parecidas = similitud_coseno(v1, v2)
    sim_ajena = similitud_coseno(v1, v3)

    print(f"Dimensión del vector: {len(v1)}")
    print(f"Similitud (frases parecidas): {sim_parecidas:.4f}")
    print(f"Similitud (frase ajena):      {sim_ajena:.4f}")

    assert sim_parecidas > sim_ajena, "Las frases parecidas deberían tener mayor similitud."
    print("Prueba superada: las frases parecidas quedaron más cercanas.")