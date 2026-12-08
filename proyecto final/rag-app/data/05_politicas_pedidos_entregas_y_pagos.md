# Políticas Operativas: Pedidos, Entregas, Pagos y Disponibilidad — Chocoyogo's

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
