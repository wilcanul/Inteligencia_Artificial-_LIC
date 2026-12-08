import json
import re
from pathlib import Path
import pandas as pd
ARCHIVO_EXCEL = "Catalogo_RAG_Chocoyogos (1).xlsx"
CARPETA_IMAGENES = "imagenesproyecto"         
EXTENSION_DEFECTO = ".jpg"             # Extensión si el archivo aún no existe
ARCHIVO_JSON_SALIDA = "catalogo_chocoyogos.json"


def resolver_ruta_imagen(valor_celda, indice_fila: int, carpeta: str) -> str:
# Toma el nombre en Excel  y busca su extensión realm dentro de la carpeta de imagenes del proyecto
    if pd.notna(valor_celda) and str(valor_celda).strip():
        nombre_base = str(valor_celda).strip()
    else:
        nombre_base = f"imagen{indice_fila}"

    ruta_carpeta = Path(carpeta)
    ruta_directa = ruta_carpeta / nombre_base
    # si incluye devuelve tal cual
    if ruta_directa.suffix:
        return ruta_directa.as_posix()
    #busca automaticamente la extension dentro de la carpeta
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidato = ruta_carpeta / f"{nombre_base}{ext}"
        if candidato.exists():
            return candidato.as_posix()

    # Si no se encontro usar la extensión por defecto
    return (ruta_carpeta / f"{nombre_base}{EXTENSION_DEFECTO}").as_posix()
def extraer_stock(texto_disponibilidad: str) -> int:
    #Extrae el número entero de cadenas
    coincidencia = re.search(r"(\d+)", str(texto_disponibilidad))
    return int(coincidencia.group(1)) if coincidencia else 0


def convertir_excel_a_json():
    #leer hoja de productos
    df_prod = pd.read_excel(ARCHIVO_EXCEL, sheet_name="Catalogo_Productos", header=3)
    df_prod = df_prod[
        df_prod["ID_Producto"].notna()
        & df_prod["ID_Producto"].astype(str).str.startswith("CHOCO-")
    ].reset_index(drop=True)
    #detecta nombre
    col_imagen = (
        "Imágen de producto"
        if "Imágen de producto" in df_prod.columns
        else "Imagen de producto"
    )
    productos = []
    for idx, fila in df_prod.iterrows():
        disp_raw = str(fila["Disponibilidad"]).strip()
        ruta_img = resolver_ruta_imagen(fila.get(col_imagen), idx + 1, CARPETA_IMAGENES)

        productos.append({
            "id": str(fila["ID_Producto"]).strip(),
            "nombre": str(fila["Nombre_Producto"]).strip(),
            "categoria": str(fila["Categoria"]).strip(),
            "presentacion": str(fila["Presentacion_Venta"]).strip(),
            "piezas_por_venta": int(fila["Piezas_Por_Venta"]),
            "precio_venta": float(fila["Precio_Venta"]),
            "precio_por_pieza_ref": float(fila["Precio_Por_Pieza_Ref"]),
            "venta_individual": str(fila["Venta_Individual"]).strip().lower() == "sí",
            "disponibilidad_texto": disp_raw,
            "stock_disponible": extraer_stock(disp_raw),
            "descripcion": str(fila["Descripcion_Producto"]).strip(),
            "ingredientes_alergenos": str(fila["Ingredientes_Alergenos"]).strip(),
            "reglas_venta": str(fila["Reglas_Venta_Chatbot"]).strip(),
            "imagen": ruta_img,
            "texto_rag": str(fila["Texto_Consolidado_RAG"]).strip(),
        })

    #lee hoja de información del negocio y FAQs
    df_info = pd.read_excel(ARCHIVO_EXCEL, sheet_name="Info_Negocio_RAG", header=3)
    df_info = df_info[
        df_info["ID_Info"].notna()
        & df_info["ID_Info"].astype(str).str.startswith("INFO-")
    ]

    info_negocio = []
    pendientes = 0
    for _, fila in df_info.iterrows():
        respuesta = str(fila["Respuesta_Oficial_Negocio"]).strip()
        if "[Completar:" in respuesta:
            pendientes += 1
            continue

        info_negocio.append({
            "id": str(fila["ID_Info"]).strip(),
            "tema": str(fila["Tema"]).strip(),
            "pregunta": str(fila["Pregunta_Frecuente_Cliente"]).strip(),
            "respuesta": respuesta,
            "texto_rag": str(fila["Texto_Consolidado_RAG"]).strip(),
        })
    #construir estructura final y guardar en JSON
    estructura_final = {
        "negocio": "Chocoyogo's",
        "moneda": "MXN",
        "total_productos": len(productos),
        "productos": productos,
        "info_negocio": info_negocio,
    }
    with open(ARCHIVO_JSON_SALIDA, "w", encoding="utf-8") as f:
        json.dump(estructura_final, f, ensure_ascii=False, indent=2)
    print(f"JSON generado correctamente en '{ARCHIVO_JSON_SALIDA}'.")
    print(f"- Productos exportados: {len(productos)}")
    print(f"- Reglas/FAQs activas: {len(info_negocio)}")
    if pendientes:
        print(f"- Aviso: Se omitieron {pendientes} filas de 'Info_Negocio_RAG' con '[Completar:...]'.")


if __name__ == "__main__":
    convertir_excel_a_json()