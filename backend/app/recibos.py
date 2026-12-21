import io
import logging

# pyrefly: ignore [missing-import]
import httpx
# pyrefly: ignore [missing-import]
from reportlab.lib.pagesizes import A4
# pyrefly: ignore [missing-import]
from reportlab.lib.units import cm, mm
# pyrefly: ignore [missing-import]
from reportlab.lib.utils import ImageReader
# pyrefly: ignore [missing-import]
from reportlab.pdfbase.pdfmetrics import stringWidth
# pyrefly: ignore [missing-import]
from reportlab.pdfgen import canvas
# pyrefly: ignore [missing-import]
from reportlab.lib import colors

from app import config
from app.facturacion_electronica import qr as qr_boleta

logger = logging.getLogger("gleyforgym")

IGV_TASA = 0.18
TIMEOUT_IMAGEN_SEGUNDOS = 5.0

# Misma paleta de marca que web-admin/src/index.css (:root) -- para que el
# PDF de rutina/nutricion se sienta del mismo sistema visual que el panel,
# no una hoja de texto plano aparte.
COLOR_MARCA = colors.HexColor("#FF5500")
COLOR_MARCA_OSCURO = colors.HexColor("#C2410C")
COLOR_TEXTO = colors.HexColor("#221B14")
COLOR_MUTED = colors.HexColor("#776D62")
COLOR_FRANJA_SUAVE = colors.HexColor("#FFF1E6")
COLOR_LINEA = colors.HexColor("#E8DFD3")

# Comprobantes de pago (membresía y venta de productos) en formato ticket de
# 80mm -- el que de verdad se usa en mostradores con impresora térmica POS en
# Perú (SUNAT no exige un tamaño de papel, solo el contenido). Es un rollo
# continuo, no una hoja fija, así que el PDF se arma de ancho fijo pero con
# el alto justo para su contenido (ver _TicketBuilder) en vez de un tamaño A4/
# A5 con salto de página.
ANCHO_TICKET = 80 * mm
MARGEN_TICKET = 4 * mm
ANCHO_UTIL_TICKET = ANCHO_TICKET - 2 * MARGEN_TICKET

# Texto que debe aparecer, tal cual, al pie de todo comprobante -- GLEYFORGYM
# no es un emisor electrónico autorizado por SUNAT (sin esa autorización, no
# se le puede llamar "boleta" ni "factura" a ningún documento sin incumplir
# la norma), así que todo lo que se genera acá es un "comprobante de pago"
# interno, con toda la información de una venta real (RUC, IGV, etc.) pero
# sin la serie/correlativo ni el QR que solo un emisor autorizado puede dar.
AVISO_LEGAL = "Comprobante de pago interno -- no es boleta ni factura electrónica (SUNAT)."

# Leyenda exigida en la representación impresa de un documento que SÍ es una
# Boleta de venta electrónica real y ya fue aceptada por SUNAT (RS 114-2019,
# Anexo II: debe sustituirse el código de tipo de documento por esta
# denominación). Solo se usa cuando hay un ComprobanteElectronico ACEPTADO
# -- ver _agregar_pie_ticket().
LEYENDA_BOLETA_ELECTRONICA = "Representación impresa de la BOLETA DE VENTA ELECTRÓNICA"
LEYENDA_NOTA_CREDITO_ELECTRONICA = "Representación impresa de la NOTA DE CRÉDITO ELECTRÓNICA"
LADO_QR = 2.8 * cm


def _desglose_igv(total_con_igv: float) -> tuple[float, float]:
    """`total_con_igv` ya incluye el IGV (los precios del catálogo se cargan
    así, como es usual al vender al público). Devuelve (op. gravada, IGV)."""
    op_gravada = round(total_con_igv / (1 + IGV_TASA), 2)
    igv = round(total_con_igv - op_gravada, 2)
    return op_gravada, igv


def _envolver_texto(texto: str, fuente: str, tamano: int, ancho_max: float) -> list[str]:
    """Parte `texto` en las líneas que hagan falta para que ninguna supere
    `ancho_max` -- necesario en el ticket de 80mm, donde hasta la razón
    social o el nombre de un cliente/producto largo no entran en una sola
    línea de ~72mm útiles."""
    palabras = texto.split()
    if not palabras:
        return [""]

    lineas: list[str] = []
    actual = palabras[0]
    for palabra in palabras[1:]:
        candidato = f"{actual} {palabra}"
        if stringWidth(candidato, fuente, tamano) <= ancho_max:
            actual = candidato
        else:
            lineas.append(actual)
            actual = palabra
    lineas.append(actual)
    return lineas


