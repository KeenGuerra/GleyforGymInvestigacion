"""Orquesta la declaración de una Boleta electrónica a partir de una Venta
o un Pago ya confirmados: arma el XML, lo firma, lo manda a SUNAT y guarda
el resultado en `ComprobanteElectronico`.

Deliberadamente no propaga errores -- igual criterio que `enviar_correo()`
y `registrar_auditoria()`: si SUNAT falla o no está configurado, la venta
o el pago igual quedan confirmados; el comprobante queda `PENDIENTE` para
reintentar (ver `POST /facturacion-electronica/reintentar/{id}`)."""
import logging

from sqlalchemy.orm import Session

from app import config, models, zona_horaria
from app.facturacion_electronica import cliente_soap, numeracion
from app.facturacion_electronica.firmante import firmar_xml
from app.facturacion_electronica.ubl_builder import ItemBoleta, construir_boleta_xml, construir_nota_credito_xml

logger = logging.getLogger("gleyforgym")


def _sunat_configurado() -> bool:
    return bool(config.SUNAT_RUC and config.SUNAT_CERTIFICADO_PEM and config.SUNAT_LLAVE_PRIVADA_PEM)


def _declarar(
    db: Session,
    *,
    tipo_operacion: str,
    id_venta: int | None,
    id_pago: int | None,
    tipo_doc_cliente: str | None,
    numero_doc_cliente: str | None,
    nombre_cliente: str,
    items: list[ItemBoleta],
    comprobante_existente: models.ComprobanteElectronico | None = None,
) -> models.ComprobanteElectronico | None:
    if not _sunat_configurado():
        logger.info(
            "SUNAT no configurado (falta SUNAT_RUC/SUNAT_CERTIFICADO_PEM/SUNAT_LLAVE_PRIVADA_PEM); "
            "no se declara comprobante electrónico para %s id=%s",
            tipo_operacion,
            id_venta or id_pago,
        )
        return None

    # Un reintento (ver routes/facturacion_electronica.py) reutiliza la misma
    # serie-correlativo ya asignada en vez de pedir una nueva -- de lo
    # contrario cada reintento de un comprobante RECHAZADO quemaría un
    # número oficial más, dejando el anterior huérfano para siempre.
    if comprobante_existente is not None:
        serie = comprobante_existente.serie
        correlativo = comprobante_existente.correlativo
    else:
        serie = config.SUNAT_SERIE_BOLETA
        correlativo = numeracion.siguiente_correlativo(db, serie)

    ahora = zona_horaria.ahora()
    xml_sin_firmar, id_documento = construir_boleta_xml(
        ruc_emisor=config.SUNAT_RUC,
        razon_social_emisor=config.RAZON_SOCIAL,
        serie=serie,
        correlativo=correlativo,
        fecha_emision=ahora.strftime("%Y-%m-%d"),
        hora_emision=ahora.strftime("%H:%M:%S"),
        tipo_doc_cliente=tipo_doc_cliente,
        numero_doc_cliente=numero_doc_cliente,
        nombre_cliente=nombre_cliente,
        items=items,
    )

    if comprobante_existente is not None:
        comprobante = comprobante_existente
        comprobante.tipo_documento_cliente = tipo_doc_cliente
        comprobante.numero_documento_cliente = numero_doc_cliente
        comprobante.estado = "PENDIENTE"
    else:
        comprobante = models.ComprobanteElectronico(
            tipo_operacion=tipo_operacion,
            id_venta=id_venta,
            id_pago=id_pago,
            serie=serie,
            correlativo=correlativo,
            tipo_documento_cliente=tipo_doc_cliente,
            numero_documento_cliente=numero_doc_cliente,
            estado="PENDIENTE",
        )
        db.add(comprobante)
    db.commit()
    db.refresh(comprobante)

    try:
        xml_firmado = firmar_xml(
            xml_sin_firmar,
            config.SUNAT_LLAVE_PRIVADA_PEM.encode("utf-8"),
            config.SUNAT_CERTIFICADO_PEM.encode("utf-8"),
        )
        respuesta = cliente_soap.enviar_boleta(xml_firmado, id_documento)
        comprobante.estado = "ACEPTADO" if respuesta.aceptado else "RECHAZADO"
        comprobante.codigo_respuesta_sunat = respuesta.codigo
        comprobante.mensaje_sunat = respuesta.mensaje
        comprobante.fecha_envio = zona_horaria.ahora()
        comprobante.xml_firmado = xml_firmado
        comprobante.cdr_zip = respuesta.cdr_zip
    except Exception:
        logger.exception(
            "Fallo declarando el comprobante electrónico %s-%s (%s id=%s)",
            serie, correlativo, tipo_operacion, id_venta or id_pago,
        )
        # Queda en PENDIENTE para reintentar -- no se tumba la venta/pago.

    db.commit()
    return comprobante


