import os
import re
from pathlib import Path
import httpx
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Chocoyogo's — Asistente RAG",
    page_icon="🍪",
    layout="wide",
)


def verificar_salud_api(api_url: str) -> tuple[bool, dict | str]:
    """Consulta GET /health en FastAPI para conocer el estado del servidor, API Key y ChromaDB."""
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(f"{api_url}/health")
            if resp.status_code == 200:
                return True, resp.json()
            return False, f"La API respondió con código HTTP {resp.status_code}: {resp.text}"
    except httpx.RequestError as exc:
        return False, f"No se pudo conectar con FastAPI en {api_url} ({exc})."


def buscar_imagenes_en_citas(citations: list[dict]) -> list[tuple[str, Path]]:
    """Detecta referencias tipo 'imagenes/imagen1' en los chunks citados si existen en disco."""
    encontradas = []
    vistos = set()
    for cita in citations:
        coincidencias = re.findall(r"imagenes/imagen\d+(?:\.\w+)?", cita.get("text", ""))
        for ref in coincidencias:
            if ref in vistos:
                continue
            vistos.add(ref)
            ruta = Path(ref)
            if ruta.exists():
                encontradas.append((ref, ruta))
                continue
            for ext in (".jpg", ".jpeg", ".png", ".webp"):
                candidato = Path(f"{ref}{ext}")
                if candidato.exists():
                    encontradas.append((ref, candidato))
                    break
    return encontradas
def renderizar_citas(citations: list[dict]):
    #Muestra las citas [n], origen, score de similitud y texto del chunk
    if not citations:
        st.info("No se recuperaron fragmentos de evidencia para esta consulta.")
        return

    with st.expander(f"📚 Ver citas y chunks recuperados ({len(citations)})", expanded=True):
        for cita in citations:
            col_meta, col_score = st.columns([4, 1])
            with col_meta:
                st.markdown(
                    f"**Cita `[{cita['id']}]`** — Archivo: `{cita['source']}` "
                    f"| Sección: *{cita.get('title', '')}* (`{cita['chunk_id']}`)"
                )
            with col_score:
                st.metric("Score similitud", f"{cita['score']:.4f}")

            st.caption(cita["text"])
            st.divider()


# sidebar
with st.sidebar:
    st.title("🍪 Chocoyogo's RAG")
    st.caption("Interfaz Streamlit → FastAPI → ChromaDB + Google AI")

    api_url = st.text_input("URL de FastAPI", value=API_BASE_URL)
    top_k = st.slider("Chunks a recuperar (top_k)", min_value=1, max_value=10, value=3)

    if st.button("🔃 Actualizar estado", use_container_width=True):
        st.rerun()
    st.divider()
    api_activa, info_salud = verificar_salud_api(api_url)
    if not api_activa:
        st.error("**Estado: API caída**")
        st.caption(info_salud)
        st.code("uvicorn app.main:app --reload --port 8000", language="powershell")
    else:
        st.success("**Estado: FastAPI en línea**")
        clave_ok = info_salud.get("google_api_key_loaded", False)
        total_chunks = info_salud.get("indexed_chunks", 0)

        if not clave_ok:
            st.error("**Clave ausente:** `GOOGLE_API_KEY` no está cargada en `.env`.")
        else:
            st.info("🔑 `GOOGLE_API_KEY` configurada")

        if total_chunks == 0:
            st.warning("**Corpus vacío:** 0 chunks indexados en ChromaDB.")
        else:
            st.metric("Chunks en ChromaDB", total_chunks)
# encabezado principal
st.header("Asistente Virtual de Chocoyogo's")
st.write(
    "Consulta precios, disponibilidad, ingredientes y políticas del menú, "
    "o administra los documentos de la base de conocimiento."
)
if not api_activa:
    st.error(
        "⚠️ **La API de FastAPI no está disponible.** Asegúrate de iniciarla en otra terminal con "
        "`uvicorn app.main:app --reload --port 8000` antes de consultar o subir documentos."
    )