class _TicketBuilder:
    """Arma un comprobante de pago en formato ticket (80mm) en dos pasos:
    primero se agregan todas las líneas (con su propio ajuste de texto), y
    recién con el total de líneas ya conocido se calcula el alto exacto del
    PDF -- a diferencia de A4/A5 (tamaño fijo, con salto de página si hace
    falta), un ticket es un rollo continuo: no tiene "páginas", solo el
    largo que su contenido necesite."""

    INTERLINEADO = 0.42 * cm

    def __init__(self):
        self._bloques: list[tuple[str, str, int, bool] | tuple[None, None, float, None]] = []

    def _agregar(self, texto: str, fuente: str, tamano: int, centrado: bool) -> None:
        for linea in _envolver_texto(texto, fuente, tamano, ANCHO_UTIL_TICKET):
            self._bloques.append((linea, fuente, tamano, centrado))

    def centrado(self, texto: str, fuente: str = "Helvetica", tamano: int = 8) -> None:
        self._agregar(texto, fuente, tamano, True)

    def izquierda(self, texto: str, fuente: str = "Helvetica", tamano: int = 8) -> None:
        self._agregar(texto, fuente, tamano, False)

    def espacio(self, alto: float = 0.2 * cm) -> None:
        self._bloques.append((None, None, alto, None))

    def imagen_centrada(self, datos_png: bytes, lado: float) -> None:
        # Reutiliza la forma de tupla existente con un marcador de fuente
        # dedicado ("__IMG__") en vez de agregar una variante nueva de
        # bloque -- `centrado` pasa a cargar el lado de la imagen en este caso.
        self._bloques.append((datos_png, "__IMG__", lado, lado))

    def alto_contenido(self) -> float:
        total = 0.0
        for texto, fuente, tamano_o_alto, _centrado in self._bloques:
            if fuente == "__IMG__":
                total += tamano_o_alto
            else:
                total += tamano_o_alto if texto is None else self.INTERLINEADO
        return total

    def renderizar(self, c: canvas.Canvas, ancho: float, y_inicio: float) -> None:
        y = y_inicio
        for texto, fuente, tamano_o_alto, centrado in self._bloques:
            if fuente == "__IMG__":
                lado = tamano_o_alto
                y -= lado
                c.drawImage(
                    ImageReader(io.BytesIO(texto)), (ancho - lado) / 2, y, width=lado, height=lado, mask="auto"
                )
                continue
            if texto is None:
                y -= tamano_o_alto
                continue
            c.setFont(fuente, tamano_o_alto)
            if centrado:
                c.drawCentredString(ancho / 2, y, texto)
            else:
                c.drawString(MARGEN_TICKET, y, texto)
            y -= self.INTERLINEADO


def _agregar_encabezado_ticket(builder: _TicketBuilder, subtitulo: str, titulo: str = "COMPROBANTE DE PAGO") -> None:
    """Membrete compartido por todo comprobante de pago: nombre comercial,
    razón social y RUC (igual que cualquier comprobante real). El título es
    "COMPROBANTE DE PAGO" salvo que ya exista una Boleta electrónica
    ACEPTADA detrás (ver generar_boleta_venta/generar_recibo_pago) -- nunca
    llamarlo "boleta" si SUNAT no la aceptó, ver AVISO_LEGAL."""
    builder.centrado("GLEYFORGYM", fuente="Helvetica-Bold", tamano=13)
    builder.centrado(config.RAZON_SOCIAL, tamano=7)
    builder.centrado(f"RUC: {config.RUC_EMPRESA}", tamano=7)
    builder.espacio(0.15 * cm)
    builder.centrado(titulo, fuente="Helvetica-Bold", tamano=9)
    builder.centrado(subtitulo, tamano=8)
    builder.espacio(0.25 * cm)