def _items_de_venta(venta: models.Venta) -> list[ItemBoleta]:
    return [
        ItemBoleta(
            descripcion=(detalle.producto.nombre if detalle.producto else f"Producto #{detalle.id_producto}"),
            cantidad=detalle.cantidad,
            precio_unitario_con_igv=detalle.precio_unitario,
        )
        for detalle in venta.detalles
    ]


def _items_de_pago(pago: models.Pago) -> list[ItemBoleta]:
    nombre_membresia = (
        pago.cliente_membresia.membresia.nombre
        if pago.cliente_membresia and pago.cliente_membresia.membresia
        else "Membresía"
    )
    return [ItemBoleta(descripcion=nombre_membresia, cantidad=1, precio_unitario_con_igv=pago.monto)]


def declarar_venta(
    venta: models.Venta, db: Session, *, comprobante_existente: models.ComprobanteElectronico | None = None
) -> models.ComprobanteElectronico | None:
    if venta.cliente:
        tipo_doc_cliente = "1"  # DNI, catálogo 06 SUNAT
        numero_doc_cliente = venta.cliente.dni
        nombre_cliente = f"{venta.cliente.nombres} {venta.cliente.apellidos}"
    else:
        # Venta de mostrador sin Cliente registrado -- el DNI ocasional (ver
        # app/routes/ventas.py, crear_venta()) es la única identificación
        # posible, y SUNAT la exige por encima de cierto monto.
        tipo_doc_cliente = venta.tipo_documento_cliente_ocasional
        numero_doc_cliente = venta.numero_documento_cliente_ocasional
        nombre_cliente = "CLIENTE VARIOS"

    return _declarar(
        db,
        tipo_operacion="VENTA",
        id_venta=venta.id_venta,
        id_pago=None,
        tipo_doc_cliente=tipo_doc_cliente,
        numero_doc_cliente=numero_doc_cliente,
        nombre_cliente=nombre_cliente,
        items=_items_de_venta(venta),
        comprobante_existente=comprobante_existente,
    )


def declarar_pago(
    pago: models.Pago, db: Session, *, comprobante_existente: models.ComprobanteElectronico | None = None
) -> models.ComprobanteElectronico | None:
    cliente = pago.cliente
    return _declarar(
        db,
        tipo_operacion="PAGO",
        id_venta=None,
        id_pago=pago.id_pago,
        tipo_doc_cliente="1" if cliente else None,
        numero_doc_cliente=cliente.dni if cliente else None,
        nombre_cliente=f"{cliente.nombres} {cliente.apellidos}" if cliente else "CLIENTE VARIOS",
        items=_items_de_pago(pago),
        comprobante_existente=comprobante_existente,
    )