elif not info_salud.get("google_api_key_loaded", False):
    st.error(
        "⚠️ **Falta la clave de Google AI (`GOOGLE_API_KEY`).** Agrégala en el archivo `.env` "
        "en la raíz del proyecto y reinicia FastAPI."
    )
elif info_salud.get("indexed_chunks", 0) == 0:
    st.warning(
        "⚠️ **El corpus está vacío.** Ve a la pestaña **📂 Cargar Documentos** para indexar "
        "la carpeta `data/` o subir tus archivos `.md`, `.txt` o `.pdf`."
    )

tab_chat, tab_ingest = st.tabs(["💬 Consultar Catálogo (Chat)", "📂 Cargar Documentos (/ingest)"])
# pestania 1: caht y consulta de rag (/query)
with tab_chat:
    if "mensajes" not in st.session_state:
        st.session_state.mensajes = []

    col_hist, col_clear = st.columns([5, 1])
    with col_clear:
        if st.button("🗑️ Limpiar chat", use_container_width=True):
            st.session_state.mensajes = []
            st.rerun()
    #historial previo de la sesión
    for msg in st.session_state.mensajes:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                if msg.get("abstained"):
                    st.warning(f"**Abstención por falta de evidencia:** {msg['content']}")
                else:
                    st.markdown(msg["content"])
                renderizar_citas(msg.get("citations", []))
            else:
                st.markdown(msg["content"])
    # formulario explicito para validar preguntas en blanco y enviar con enter
    with st.form("form_pregunta", clear_on_submit=True):
        pregunta_usuario = st.text_input(
            "Escribe tu pregunta sobre Chocoyogo's:",
            placeholder="Ej. ¿Cuánto cuesta el cuarto de cheesecake y qué alérgenos tiene?",
        )
        enviar = st.form_submit_button("Enviar pregunta", type="primary")

    if enviar:
        if not pregunta_usuario or not pregunta_usuario.strip():
            st.warning("⚠️ **Pregunta en blanco:** Escribe una consulta antes de enviar.")
        elif not api_activa:
            st.error("❌ No se puede enviar la pregunta porque la API de FastAPI está caída.")
        else:
            pregunta_limpia = pregunta_usuario.strip()
            st.session_state.mensajes.append({"role": "user", "content": pregunta_limpia})

            with st.chat_message("user"):
                st.markdown(pregunta_limpia)

            with st.chat_message("assistant"):
                with st.spinner("Buscando evidencia en ChromaDB y consultando a Gemini..."):
                    try:
                        with httpx.Client(timeout=30.0) as client:
                            resp = client.post(
                                f"{api_url}/query",
                                json={"question": pregunta_limpia, "top_k": top_k},
                            )

                        if resp.status_code != 200:
                            st.error(f"Error de la API ({resp.status_code}): {resp.text}")
                        else:
                            data = resp.json()
                            answer = data.get("answer", "")
                            citations = data.get("citations", [])
                            abstained = data.get("abstained", False)

                            if abstained:
                                st.warning(f"**Abstención por falta de evidencia:** {answer}")
                            else:
                                st.markdown(answer)
                                imgs = buscar_imagenes_en_citas(citations)
                                if imgs:
                                    cols_img = st.columns(min(len(imgs), 3))
                                    for idx_img, (nombre_ref, ruta_img) in enumerate(imgs):
                                        with cols_img[idx_img % 3]:
                                            st.image(
                                                str(ruta_img),
                                                caption=nombre_ref,
                                                width=180,
                                            )

                            renderizar_citas(citations)

                            st.session_state.mensajes.append({
                                "role": "assistant",
                                "content": answer,
                                "citations": citations,
                                "abstained": abstained,
                            })
                    except httpx.RequestError as exc:
                        st.error(f"❌ Error de conexión con FastAPI: {exc}")