def _agregar_pie_ticket(
    builder: _TicketBuilder, contenido_qr: str | None = None, texto_anulado: str | None = None
) -> None:
    """Sin `contenido_qr` ni `texto_anulado`: pie del comprobante interno
    (aviso legal). Con `contenido_qr`: pie de un documento electrónico real
    ya aceptado -- el QR exigido por SUNAT (RS 114-2019, Anexo XIII num.
    5.1.3/5.1.4; RS 340-2017 extiende la misma exigencia a la nota
    vinculada) en vez del aviso legal, que ya no aplica. Con
    `texto_anulado`: la Boleta fue real pero ya fue anulada por una Nota de
    Crédito -- nunca se vuelve a mostrar su QR como si siguiera vigente."""
    builder.espacio(0.25 * cm)
    if texto_anulado is not None:
        builder.centrado(texto_anulado, fuente="Helvetica-Bold", tamano=7)
        return
    if contenido_qr is None:
        builder.centrado(AVISO_LEGAL, fuente="Helvetica-Oblique", tamano=6)
        return
    datos_png = qr_boleta.generar_imagen_qr_png(contenido_qr)
    builder.imagen_centrada(datos_png, LADO_QR)
    builder.espacio(0.1 * cm)
    builder.centrado(LEYENDA_BOLETA_ELECTRONICA, fuente="Helvetica-Oblique", tamano=6)


def _es_boleta_anulada(comprobante) -> bool:
    """True si `comprobante` es la Boleta real de esta venta/pago pero ya
    fue anulada mediante una Nota de Crédito aceptada por SUNAT (ver
    app/facturacion_electronica/servicio.py, anular_comprobante())."""
    return comprobante is not None and comprobante.tipo_documento == "BOLETA" and comprobante.estado == "ANULADO"


def _contenido_qr_si_aceptado(comprobante, igv: float, total: float, tipo_documento: str = "03") -> str | None:
    """`comprobante` es el ComprobanteElectronico (Boleta o Nota de Crédito)
    ya cargado por la ruta (ver app/routes/ventas.py y app/routes/pagos.py)
    -- None si no hay ninguno o no fue ACEPTADO por SUNAT, en cuyo caso el
    PDF se queda exactamente como el comprobante interno de siempre."""
    if comprobante is None or comprobante.estado != "ACEPTADO":
        return None
    valor_resumen = qr_boleta.extraer_valor_resumen(comprobante.xml_firmado) if comprobante.xml_firmado else ""
    return qr_boleta.construir_contenido_qr(
        ruc_emisor=config.SUNAT_RUC,
        tipo_documento=tipo_documento,
        serie=comprobante.serie,
        correlativo=comprobante.correlativo,
        igv=igv,
        total=total,
        fecha_emision=comprobante.fecha_emision.strftime("%Y-%m-%d"),
        tipo_doc_cliente=comprobante.tipo_documento_cliente,
        numero_doc_cliente=comprobante.numero_documento_cliente,
        valor_resumen=valor_resumen,
    )


def _texto_anulado_si_corresponde(comprobante, nota_credito) -> str | None:
    """Texto del pie para una Boleta real ya anulada -- reemplaza el QR y el
    aviso legal. Si la Nota de Crédito todavía no fue aceptada por SUNAT
    (aunque la venta/pago ya esté anulada en el sistema), se avisa que está
    en trámite en vez de inventar un número que todavía no es válido."""
    if not _es_boleta_anulada(comprobante):
        return None
    if nota_credito is not None and nota_credito.estado == "ACEPTADO":
        referencia = f"{nota_credito.serie}-{nota_credito.correlativo:08d}"
    else:
        referencia = "en trámite"
    return f"ANULADA mediante Nota de Crédito {referencia}. Este documento ya no es válido como comprobante de pago."


def _renderizar_ticket(builder: _TicketBuilder) -> bytes:
    margen_vertical = 0.6 * cm
    alto_total = builder.alto_contenido() + 2 * margen_vertical

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(ANCHO_TICKET, alto_total))
    builder.renderizar(c, ANCHO_TICKET, alto_total - margen_vertical)
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()


