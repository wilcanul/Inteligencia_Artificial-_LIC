import os
from dotenv import load_dotenv
from google.genai import types
from app.embed import get_client
load_dotenv()
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gemini-3.5-flash-lite")
MIN_SIMILARITY_SCORE = float(os.getenv("MIN_SIMILARITY_SCORE", "0.45"))

SYSTEM_INSTRUCTION = """Eres el asistente oficial de atención al cliente de Chocoyogo's, un negocio de repostería artesanal y snacks.

REGLAS ESTRICTAS DE RESPUESTA:
1. Responde ÚNICAMENTE utilizando la información contenida en los FRAGMENTOS DE EVIDENCIA proporcionados.
2. Escribe siempre en español claro, amable y profesional.
3. Cita obligatoriamente tus fuentes usando el número entre corchetes correspondiente al fragmento, por ejemplo: [1] o [1][2].
4. PROHIBIDO inventar productos, sabores, bebidas, precios, descuentos, horarios o políticas que no aparezcan explícitamente en los fragmentos.
5. Si los fragmentos NO contienen evidencia suficiente para responder la pregunta (por ejemplo, si preguntan por un producto fuera del menú o un tema ajeno al negocio), responde ÚNICAMENTE comenzando con la palabra exacta:
ABSTENERSE: No tengo evidencia suficiente en los documentos de Chocoyogo's para responder esa consulta.
"""


def generar_respuesta_rag(question: str, chunks: list[dict]) -> dict:
    """
    Genera una respuesta anclada en los chunks recuperados usando Gemini.
    Retorna {"answer": str, "citations": list[dict], "abstained": bool}.
    """
    if not chunks:
        return {
            "answer": "No tengo evidencia suficiente porque aún no hay documentos indexados en la base de conocimiento.",
            "citations": [],
            "abstained": True,
        }

    mejor_score = max(c["score"] for c in chunks)
    if mejor_score < MIN_SIMILARITY_SCORE:
        return {
            "answer": (
                "No tengo evidencia suficiente en los documentos de Chocoyogo's para responder esa pregunta "
                f"(similitud máxima {mejor_score:.2f} por debajo del umbral {MIN_SIMILARITY_SCORE:.2f})."
            ),
            "citations": [],
            "abstained": True,
        }

    citations = []
    bloques_contexto = []
    for idx, chunk in enumerate(chunks, start=1):
        citations.append({
            "id": idx,
            "chunk_id": chunk["id"],
            "source": chunk["source"],
            "title": chunk.get("title", chunk["source"]),
            "text": chunk["text"],
            "score": chunk["score"],
        })
        bloques_contexto.append(
            f"[{idx}] (Archivo: {chunk['source']} | Similitud: {chunk['score']:.4f})\n{chunk['text']}"
        )

    contexto_unido = "\n\n---\n\n".join(bloques_contexto)
    prompt_usuario = (
        f"FRAGMENTOS DE EVIDENCIA:\n{contexto_unido}\n\n"
        f"PREGUNTA DEL CLIENTE:\n{question.strip()}\n\n"
        "Recuerda: responde en español usando solo la evidencia anterior e incluye las citas [n]."
    )

    # 3. Llamada a Gemini
    client = get_client()
    response = client.models.generate_content(
        model=GENERATION_MODEL,
        contents=prompt_usuario,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.1,
        ),
    )
    texto_respuesta = (response.text or "").strip()

    # 4. Verificar si el modelo determinó falta de evidencia
    if texto_respuesta.upper().startswith("ABSTENERSE:"):
        mensaje_limpio = texto_respuesta.split(":", 1)[1].strip()
        if not mensaje_limpio:
            mensaje_limpio = "No tengo evidencia suficiente en los documentos de Chocoyogo's para responder esa consulta."
        return {
            "answer": mensaje_limpio,
            "citations": citations,
            "abstained": True,
        }

    return {
        "answer": texto_respuesta,
        "citations": citations,
        "abstained": False,
    }