#carga de documentos e indexación en ChromaDB
with tab_ingest:
    st.subheader("Indexar documentos en ChromaDB")
    st.write(
        "Los archivos se envían a `POST /ingest`, donde FastAPI los divide en chunks, "
        "calcula sus embeddings con Google AI y los persiste en disco."
    )
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        chunk_size = st.number_input("Tamaño de chunk (palabras)", min_value=50, max_value=1000, value=250, step=25)
    with col_c2:
        overlap = st.number_input("Solape / Overlap (palabras)", min_value=0, max_value=500, value=50, step=10)

    st.markdown("#### Opción A: Subir archivos (.txt, .md, .pdf)")
    archivos_subidos = st.file_uploader(
        "Selecciona uno o más documentos",
        type=["txt", "md", "pdf"],
        accept_multiple_files=True,
    )

    if st.button("📤 Subir e indexar archivos seleccionados", type="primary"):
        if not api_activa:
            st.error("❌ No se puede indexar porque la API de FastAPI está caída.")
        elif not archivos_subidos:
            st.warning("⚠️ Selecciona al menos un archivo `.txt`, `.md` o `.pdf` antes de indexar.")
        elif overlap >= chunk_size:
            st.error("⚠️ El solape (`overlap`) debe ser menor que el tamaño de chunk (`chunk_size`).")
        else:
            with st.spinner("Enviando archivos a FastAPI y generando embeddings..."):
                try:
                    files_payload = [
                        ("files", (f.name, f.getvalue(), f.type or "application/octet-stream"))
                        for f in archivos_subidos
                    ]
                    form_data = {
                        "chunk_size": str(int(chunk_size)),
                        "overlap": str(int(overlap)),
                    }
                    with httpx.Client(timeout=60.0) as client:
                        resp = client.post(
                            f"{api_url}/ingest",
                            files=files_payload,
                            data=form_data,
                        )

                    if resp.status_code == 200:
                        res = resp.json()
                        st.success(
                            f"✅ Indexación completada: **{res['documents_indexed']} documento(s)** "
                            f"y **{res['chunks_indexed']} chunks** procesados "
                            f"(Total en índice: {res['total_chunks_in_index']})."
                        )
                    else:
                        st.error(f"❌ Error al indexar ({resp.status_code}): {resp.text}")
                except httpx.RequestError as exc:
                    st.error(f"❌ Error de red al conectar con FastAPI: {exc}")

    st.divider()
    st.markdown("#### Opción B: Indexar carpeta del corpus (`data/`)")
    ruta_carpeta = st.text_input("Ruta de carpeta local en el servidor", value="data")

    if st.button("📁 Indexar carpeta local"):
        if not api_activa:
            st.error("❌ No se puede indexar porque la API de FastAPI está caída.")
        elif not ruta_carpeta.strip():
            st.warning("⚠️ Escribe una ruta de carpeta válida.")
        elif overlap >= chunk_size:
            st.error("⚠️ El solape (`overlap`) debe ser menor que el tamaño de chunk (`chunk_size`).")
        else:
            with st.spinner(f"Indexando carpeta '{ruta_carpeta}' vía FastAPI..."):
                try:
                    with httpx.Client(timeout=60.0) as client:
                        resp = client.post(
                            f"{api_url}/ingest",
                            data={
                                "directory_path": ruta_carpeta.strip(),
                                "chunk_size": str(int(chunk_size)),
                                "overlap": str(int(overlap)),
                            },
                        )

                    if resp.status_code == 200:
                        res = resp.json()
                        st.success(
                            f"✅ Carpeta indexada: **{res['documents_indexed']} documento(s)** "
                            f"y **{res['chunks_indexed']} chunks** guardados "
                            f"(Total en índice: {res['total_chunks_in_index']})."
                        )
                    else:
                        st.error(f"❌ Error al indexar ({resp.status_code}): {resp.text}")
                except httpx.RequestError as exc:
                    st.error(f"❌ Error de red al conectar con FastAPI: {exc}")