def generar_recibo_pago(pago, cliente, comprobante=None, nota_credito=None) -> bytes:
    """Comprobante de pago en PDF (formato ticket 80mm) para el pago de una
    membresía. `comprobante` es el ComprobanteElectronico tipo BOLETA de este
    pago si ya fue ACEPTADO por SUNAT -- en ese caso el PDF es la
    representación impresa real (con QR), no el comprobante interno.
    `nota_credito` solo aplica si `comprobante` ya fue ANULADO: identifica
    qué Nota de Crédito lo anuló, para mostrarlo en vez del QR."""
    _op_gravada_pago, _igv_pago = _desglose_igv(pago.monto)
    anulada = _es_boleta_anulada(comprobante)
    contenido_qr = _contenido_qr_si_aceptado(comprobante, _igv_pago, pago.monto)
    es_boleta_real = contenido_qr is not None or anulada

    builder = _TicketBuilder()
    _agregar_encabezado_ticket(
        builder, "Pago de membresía", titulo="BOLETA DE VENTA ELECTRÓNICA" if es_boleta_real else "COMPROBANTE DE PAGO"
    )

    numero = f"{comprobante.serie}-{comprobante.correlativo:08d}" if es_boleta_real else f"PAGO-{pago.id_pago:06d}"
    builder.izquierda(f"N° de comprobante: {numero}")
    builder.izquierda(f"Cliente: {cliente.nombres} {cliente.apellidos}")
    builder.izquierda(f"DNI: {cliente.dni or '-'}")
    builder.izquierda(f"Fecha de pago: {pago.fecha_pago}")
    builder.izquierda(f"Método de pago: {pago.metodo_pago}")

    # Si el pago corresponde a una membresía, se muestra el plan y el
    # periodo que cubre -- antes el recibo no decía qué se había pagado.
    cliente_membresia = getattr(pago, "cliente_membresia", None)
    if cliente_membresia:
        nombre_plan = cliente_membresia.membresia.nombre if cliente_membresia.membresia else None
        if nombre_plan:
            builder.izquierda(f"Membresía: {nombre_plan}")
        if cliente_membresia.fecha_inicio and cliente_membresia.fecha_fin:
            builder.izquierda(
                f"Periodo cubierto: {cliente_membresia.fecha_inicio} al {cliente_membresia.fecha_fin}"
            )

    builder.espacio(0.15 * cm)
    builder.izquierda(f"Monto: S/ {pago.monto:.2f}", fuente="Helvetica-Bold", tamano=10)
    builder.izquierda(f"Estado: {pago.estado}")
    if pago.observacion:
        builder.izquierda(f"Observación: {pago.observacion}")

    _agregar_pie_ticket(builder, contenido_qr, _texto_anulado_si_corresponde(comprobante, nota_credito))
    return _renderizar_ticket(builder)


def generar_boleta_venta(venta, cliente, comprobante=None, nota_credito=None) -> bytes:
    """Comprobante en PDF (formato ticket 80mm) para una venta de productos
    (suplementos), con el desglose de IGV -- precio_venta ya lo incluye, así
    que se calcula hacia atrás a partir del total (ver _desglose_igv).
    `comprobante` es el ComprobanteElectronico tipo BOLETA de esta venta si
    ya fue ACEPTADO por SUNAT -- en ese caso el PDF es la representación
    impresa real (con QR), no el comprobante interno. `nota_credito` solo
    aplica si `comprobante` ya fue ANULADO."""
    _op_gravada_venta, _igv_venta = _desglose_igv(venta.total)
    anulada = _es_boleta_anulada(comprobante)
    contenido_qr = _contenido_qr_si_aceptado(comprobante, _igv_venta, venta.total)
    es_boleta_real = contenido_qr is not None or anulada

    builder = _TicketBuilder()
    _agregar_encabezado_ticket(
        builder, "Venta de productos", titulo="BOLETA DE VENTA ELECTRÓNICA" if es_boleta_real else "COMPROBANTE DE PAGO"
    )

    numero = f"{comprobante.serie}-{comprobante.correlativo:08d}" if es_boleta_real else f"VENTA-{venta.id_venta:06d}"
    builder.izquierda(f"N° de comprobante: {numero}")
    if cliente:
        builder.izquierda(f"Cliente: {cliente.nombres} {cliente.apellidos}")
        builder.izquierda(f"DNI: {cliente.dni or '-'}")
    else:
        builder.izquierda("Cliente: Venta general (sin cliente registrado)")
    builder.izquierda(f"Fecha: {venta.fecha_venta}")
    builder.izquierda(f"Método de pago: {venta.metodo_pago}")
    builder.espacio(0.15 * cm)

    builder.izquierda("Detalle:", fuente="Helvetica-Bold", tamano=8)
    for detalle in venta.detalles:
        nombre = detalle.producto.nombre if detalle.producto else f"Producto #{detalle.id_producto}"
        builder.izquierda(nombre, fuente="Helvetica-Bold", tamano=8)
        builder.izquierda(
            f"  {detalle.cantidad:g} x S/ {detalle.precio_unitario:.2f} = S/ {detalle.subtotal:.2f}"
        )

    builder.espacio(0.15 * cm)
    builder.izquierda(f"Subtotal: S/ {venta.subtotal:.2f}")
    builder.izquierda(f"Descuento: S/ {venta.descuento:.2f}")

    builder.izquierda(f"Op. gravada: S/ {_op_gravada_venta:.2f}")
    builder.izquierda(f"IGV ({int(IGV_TASA * 100)}%): S/ {_igv_venta:.2f}")
    builder.izquierda(f"Total: S/ {venta.total:.2f}", fuente="Helvetica-Bold", tamano=10)

    if venta.observaciones:
        builder.izquierda(f"Observaciones: {venta.observaciones}")

    _agregar_pie_ticket(builder, contenido_qr, _texto_anulado_si_corresponde(comprobante, nota_credito))
    return _renderizar_ticket(builder)