def anular_comprobante(
    comprobante: models.ComprobanteElectronico,
    db: Session,
    *,
    motivo_codigo: str = "01",
    motivo_descripcion: str = "Anulación de la operación",
    nota_credito_existente: models.ComprobanteElectronico | None = None,
) -> models.ComprobanteElectronico | None:
    """Emite una Nota de Crédito que anula/corrige una Boleta ya `ACEPTADO`
    por SUNAT -- se usa para toda anulación de Venta/Pago, sin importar
    cuánto tiempo pasó desde la emisión (a diferencia de la Comunicación de
    Baja, que solo sirve dentro de una ventana de días; se descartó
    construirla por no tener ninguna referencia real verificada de su
    estructura/flujo asíncrono de ticket -- ver DA-0XX)."""
    if comprobante.tipo_documento != "BOLETA" or comprobante.estado != "ACEPTADO":
        return None
    if not _sunat_configurado():
        logger.info(
            "SUNAT no configurado; no se declara Nota de Crédito para el comprobante id=%s",
            comprobante.id_comprobante,
        )
        return None

    if comprobante.tipo_operacion == "VENTA":
        items = _items_de_venta(comprobante.venta)
        cliente = comprobante.venta.cliente
    else:
        items = _items_de_pago(comprobante.pago)
        cliente = comprobante.pago.cliente

    # Igual criterio que en _declarar(): reintentar una Nota de Crédito
    # rechazada reutiliza su propia serie-correlativo en vez de pedir una
    # nueva.
    if nota_credito_existente is not None:
        serie = nota_credito_existente.serie
        correlativo = nota_credito_existente.correlativo
    else:
        serie = config.SUNAT_SERIE_NOTA_CREDITO
        correlativo = numeracion.siguiente_correlativo(db, serie)
    id_documento_referencia = f"{comprobante.serie}-{comprobante.correlativo:08d}"

    # Se reutiliza la identificación ya declarada en la Boleta original (en
    # vez de volver a derivarla del Cliente) -- cubre también el caso de un
    # comprador ocasional de mostrador, cuyo DNI no vive en ningún Cliente.
    tipo_doc_cliente = comprobante.tipo_documento_cliente
    numero_doc_cliente = comprobante.numero_documento_cliente
    nombre_cliente = f"{cliente.nombres} {cliente.apellidos}" if cliente else "CLIENTE VARIOS"

    ahora = zona_horaria.ahora()
    xml_sin_firmar, id_documento = construir_nota_credito_xml(
        ruc_emisor=config.SUNAT_RUC,
        razon_social_emisor=config.RAZON_SOCIAL,
        serie=serie,
        correlativo=correlativo,
        fecha_emision=ahora.strftime("%Y-%m-%d"),
        hora_emision=ahora.strftime("%H:%M:%S"),
        tipo_doc_cliente=tipo_doc_cliente,
        numero_doc_cliente=numero_doc_cliente,
        nombre_cliente=nombre_cliente,
        items=items,
        id_documento_referencia=id_documento_referencia,
        motivo_codigo=motivo_codigo,
        motivo_descripcion=motivo_descripcion,
    )

    if nota_credito_existente is not None:
        nota_credito = nota_credito_existente
        nota_credito.tipo_documento_cliente = tipo_doc_cliente
        nota_credito.numero_documento_cliente = numero_doc_cliente
        nota_credito.estado = "PENDIENTE"
    else:
        nota_credito = models.ComprobanteElectronico(
            tipo_operacion=comprobante.tipo_operacion,
            id_venta=comprobante.id_venta,
            id_pago=comprobante.id_pago,
            tipo_documento="NOTA_CREDITO",
            id_comprobante_referencia=comprobante.id_comprobante,
            motivo_codigo=motivo_codigo,
            motivo_descripcion=motivo_descripcion,
            serie=serie,
            correlativo=correlativo,
            tipo_documento_cliente=tipo_doc_cliente,
            numero_documento_cliente=numero_doc_cliente,
            estado="PENDIENTE",
        )
        db.add(nota_credito)
    db.commit()
    db.refresh(nota_credito)

    try:
        xml_firmado = firmar_xml(
            xml_sin_firmar,
            config.SUNAT_LLAVE_PRIVADA_PEM.encode("utf-8"),
            config.SUNAT_CERTIFICADO_PEM.encode("utf-8"),
        )
        respuesta = cliente_soap.enviar_nota_credito(xml_firmado, id_documento)
        nota_credito.estado = "ACEPTADO" if respuesta.aceptado else "RECHAZADO"
        nota_credito.codigo_respuesta_sunat = respuesta.codigo
        nota_credito.mensaje_sunat = respuesta.mensaje
        nota_credito.fecha_envio = zona_horaria.ahora()
        nota_credito.xml_firmado = xml_firmado
        nota_credito.cdr_zip = respuesta.cdr_zip
        # La Boleta original solo se marca ANULADO cuando SUNAT de verdad
        # aceptó la corrección -- si la Nota de Crédito falla/rechaza, la
        # Boleta sigue siendo, para SUNAT, el documento válido, y debe
        # poder reintentarse (la guarda de esta función exige
        # estado == "ACEPTADO" para eso).
        if nota_credito.estado == "ACEPTADO":
            comprobante.estado = "ANULADO"
    except Exception:
        logger.exception(
            "Fallo declarando la Nota de Crédito %s-%s para el comprobante id=%s",
            serie, correlativo, comprobante.id_comprobante,
        )

    db.commit()
    return nota_credito
