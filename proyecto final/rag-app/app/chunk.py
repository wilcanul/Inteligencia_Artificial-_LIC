import re
from pathlib import Path
from pypdf import PdfReader


def extraer_texto_archivo(ruta: Path) -> str:
    """Extrae texto plano desde archivos .txt, .md o .pdf."""
    extension = ruta.suffix.lower()

    if extension in {".txt", ".md"}:
        return ruta.read_text(encoding="utf-8", errors="ignore")

    if extension == ".pdf":
        lector = PdfReader(str(ruta))
        paginas = [pag.extract_text() or "" for pag in lector.pages]
        return "\n".join(paginas)

    raise ValueError(f"Formato no soportado: {extension}. Usa .txt, .md o .pdf")


def extraer_titulo(texto: str, nombre_archivo: str) -> str:
    """Obtiene el primer encabezado Markdown (# Título) o usa el nombre del archivo."""
    for linea in texto.splitlines():
        linea_limpia = linea.strip()
        if linea_limpia.startswith("# "):
            return linea_limpia.lstrip("# ").strip()
    return nombre_archivo


def limpiar_espacios(texto: str) -> str:
    """Normaliza saltos de línea y espacios múltiples manteniendo párrafos legibles."""
    texto = re.sub(r"\r\n?", "\n", texto)
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def dividir_en_chunks(
    texto: str,
    source: str,
    title: str = "",
    chunk_size: int = 250,
    overlap: int = 50,
) -> list[dict]:
    """
    Divide un texto en fragmentos de `chunk_size` palabras con `overlap` palabras de solape.
    Retorna una lista de diccionarios con texto y metadatos compatibles con ChromaDB.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size debe ser mayor que 0.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap debe ser >= 0 y estrictamente menor que chunk_size.")

    texto_limpio = limpiar_espacios(texto)
    palabras = texto_limpio.split()

    if not palabras:
        return []

    chunks = []
    paso = chunk_size - overlap
    indice = 0

    for inicio in range(0, len(palabras), paso):
        segmento = palabras[inicio : inicio + chunk_size]
        fragmento_texto = " ".join(segmento).strip()
        if not fragmento_texto:
            continue

        chunks.append({
            "chunk_id": f"{source}::chunk_{indice}",
            "text": fragmento_texto,
            "metadata": {
                "source": source,
                "title": title or source,
                "chunk_index": indice,
                "word_count": len(segmento),
            },
        })
        indice += 1

        # Si ya llegamos al final del documento, detener el ciclo
        if inicio + chunk_size >= len(palabras):
            break

    return chunks


def procesar_ruta(
    ruta_objetivo: str | Path,
    chunk_size: int = 250,
    overlap: int = 50,
) -> tuple[int, list[dict]]:
    """
    Procesa un archivo individual o todos los archivos soportados dentro de una carpeta.
    Retorna (cantidad_documentos, lista_total_chunks).
    """
    ruta = Path(ruta_objetivo)
    if not ruta.exists():
        raise FileNotFoundError(f"No existe la ruta: {ruta}")

    archivos = (
        [ruta]
        if ruta.is_file()
        else sorted(
            f for f in ruta.iterdir()
            if f.is_file() and f.suffix.lower() in {".txt", ".md", ".pdf"}
        )
    )

    todos_los_chunks = []
    docs_procesados = 0

    for archivo in archivos:
        texto = extraer_texto_archivo(archivo)
        titulo = extraer_titulo(texto, archivo.name)
        chunks_doc = dividir_en_chunks(
            texto=texto,
            source=archivo.name,
            title=titulo,
            chunk_size=chunk_size,
            overlap=overlap,
        )
        if chunks_doc:
            docs_procesados += 1
            todos_los_chunks.extend(chunks_doc)

    return docs_procesados, todos_los_chunks


if __name__ == "__main__":
    # Prueba rápida desde terminal: python -m app.chunk
    docs, chunks = procesar_ruta("data", chunk_size=250, overlap=50)
    print(f"Documentos procesados: {docs}")
    print(f"Total de chunks generados: {len(chunks)}")
    if chunks:
        print("\nEjemplo del primer chunk:")
        print("ID:", chunks[0]["chunk_id"])
        print("Metadatos:", chunks[0]["metadata"])
        print("Texto (primeros 220 caracteres):", chunks[0]["text"][:220] + "...")