def _agregar_pie_nota_credito(builder: _TicketBuilder, nota_credito, igv: float, total: float) -> None:
    """Pie de la Nota de Crédito con su propio QR -- RS 340-2017/SUNAT exige
    el mismo código QR en la representación impresa de "la nota electrónica
    vinculada" a una Boleta, no solo en la Boleta misma. Reutiliza el mismo
    formato de 10 campos (RS 114-2019, Anexo XIII) con tipo de documento
    "07" (nota de crédito) en vez de "03"."""
    contenido_qr = _contenido_qr_si_aceptado(nota_credito, igv, total, tipo_documento="07")
    builder.espacio(0.25 * cm)
    if contenido_qr is None:
        builder.centrado(
            "Nota de crédito pendiente de confirmación por SUNAT.", fuente="Helvetica-Oblique", tamano=6
        )
        return
    datos_png = qr_boleta.generar_imagen_qr_png(contenido_qr)
    builder.imagen_centrada(datos_png, LADO_QR)
    builder.espacio(0.1 * cm)
    builder.centrado(LEYENDA_NOTA_CREDITO_ELECTRONICA, fuente="Helvetica-Oblique", tamano=6)


def generar_nota_credito_venta(venta, cliente, comprobante_original, nota_credito) -> bytes:
    """Representación impresa de la Nota de Crédito que anuló la Boleta de
    una venta de productos -- mismo detalle de items que
    generar_boleta_venta(), pero identificando la Boleta que corrige."""
    _op_gravada, igv = _desglose_igv(venta.total)

    builder = _TicketBuilder()
    _agregar_encabezado_ticket(builder, "Anulación de venta", titulo="NOTA DE CRÉDITO ELECTRÓNICA")

    builder.izquierda(f"N° de comprobante: {nota_credito.serie}-{nota_credito.correlativo:08d}")
    builder.izquierda(f"Anula la Boleta N°: {comprobante_original.serie}-{comprobante_original.correlativo:08d}")
    builder.izquierda(f"Motivo: {nota_credito.motivo_descripcion or '-'}")
    if cliente:
        builder.izquierda(f"Cliente: {cliente.nombres} {cliente.apellidos}")
        builder.izquierda(f"DNI: {cliente.dni or '-'}")
    else:
        builder.izquierda("Cliente: Venta general (sin cliente registrado)")
    builder.izquierda(f"Fecha: {venta.fecha_venta}")
    builder.espacio(0.15 * cm)

    builder.izquierda("Detalle:", fuente="Helvetica-Bold", tamano=8)
    for detalle in venta.detalles:
        nombre = detalle.producto.nombre if detalle.producto else f"Producto #{detalle.id_producto}"
        builder.izquierda(nombre, fuente="Helvetica-Bold", tamano=8)
        builder.izquierda(
            f"  {detalle.cantidad:g} x S/ {detalle.precio_unitario:.2f} = S/ {detalle.subtotal:.2f}"
        )

    builder.espacio(0.15 * cm)
    builder.izquierda(f"IGV ({int(IGV_TASA * 100)}%): S/ {igv:.2f}")
    builder.izquierda(f"Total: S/ {venta.total:.2f}", fuente="Helvetica-Bold", tamano=10)

    _agregar_pie_nota_credito(builder, nota_credito, igv, venta.total)
    return _renderizar_ticket(builder)


