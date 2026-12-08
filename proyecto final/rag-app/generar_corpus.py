import os
from pathlib import Path
import pandas as pd

ARCHIVO_EXCEL = "Catalogo_RAG_Chocoyogos (1).xlsx"
CARPETA_DATA = Path("data")
CARPETA_IMAGENES = "imagenes"

def cargar_datos_excel():
    df_prod = pd.read_excel(ARCHIVO_EXCEL, sheet_name="Catalogo_Productos", header=3)
    df_prod = df_prod[
        df_prod["ID_Producto"].notna()
        & df_prod["ID_Producto"].astype(str).str.startswith("CHOCO-")
    ].reset_index(drop=True)

    productos = {}
    for idx, fila in df_prod.iterrows():
        pid = str(fila["ID_Producto"]).strip()
        col_img = (
            "Imágen de producto"
            if "Imágen de producto" in df_prod.columns
            else "Imagen de producto"
        )
        img_nombre = (
            str(fila[col_img]).strip()
            if pd.notna(fila.get(col_img)) and str(fila[col_img]).strip()
            else f"imagen{idx + 1}"
        )
        productos[pid] = {
            "id": pid,
            "nombre": str(fila["Nombre_Producto"]).strip(),
            "categoria": str(fila["Categoria"]).strip(),
            "presentacion": str(fila["Presentacion_Venta"]).strip(),
            "piezas": int(fila["Piezas_Por_Venta"]),
            "precio": float(fila["Precio_Venta"]),
            "precio_ref": float(fila["Precio_Por_Pieza_Ref"]),
            "venta_indiv": str(fila["Venta_Individual"]).strip(),
            "descripcion": str(fila["Descripcion_Producto"]).strip(),
            "alergenos": str(fila["Ingredientes_Alergenos"]).strip(),
            "reglas": str(fila["Reglas_Venta_Chatbot"]).strip(),
            "disponibilidad": str(fila["Disponibilidad"]).strip(),
            "imagen": f"{CARPETA_IMAGENES}/{img_nombre}",
        }
    return productos


def ficha_producto(p: dict) -> str:
    return (
        f"### {p['nombre']} ({p['id']})\n"
        f"- **Categoría:** {p['categoria']}\n"
        f"- **Presentación de venta:** {p['presentacion']} ({p['piezas']} pieza(s) por unidad de venta)\n"
        f"- **Precio oficial:** ${p['precio']:.2f} MXN (Precio de referencia por pieza: ${p['precio_ref']:.2f} MXN)\n"
        f"- **¿Se vende por pieza individual?:** {p['venta_indiv']}\n"
        f"- **Inventario actual:** {p['disponibilidad']}\n"
        f"- **Referencia visual:** `{p['imagen']}`\n"
        f"- **Descripción sensorial:** {p['descripcion']}\n"
        f"- **Ingredientes y alérgenos:** {p['alergenos']}\n"
        f"- **Regla operativa de venta:** {p['reglas']}\n"
    )