def generar_nota_credito_pago(pago, cliente, comprobante_original, nota_credito) -> bytes:
    """Representación impresa de la Nota de Crédito que anuló la Boleta de
    un pago de membresía -- mismo detalle que generar_recibo_pago(), pero
    identificando la Boleta que corrige."""
    _op_gravada, igv = _desglose_igv(pago.monto)

    builder = _TicketBuilder()
    _agregar_encabezado_ticket(builder, "Anulación de pago", titulo="NOTA DE CRÉDITO ELECTRÓNICA")

    builder.izquierda(f"N° de comprobante: {nota_credito.serie}-{nota_credito.correlativo:08d}")
    builder.izquierda(f"Anula la Boleta N°: {comprobante_original.serie}-{comprobante_original.correlativo:08d}")
    builder.izquierda(f"Motivo: {nota_credito.motivo_descripcion or '-'}")
    builder.izquierda(f"Cliente: {cliente.nombres} {cliente.apellidos}")
    builder.izquierda(f"DNI: {cliente.dni or '-'}")
    builder.izquierda(f"Fecha de pago original: {pago.fecha_pago}")
    builder.espacio(0.15 * cm)
    builder.izquierda(f"IGV ({int(IGV_TASA * 100)}%): S/ {igv:.2f}")
    builder.izquierda(f"Monto: S/ {pago.monto:.2f}", fuente="Helvetica-Bold", tamano=10)

    _agregar_pie_nota_credito(builder, nota_credito, igv, pago.monto)
    return _renderizar_ticket(builder)


ALTO_FRANJA_ENCABEZADO = 2.6 * cm


def _encabezado_a4(c: canvas.Canvas, ancho: float, alto: float, titulo: str) -> float:
    """Franja de color de marca con "GLEYFORGYM" + el título del documento,
    en vez de texto negro plano sobre blanco -- misma idea que el encabezado
    de .public-navbar/.page-header-pro en el panel."""
    c.setFillColor(COLOR_MARCA)
    c.rect(0, alto - ALTO_FRANJA_ENCABEZADO, ancho, ALTO_FRANJA_ENCABEZADO, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(ancho / 2, alto - 1.15 * cm, "GLEYFORGYM")
    c.setFont("Helvetica", 12)
    c.drawCentredString(ancho / 2, alto - 1.95 * cm, titulo)
    c.setFillColor(COLOR_TEXTO)
    return alto - ALTO_FRANJA_ENCABEZADO - 0.9 * cm


def _nueva_pagina_si_hace_falta(c: canvas.Canvas, y: float, alto: float, margen_inferior: float = 2.5 * cm) -> float:
    if y < margen_inferior:
        c.showPage()
        return alto - 2 * cm
    return y


def _chip(c: canvas.Canvas, x: float, y: float, texto: str) -> float:
    """Dibuja una "pill" de color (como un .badge del panel) y devuelve la
    coordenada x justo después, para encadenar varios chips en una fila."""
    c.setFont("Helvetica-Bold", 9)
    ancho_texto = stringWidth(texto, "Helvetica-Bold", 9)
    ancho_chip = ancho_texto + 0.6 * cm
    alto_chip = 0.55 * cm
    c.setFillColor(COLOR_FRANJA_SUAVE)
    c.roundRect(x, y, ancho_chip, alto_chip, alto_chip / 2, stroke=0, fill=1)
    c.setFillColor(COLOR_MARCA_OSCURO)
    c.drawCentredString(x + ancho_chip / 2, y + 0.18 * cm, texto)
    c.setFillColor(COLOR_TEXTO)
    return x + ancho_chip + 0.3 * cm


def _encabezado_grupo(c: canvas.Canvas, y: float, ancho_util: float, x_inicio: float, titulo: str) -> float:
    """Banda de color para el encabezado de un grupo (un día de rutina, o
    una franja horaria de comidas) -- mismo rol que el badge naranja que ya
    usa DetalleRutina.jsx para agrupar por día en pantalla."""
    alto_banda = 0.75 * cm
    c.setFillColor(COLOR_FRANJA_SUAVE)
    c.rect(x_inicio, y - alto_banda + 0.2 * cm, ancho_util, alto_banda, stroke=0, fill=1)
    c.setFillColor(COLOR_MARCA_OSCURO)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x_inicio + 0.3 * cm, y - 0.35 * cm, titulo)
    c.setFillColor(COLOR_TEXTO)
    return y - alto_banda - 0.15 * cm


def _obtener_imagen_reader(url: str | None) -> "ImageReader | None":
    """Descarga la imagen de referencia de un ejercicio para incrustarla en
    el PDF de la rutina. Nunca lanza -- si no hay url, la descarga falla o
    tarda más de la cuenta, el PDF se sigue generando sin esa imagen (mismo
    criterio que "Sin video" en DetalleRutina.jsx: la ausencia de un recurso
    opcional no debe romper la descarga)."""
    if not url:
        return None
    try:
        respuesta = httpx.get(url, timeout=TIMEOUT_IMAGEN_SEGUNDOS)
        respuesta.raise_for_status()
        return ImageReader(io.BytesIO(respuesta.content))
    except Exception:
        logger.warning("No se pudo descargar la imagen de referencia del ejercicio: %s", url)
        return None


def generar_pdf_rutina(rutina, cliente) -> bytes:
    """PDF descargable de una rutina de entrenamiento, agrupada por día de
    la semana (mismo orden que ya usa GET /rutinas/{id}/detalle)."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    ancho, alto = A4
    margen = 2 * cm
    ancho_util = ancho - 2 * margen

    y = _encabezado_a4(c, ancho, alto, "Rutina de entrenamiento")

    c.setFont("Helvetica-Bold", 15)
    c.drawString(margen, y, rutina.nombre or "Rutina sin nombre")
    y -= 0.6 * cm

    c.setFillColor(COLOR_MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(margen, y, f"{cliente.nombres} {cliente.apellidos} — DNI: {cliente.dni or '-'}")
    c.setFillColor(COLOR_TEXTO)
    y -= 0.5 * cm

    x_chip = margen
    x_chip = _chip(c, x_chip, y - 0.55 * cm, rutina.objetivo or "Sin objetivo")
    _chip(c, x_chip, y - 0.55 * cm, rutina.nivel or "Sin nivel")
    y -= 0.95 * cm

    c.setStrokeColor(COLOR_LINEA)
    c.line(margen, y, ancho - margen, y)
    y -= 0.5 * cm

    ejercicios_ordenados = sorted(
        rutina.ejercicios, key=lambda x: (x.dia_semana or "", x.orden or 0)
    )

    ALTO_IMAGEN_EJERCICIO = 1.6 * cm

    dia_actual = None
    for item in ejercicios_ordenados:
        imagen = _obtener_imagen_reader(
            item.ejercicio.imagen_referencial_url if item.ejercicio else None
        )
        margen_fila = (ALTO_IMAGEN_EJERCICIO + 0.4 * cm) if imagen else 3 * cm
        y = _nueva_pagina_si_hace_falta(c, y, alto, margen_inferior=margen_fila)

        if item.dia_semana != dia_actual:
            dia_actual = item.dia_semana
            y = _encabezado_grupo(c, y, ancho_util, margen, dia_actual or "Sin día asignado")
            y -= 0.15 * cm

        nombre = item.ejercicio.nombre if item.ejercicio else item.nombre_ejercicio
        detalle = f"{item.series or '-'} series x {item.repeticiones or '-'} rep."
        if item.descanso_segundos:
            detalle += f" — descanso {item.descanso_segundos}s"

        texto_x = margen + 0.3 * cm
        altura_fila = 0.95 * cm

        if imagen:
            try:
                c.drawImage(
                    imagen, margen + 0.1 * cm, y - ALTO_IMAGEN_EJERCICIO + 0.3 * cm,
                    width=ALTO_IMAGEN_EJERCICIO, height=ALTO_IMAGEN_EJERCICIO,
                    preserveAspectRatio=True, mask="auto",
                )
                texto_x = margen + 0.1 * cm + ALTO_IMAGEN_EJERCICIO + 0.3 * cm
                altura_fila = ALTO_IMAGEN_EJERCICIO + 0.3 * cm
            except Exception:
                logger.warning("No se pudo incrustar la imagen de referencia del ejercicio en el PDF")

        c.setFont("Helvetica-Bold", 10)
        c.drawString(texto_x, y, nombre)
        c.setFillColor(COLOR_MUTED)
        c.setFont("Helvetica", 9)
        c.drawString(texto_x, y - 0.38 * cm, detalle)
        c.setFillColor(COLOR_TEXTO)

        y -= altura_fila
        c.setStrokeColor(COLOR_LINEA)
        c.line(margen, y + 0.15 * cm, ancho - margen, y + 0.15 * cm)
        y -= 0.15 * cm

    if not ejercicios_ordenados:
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(margen, y, "Esta rutina todavía no tiene ejercicios asignados.")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()


def generar_pdf_plan_nutricional(plan, cliente) -> bytes:
    """PDF descargable de un plan nutricional: objetivo/macros (meta vs.
    real) y el detalle de comidas asignadas."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    ancho, alto = A4
    margen = 2 * cm
    ancho_util = ancho - 2 * margen

    y = _encabezado_a4(c, ancho, alto, "Plan nutricional")

    c.setFont("Helvetica-Bold", 15)
    c.drawString(margen, y, plan.objetivo or "Plan nutricional")
    y -= 0.6 * cm

    c.setFillColor(COLOR_MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(margen, y, f"{cliente.nombres} {cliente.apellidos} — DNI: {cliente.dni or '-'}")
    c.setFillColor(COLOR_TEXTO)
    y -= 0.9 * cm

    c.setFont("Helvetica-Bold", 11)
    c.drawString(margen, y, "Macros (objetivo vs. real)")
    y -= 0.6 * cm

    # Tabla de 4 columnas (una por macro) en vez de 4 líneas sueltas de
    # "etiqueta: objetivo / real".
    filas_macros = [
        ("Calorías", plan.calorias_diarias, plan.calorias_reales, "kcal"),
        ("Proteínas", plan.proteinas, plan.proteinas_reales, "g"),
        ("Carbohidratos", plan.carbohidratos, plan.carbohidratos_reales, "g"),
        ("Grasas", plan.grasas, plan.grasas_reales, "g"),
    ]
    ancho_col = ancho_util / len(filas_macros)
    alto_tabla = 1.7 * cm

    c.setFillColor(COLOR_FRANJA_SUAVE)
    c.roundRect(margen, y - alto_tabla, ancho_util, alto_tabla, 0.2 * cm, stroke=0, fill=1)

    for indice, (etiqueta, objetivo, real, unidad) in enumerate(filas_macros):
        x_centro = margen + ancho_col * indice + ancho_col / 2
        c.setFillColor(COLOR_MARCA_OSCURO)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(x_centro, y - 0.5 * cm, etiqueta)
        c.setFillColor(COLOR_TEXTO)
        c.setFont("Helvetica-Bold", 13)
        valor_objetivo = objetivo if objetivo is not None else "-"
        c.drawCentredString(x_centro, y - 1.05 * cm, f"{valor_objetivo} {unidad}")
        c.setFillColor(COLOR_MUTED)
        c.setFont("Helvetica", 8)
        valor_real = real if real is not None else "-"
        c.drawCentredString(x_centro, y - 1.45 * cm, f"real: {valor_real} {unidad}")
    c.setFillColor(COLOR_TEXTO)
    y -= alto_tabla + 0.6 * cm

    y = _nueva_pagina_si_hace_falta(c, y, alto)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(margen, y, "Comidas asignadas")
    y -= 0.7 * cm

    for comida in plan.comidas:
        y = _nueva_pagina_si_hace_falta(c, y, alto, margen_inferior=3 * cm)
        y = _encabezado_grupo(
            c, y, ancho_util, margen,
            f"{comida.tipo_comida} — {comida.hora_recomendada or 'sin hora'}",
        )

        c.setFont("Helvetica", 10)
        c.drawString(margen + 0.3 * cm, y, comida.descripcion or "-")
        if comida.calorias_aprox:
            c.setFillColor(COLOR_MUTED)
            c.setFont("Helvetica", 9)
            c.drawRightString(ancho - margen, y, f"~{comida.calorias_aprox} kcal")
            c.setFillColor(COLOR_TEXTO)
        y -= 0.85 * cm

    if not plan.comidas:
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(margen, y, "Este plan todavía no tiene comidas asignadas.")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()