def construir_corpus():
    CARPETA_DATA.mkdir(parents=True, exist_ok=True)
    p = cargar_datos_excel()

    documentos = {
        "01_catalogo_panaderia_y_muffins.md": f"""# Catálogo Oficial Chocoyogo's: Línea de Panadería Dulce y Muffins

Chocoyogo's es un emprendimiento artesanal especializado en repostería casera horneada diariamente en lotes pequeños para garantizar frescura, textura esponjosa y sabor auténtico. Dentro de nuestro menú dulce, las líneas de **Panadería y Muffins** y **Panadería Dulce** representan los productos más solicitados para desayunos, meriendas escolares, acompañamiento de café y antojos vespertinos.

A diferencia de la panadería industrial ultraprocesada, cada pieza de Chocoyogo's se prepara con ingredientes seleccionados, control de temperatura en horneado y porciones estandarizadas. A continuación se detallan las fichas técnicas, precios, reglas de venta e inventario de cada producto de esta sección.

{ficha_producto(p['CHOCO-001'])}
#### Notas de servicio para Muffin de Chocolate
El muffin de chocolate destaca por su miga húmeda y aroma profundo a cacao. Se recomienda servir ligeramente tibio (10 segundos en microondas) si el cliente busca una textura recién salida del horno. Es compatible con bebidas calientes como café americano, capuchino o leche fría. No requiere refrigeración inmediata durante el primer día, siempre que se mantenga en su empaque cerrado lejos de fuentes de calor directo.

{ficha_producto(p['CHOCO-002'])}
#### Notas de servicio para Muffin de Vainilla con Chispas de Chocolate
Esta variante ofrece un perfil más suave y aromático gracias al extracto de vainilla natural combinado con chispas de chocolate semiamargo distribuidas uniformemente en la masa para evitar que se concentren únicamente en el fondo del capacillo. Es una alternativa muy popular entre clientes que prefieren un dulzor equilibrado sin llegar a la intensidad de un pan completamente de cacao.

{ficha_producto(p['CHOCO-005'])}
#### Importante sobre la política de empaque de las Donitas
En Chocoyogo's las mini donitas con azúcar y canela **jamás se comercializan por pieza suelta**. La unidad mínima y única de venta es el paquete cerrado de 5 piezas por $10.00 MXN, lo que equivale a un costo de referencia de $2.00 MXN por donita. Esta regla responde tanto a la conservación del recubrimiento de azúcar y canela como a la logística de empaque higiénico. Si un cliente solicita 1, 2 o 3 donitas sueltas, el asistente debe informarle con amabilidad que únicamente se venden en paquetes de 5 piezas.

{ficha_producto(p['CHOCO-008'])}
#### Notas de servicio para Panecitos Rellenos de Queso Crema
Los panecitos rellenos de queso crema combinan una corteza dorada y suave con un interior cremoso ligeramente dulce. Gracias a su relleno lácteo, se recomienda mantenerlos en un lugar fresco y consumirlos preferentemente el mismo día de compra o conservarlos en refrigeración si se guardan para el día siguiente.
""",

        "02_catalogo_galletas_brownies_y_pasteleria_fria.md": f"""# Catálogo Oficial Chocoyogo's: Galletas, Brownies y Pastelería Fría

Además de la panadería tradicional, Chocoyogo's cuenta con dos líneas de alto valor gastronómico: **Galletas y Brownies** (repostería densa y chocolatosa de textura artesanal) y **Pastelería Fría** (cheesecake clásico refrigerado disponible tanto en porción individual como en formato familiar para compartir).

Conocer la diferencia entre las presentaciones disponibles en esta sección es fundamental para orientar correctamente al cliente, especialmente en el caso del cheesecake, donde existen dos códigos de producto distintos según el tamaño deseado.

{ficha_producto(p['CHOCO-003'])}
#### Perfil de textura de la Galleta con Chispas de Chocolate
Nuestra galleta sigue la receta clásica casera: bordes ligeramente dorados y crujientes con un centro suave y masticable repleto de chispas de chocolate. Su precio accesible de $10.00 MXN por pieza individual la convierte en el complemento ideal para sumar a cualquier pedido principal sin elevar demasiado el ticket total.

{ficha_producto(p['CHOCO-004'])}
#### Perfil de textura del Brownie Artesanal
El brownie de Chocoyogo's tiene una estructura densa, húmeda y rica en cacao, coronada por una fina capa superior ligeramente crujiente. Por su concentración de chocolate y mantequilla, una sola pieza de $25.00 MXN resulta muy satisfactoria como postre después de la comida o como obsequio individual.

{ficha_producto(p['CHOCO-006'])}
{ficha_producto(p['CHOCO-007'])}
#### Comparativa entre Rebanada de Cheesecake y Cuarto (1/4) de Pastel
Para evitar confusiones al cotizar cheesecake en Chocoyogo's, se deben considerar las siguientes equivalencias comerciales:
1. **Rebanada individual (`CHOCO-006`):** Cuesta **$30.00 MXN** y está pensada para consumo inmediato de una sola persona. Incluye base de galleta crujiente y relleno cremoso de queso crema.
2. **Cuarto de pastel completo (`CHOCO-007`):** Cuesta **$80.00 MXN** y rinde aproximadamente lo equivalente a 3 rebanadas generosas, ofreciendo un ahorro directo de $10.00 MXN respecto a comprar tres rebanadas por separado. Es la opción recomendada cuando el cliente menciona reuniones familiares, cumpleaños pequeños o deseos de guardar postre para varios días.
3. **Cadena de frío:** Ambos formatos pertenecen a la categoría de Pastelería Fría, por lo que deben mantenerse en refrigeración entre 2 °C y 6 °C hasta el momento de su consumo.
""",

        "03_menu_salado_y_combos_sugeridos.md": f"""# Menú Salado y Guía de Paquetes Sugeridos — Chocoyogo's

Aunque el corazón de Chocoyogo's es la repostería dulce, el catálogo integra una opción salada diseñada para clientes que buscan una comida completa antes del postre o prefieren sabores salados y horneados. Asimismo, este documento establece combinaciones sugeridas utilizando exclusivamente productos activos del menú oficial para facilitar cotizaciones rápidas.

{ficha_producto(p['CHOCO-009'])}
#### Características de la Rebanada de Pizza
La rebanada de pizza de Chocoyogo's se prepara con masa horneada de textura firme pero esponjosa, salsa de tomate condimentada con especias aromáticas y una cobertura generosa de queso mozzarella fundido. Con un precio de $40.00 MXN por rebanada individual, es el artículo de mayor valor unitario dentro de las porciones individuales y funciona perfectamente como plato fuerte antes de elegir un muffin, galleta o brownie.

#### Combinaciones y Paquetes Sugeridos (Cotización por Suma de Productos)
Chocoyogo's no aplica descuentos ocultos ni inventa productos fuera de catálogo; sin embargo, el asistente puede sugerir armados prácticos sumando los precios oficiales vigentes:

1. **Combo Antojo Individual ($30.00 MXN):**
   - 1 Galleta con chispas de chocolate ($10.00 MXN) + 1 Muffin de chocolate o vainilla ($20.00 MXN).
   - Ideal para una persona que busca variedad de texturas a bajo presupuesto.

2. **Combo Comida Completa Salado + Dulce ($55.00 MXN o $65.00 MXN):**
   - Opción A ($55.00 MXN): 1 Rebanada de pizza ($40.00 MXN) + 1 Panecito relleno de queso crema ($15.00 MXN).
   - Opción B ($65.00 MXN): 1 Rebanada de pizza ($40.00 MXN) + 1 Brownie ($25.00 MXN).

3. **Combo Café para Compartir entre Dos Personas ($50.00 MXN):**
   - 1 Paquete de 5 donitas con azúcar y canela ($10.00 MXN) + 2 Muffins de chocolate o vainilla ($40.00 MXN en total, $20.00 c/u).
   - Excelente opción para acompañar dos tazas de café por la tarde.

4. **Paquete Reunión Familiar ($130.00 MXN):**
   - 1 Cuarto (1/4) de cheesecake completo ($80.00 MXN) + 2 Paquetes de 5 donitas con azúcar y canela ($20.00 MXN en total) + 3 Galletas con chispas de chocolate ($30.00 MXN en total).
   - Rinde cómodamente para 4 a 6 personas combinando pastelería fría y panadería dulce.
""",

        "04_guia_alergenos_ingredientes_y_conservacion.md": """# Guía Técnica de Ingredientes, Alérgenos y Conservación — Chocoyogo's

La seguridad alimentaria y la transparencia sobre ingredientes son prioridades en Chocoyogo's. Todos nuestros productos se elaboran en una cocina artesanal donde se manipulan ingredientes alergénicos comunes; por ello, el chatbot debe informar con precisión qué contiene cada producto cuando un cliente consulte por restricciones alimentarias.

## 1. Matriz de Alérgenos Principales en el Catálogo

### Trigo y Gluten
Todos los productos actuales del catálogo (`CHOCO-001` a `CHOCO-009`) contienen **harina de trigo (gluten)**, ya sea en la masa horneada (muffins, galletas, brownies, donitas, panecitos, masa de pizza) o en la base de galleta molida del cheesecake. Actualmente Chocoyogo's **no cuenta** con productos certificados libres de gluten (gluten-free) ni aptos para personas con enfermedad celíaca.

### Lácteos y Derivados
La totalidad del catálogo actual incluye ingredientes lácteos:
- **Mantequilla:** Presente en galletas con chispas de chocolate, brownies y base de cheesecake.
- **Queso crema:** Ingrediente principal en los panecitos rellenos de queso crema (`CHOCO-008`) y en ambas presentaciones de cheesecake (`CHOCO-006` y `CHOCO-007`).
- **Queso mozzarella:** Presente en las rebanadas de pizza (`CHOCO-009`).
- **Leche / sólidos lácteos:** Presentes en muffins, donitas y chocolates utilizados en repostería.
Por lo tanto, Chocoyogo's **no maneja actualmente productos veganos ni libres de lactosa**.

### Huevo
Todos los postres dulces del catálogo (muffins de chocolate, muffins de vainilla, galletas, brownies, donitas, cheesecake y panecitos rellenos) utilizan **huevo** como agente estructural y de emulsión.

### Cacao y Chocolate
Contienen cacao o chocolate directo: Muffin de chocolate (`CHOCO-001`), Muffin de vainilla con chispas de chocolate (`CHOCO-002`), Galletas con chispas de chocolate (`CHOCO-003`) y Brownies (`CHOCO-004`). Los productos dulces sin chocolate son las Donitas con azúcar y canela (`CHOCO-005`), el Cheesecake (`CHOCO-006` y `CHOCO-007`) y los Panecitos rellenos de queso crema (`CHOCO-008`).

## 2. Guía de Conservación y Vida Útil

Para disfrutar cada producto en su punto óptimo de frescura, se recomienda seguir estas indicaciones:
- **Cheesecake (rebanada y 1/4 de pastel):** Mantener siempre en refrigeración (2 °C a 6 °C) dentro de un recipiente hermético para evitar que absorba olores de otros alimentos. Vida útil recomendada: hasta 3 a 4 días refrigerado. No congelar si ya está porcionado.
- **Panecitos rellenos de queso crema:** Conservar en lugar fresco y seco si se consumen dentro de las primeras 12 horas; pasado ese tiempo, guardar en refrigeración hasta por 2 días y entibiar brevemente antes de comer.
- **Muffins, brownies, galletas y donitas:** Conservar a temperatura ambiente en recipiente cerrado o bolsa hermética, lejos de la luz solar directa. Vida útil óptima: 2 a 3 días para muffins y donitas; hasta 4 días para galletas y brownies.
- **Rebanadas de pizza:** Consumir caliente el mismo día. Si se refrigera, puede recalentarse en sartén tapado a fuego bajo o en horno eléctrico durante 4 a 5 minutos para recuperar lo crujiente de la base y fundir nuevamente el queso.
""",

        "05_politicas_pedidos_entregas_y_pagos.md": """# Políticas Operativas: Pedidos, Entregas, Pagos y Disponibilidad — Chocoyogo's

Este documento regula la relación comercial entre Chocoyogo's y sus clientes para garantizar claridad en tiempos de entrega, apartados, métodos de pago y validación de inventario antes de confirmar cualquier orden.

## 1. Control de Inventario y Disponibilidad Diaria
Cada producto en el catálogo de Chocoyogo's cuenta con un inventario diario limitado que se actualiza en la base de datos del negocio:
- Muffin de chocolate: 12 piezas disponibles.
- Muffin de vainilla con chispas de chocolate: 12 piezas disponibles.
- Galletas con chispas de chocolate: 24 piezas disponibles.
- Brownies: 20 piezas disponibles.
- Donitas con azúcar y canela: 20 paquetes disponibles (cada paquete contiene 5 piezas).
- Cheesecake en rebanada individual: 12 rebanadas disponibles.
- Cheesecake en cuarto de pastel (1/4): 4 cuartos disponibles.
- Panecitos rellenos de queso crema: 40 piezas disponibles.
- Rebanadas de pizza: 12 rebanadas disponibles.

Cuando un cliente solicite una cantidad específica, el sistema debe verificar que no exceda la disponibilidad registrada. Si un cliente pide más unidades de las disponibles en el momento, se le debe informar el límite actual en existencia y ofrecerle la alternativa de agendar un pedido anticipado.

## 2. Reglas de Venta y Cantidades Mínimas
- **Productos de venta individual:** Muffins, galletas, brownies, rebanadas de cheesecake, cuartos de cheesecake, panecitos rellenos de queso crema y rebanadas de pizza pueden adquirirse desde 1 unidad.
- **Excepción estricta — Donitas con azúcar y canela:** No existe venta individual por pieza. Toda orden de donitas debe expresarse en múltiplos de paquetes de 5 piezas ($10.00 MXN por paquete). Por ejemplo, si un cliente pide 10 donitas, corresponde a 2 paquetes por $20.00 MXN.

## 3. Pedidos Sobre Pedido y Anticipación
- Para compras inmediatas sujetas al stock del día, los pedidos se confirman al momento.
- Para pedidos especiales, eventos, compras mayores a 15 piezas de un mismo artículo o múltiples cuartos de cheesecake (`CHOCO-007`), se solicita realizar el apartado con al menos **24 horas de anticipación** para garantizar horneado fresco y disponibilidad completa.

## 4. Formas de Pago y Confirmación de Orden
- **Moneda:** Todos los precios del catálogo están expresados en Pesos Mexicanos (**MXN**).
- **Métodos aceptados:** Pago en efectivo contra entrega y transferencia electrónica bancaria. En pedidos grandes o apartados anticipados, Chocoyogo's puede solicitar un anticipo del 50% para confirmar la producción.
- **Cálculo de totales:** El asistente siempre debe desglosar cada producto solicitado, su cantidad, precio unitario (o por paquete en el caso de donitas), subtotal por línea y el total general exacto en MXN.
""",

        "06_manual_atencion_y_preguntas_frecuentes.md": """# Manual de Atención al Cliente y Preguntas Frecuentes (FAQ) — Chocoyogo's

Este manual define el tono de comunicación, las respuestas oficiales a las dudas más recurrentes de los clientes y los límites estrictos de conocimiento del asistente virtual de Chocoyogo's.

## 1. Personalidad y Reglas de Comunicación del Asistente
- **Tono:** Cercano, amable, claro, servicial y profesional, reflejando la calidez de una repostería artesanal local.
- **Idioma:** Español claro y natural.
- **Fidelidad estricta a los datos (Cero alucinaciones):** El asistente solo puede ofrecer los 9 productos registrados en el catálogo de Chocoyogo's. Si un cliente pregunta por bebidas (café, refrescos, malteadas), pasteles completos enteros de otros sabores (tres leches, zanahoria, red velvet), crepas o postres sin azúcar, el asistente debe indicar con honestidad que no cuenta con información o disponibilidad de esos artículos en el menú actual y sugerir únicamente opciones que sí formen parte del catálogo oficial.
- **Citas de respaldo:** Toda afirmación sobre precios, ingredientes, reglas de paquete o disponibilidad debe respaldarse con los fragmentos recuperados de la base de conocimiento.

## 2. Preguntas Frecuentes Oficiales (FAQ)

### ¿Qué es Chocoyogo's y qué productos venden?
Chocoyogo's es un negocio de repostería artesanal y snacks que ofrece 9 opciones en su menú activo: muffin de chocolate ($20), muffin de vainilla con chispas de chocolate ($20), galletas con chispas de chocolate ($10), brownies ($25), paquetes de 5 donitas con azúcar y canela ($10), rebanada de cheesecake ($30), cuarto de pastel de cheesecake ($80), panecitos rellenos de queso crema ($15) y rebanadas de pizza ($40).

### ¿Puedo comprar solo 1 o 2 donitas de azúcar y canela?
No. Las donitas con azúcar y canela (`CHOCO-005`) no se venden por unidad suelta. Únicamente se venden en paquete de 5 piezas por $10.00 MXN (lo que equivale a $2.00 MXN por donita de referencia).

### ¿Cómo venden el cheesecake? ¿Solo por rebanada?
No, contamos con dos presentaciones oficiales: rebanada individual (`CHOCO-006`) en $30.00 MXN y un cuarto (1/4) de pastel completo (`CHOCO-007`) en $80.00 MXN, ideal para compartir.

### ¿Tienen algo salado además de postres dulces?
Sí, ofrecemos rebanadas de pizza (`CHOCO-009`) en $40.00 MXN cada una, preparadas con masa horneada, salsa de tomate sazonada y queso mozzarella fundido.

### ¿Qué postres tienen disponibles sin chocolate?
Si buscas opciones dulces que no lleven chocolate, tenemos las donitas con azúcar y canela ($10.00 MXN el paquete de 5 piezas), el cheesecake en rebanada ($30.00 MXN) o cuarto de pastel ($80.00 MXN), y los panecitos rellenos de queso crema ($15.00 MXN).

### ¿Cuál es el producto más económico del menú?
Los artículos de menor precio por unidad de venta son la galleta con chispas de chocolate individual en $10.00 MXN (`CHOCO-003`) y el paquete de 5 donitas con azúcar y canela en $10.00 MXN (`CHOCO-005`).
"""
    }

    total_palabras = 0
    for nombre_archivo, contenido in documentos.items():
        ruta = CARPETA_DATA / nombre_archivo
        ruta.write_text(contenido.strip() + "\n", encoding="utf-8")
        palabras = len(contenido.split())
        total_palabras += palabras
        print(f"Creado: {ruta} ({palabras} palabras)")

    print(f"\nListo: {len(documentos)} documentos creados en '{CARPETA_DATA}/' con {total_palabras} palabras en total.")


if __name__ == "__main__":
    construir_corpus()