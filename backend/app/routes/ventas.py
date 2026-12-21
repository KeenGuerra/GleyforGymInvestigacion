# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, HTTPException
# pyrefly: ignore [missing-import]
from fastapi.responses import Response
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session
# pyrefly: ignore [missing-import]
from sqlalchemy import func
from typing import Annotated, Optional
from datetime import datetime, date

from app.database import get_db
from app import models, schemas, zona_horaria
from app.security import obtener_usuario_actual, requerir_roles, verificar_propiedad_cliente
from app.auditoria import registrar as registrar_auditoria
from app.recibos import generar_boleta_venta, generar_nota_credito_venta
from app.facturacion_electronica.servicio import declarar_venta, anular_comprobante
from app.constants import (
    MSG_VENTA_NO_ENCONTRADA, MSG_VENTA_YA_CONFIRMADA,
    MSG_VENTA_NO_PENDIENTE, MSG_PRODUCTO_NO_ENCONTRADO,
    MSG_STOCK_INSUFICIENTE, MSG_DETALLE_VACIO, MSG_CANTIDAD_INVALIDA,
    MSG_PRODUCTO_INACTIVO, MSG_DOCUMENTO_CLIENTE_REQUERIDO,
    UMBRAL_DNI_OBLIGATORIO_BOLETA,
)

router = APIRouter(dependencies=[Depends(obtener_usuario_actual)])


@router.post(
    "/",
    response_model=schemas.VentaResponse,
    responses={
        401: {"description": "Token inválido o expirado"},
        400: {"description": "Validación de datos"},
        409: {"description": "Stock insuficiente"}
    }
)
def crear_venta(
    venta: schemas.VentaCreate,
    db: Annotated[Session, Depends(get_db)],
    usuario: dict = Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))
):
    if not venta.detalles:
        raise HTTPException(status_code=400, detail=MSG_DETALLE_VACIO)

    # Si el mismo producto aparece en varias líneas del detalle, la
    # disponibilidad de stock se valida contra el total pedido de ese
    # producto, no línea por línea (si no, dos líneas del mismo producto
    # podrían pasar la validación individualmente y dejar stock negativo).
    cantidad_pedida_por_producto: dict[int, int] = {}
    for detalle in venta.detalles:
        cantidad_pedida_por_producto[detalle.id_producto] = (
            cantidad_pedida_por_producto.get(detalle.id_producto, 0) + detalle.cantidad
        )

    subtotal_total = 0
    detalles_procesados = []

    for detalle in venta.detalles:
        if detalle.cantidad <= 0:
            raise HTTPException(status_code=400, detail=MSG_CANTIDAD_INVALIDA)

        producto = db.query(models.Producto).filter(
            models.Producto.id_producto == detalle.id_producto,
            models.Producto.estado == "ACTIVO"
        ).first()

        if not producto:
            raise HTTPException(status_code=404, detail=MSG_PRODUCTO_INACTIVO)

        inventario = db.query(models.Inventario).filter(
            models.Inventario.id_producto == detalle.id_producto
        ).first()

        stock_disponible = inventario.stock_actual if inventario else 0
        cantidad_total_producto = cantidad_pedida_por_producto[detalle.id_producto]

        if stock_disponible < cantidad_total_producto:
            raise HTTPException(
                status_code=409,
                detail=f"{MSG_STOCK_INSUFICIENTE}: {producto.nombre} (disponible: {stock_disponible})"
            )

        precio = producto.precio_venta
        sub = round(detalle.cantidad * precio, 2)
        subtotal_total += sub
        detalles_procesados.append((detalle, sub, producto, precio, inventario))

    descuento = max(0, venta.descuento)
    total = round(subtotal_total - descuento, 2)

    if total < 0:
        total = 0

    # SUNAT exige identificar al comprador (DNI) por encima de este monto --
    # si no hay Cliente registrado, el DNI ocasional es la única forma de
    # cumplirlo (ver app/facturacion_electronica/servicio.py, _declarar()).
    if (
        not venta.id_cliente
        and total > UMBRAL_DNI_OBLIGATORIO_BOLETA
        and not venta.numero_documento_cliente_ocasional
    ):
        raise HTTPException(status_code=422, detail=MSG_DOCUMENTO_CLIENTE_REQUERIDO)

    # Si se dio el número pero no el tipo, se asume DNI (catálogo 06 SUNAT)
    # -- es el único documento que un comprador ocasional de mostrador va a
    # poder dar.
    numero_doc_ocasional = None if venta.id_cliente else venta.numero_documento_cliente_ocasional
    tipo_doc_ocasional = None
    if numero_doc_ocasional:
        tipo_doc_ocasional = venta.tipo_documento_cliente_ocasional or "1"

    nueva_venta = models.Venta(
        id_cliente=venta.id_cliente,
        id_usuario=usuario.get("id_usuario"),
        subtotal=subtotal_total,
        descuento=descuento,
        total=total,
        metodo_pago=venta.metodo_pago,
        observaciones=venta.observaciones,
        tipo_documento_cliente_ocasional=tipo_doc_ocasional,
        numero_documento_cliente_ocasional=numero_doc_ocasional,
    )
    db.add(nueva_venta)
    db.flush()

    for detalle, sub, producto, precio, inventario in detalles_procesados:
        det = models.DetalleVenta(
            id_venta=nueva_venta.id_venta,
            id_producto=detalle.id_producto,
            id_lote=detalle.id_lote,
            cantidad=detalle.cantidad,
            precio_unitario=precio,
            descuento=0,
            subtotal=sub
        )
        db.add(det)

        inventario.stock_actual -= detalle.cantidad
        inventario.fecha_actualizacion = zona_horaria.ahora()

        movimiento = models.MovimientoStock(
            id_producto=detalle.id_producto,
            id_lote=detalle.id_lote,
            tipo_movimiento="SALIDA_VENTA",
            referencia_tipo="VENTA",
            referencia_id=nueva_venta.id_venta,
            cantidad=detalle.cantidad,
            costo_unitario=inventario.ultimo_costo,
            descripcion=f"Venta #{nueva_venta.id_venta} entregada en mostrador",
            id_usuario=usuario.get("id_usuario")
        )
        db.add(movimiento)

    # Venta de mostrador: el staff entrega el producto en el mismo momento
    # de cobrar, así que nace directo en ENTREGADA -- no tiene sentido
    # pedirle un segundo paso de "marcar como entregado" para algo que ya
    # entregó con sus propias manos. Distinto del flujo de la Tienda online
    # (ver aplicar_confirmacion_venta), donde sí hay una espera real entre
    # el pago y el recojo.
    nueva_venta.estado = "ENTREGADA"
    db.commit()
    db.refresh(nueva_venta)

    declarar_venta(nueva_venta, db)

    return _venta_con_detalles(db, nueva_venta)


@router.get(
    "/",
    response_model=list[schemas.VentaResponse],
    dependencies=[Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))],
    responses={401: {"description": "Token inválido o expirado"}}
)
def listar_ventas(db: Annotated[Session, Depends(get_db)], skip: int = 0, limit: int = 100):
    ventas = db.query(models.Venta).order_by(
        models.Venta.id_venta.desc()
    ).offset(skip).limit(limit).all()
    return [_venta_con_detalles(db, v) for v in ventas]


@router.get(
    "/resumen",
    response_model=schemas.ResumenVentas,
    dependencies=[Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))],
    responses={401: {"description": "Token inválido o expirado"}}
)
def resumen_ventas(db: Annotated[Session, Depends(get_db)]):
    hoy = zona_horaria.hoy()
    primer_dia_mes = hoy.replace(day=1)

    ventas_hoy = db.query(func.count(models.Venta.id_venta)).filter(
        func.date(models.Venta.fecha_venta) == hoy,
        models.Venta.estado.in_(["CONFIRMADA", "ENTREGADA"])
    ).scalar() or 0

    ingresos_hoy = db.query(func.coalesce(func.sum(models.Venta.total), 0)).filter(
        func.date(models.Venta.fecha_venta) == hoy,
        models.Venta.estado.in_(["CONFIRMADA", "ENTREGADA"])
    ).scalar() or 0

    ventas_mes = db.query(func.count(models.Venta.id_venta)).filter(
        models.Venta.fecha_venta >= primer_dia_mes,
        models.Venta.estado.in_(["CONFIRMADA", "ENTREGADA"])
    ).scalar() or 0

    ingresos_mes = db.query(func.coalesce(func.sum(models.Venta.total), 0)).filter(
        models.Venta.fecha_venta >= primer_dia_mes,
        models.Venta.estado.in_(["CONFIRMADA", "ENTREGADA"])
    ).scalar() or 0

    productos_bajo = db.query(func.count(models.Inventario.id_inventario)).filter(
        models.Inventario.stock_actual <= models.Inventario.stock_minimo
    ).scalar() or 0

    from datetime import timedelta
    fecha_limite = hoy + timedelta(days=30)
    # No cuenta los que YA vencieron (antes se contaban juntos, igual que
    # pasaba en GET /inventario/alertas/vencimiento -- ver el fix ahí).
    por_vencer = db.query(func.count(models.Lote.id_lote)).filter(
        models.Lote.fecha_vencimiento >= hoy,
        models.Lote.fecha_vencimiento <= fecha_limite,
        models.Lote.estado == "ACTIVO",
        models.Lote.cantidad > 0
    ).scalar() or 0

    return schemas.ResumenVentas(
        ventas_hoy=ventas_hoy,
        ingresos_hoy=float(ingresos_hoy),
        ventas_mes=ventas_mes,
        ingresos_mes=float(ingresos_mes),
        productos_bajo_stock=productos_bajo,
        productos_por_vencer=por_vencer
    )


@router.get(
    "/reporte",
    response_model=schemas.ReporteVentas,
    dependencies=[Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))],
    responses={401: {"description": "Token inválido o expirado"}}
)
def reporte_ventas(
    db: Annotated[Session, Depends(get_db)],
    fecha_inicio: Optional[date] = None,
    fecha_fin: Optional[date] = None,
):
    query = db.query(models.Venta).filter(
        models.Venta.estado.in_(["CONFIRMADA", "ENTREGADA"])
    )

    if fecha_inicio:
        query = query.filter(models.Venta.fecha_venta >= fecha_inicio)
    if fecha_fin:
        query = query.filter(models.Venta.fecha_venta <= fecha_fin)

    ventas = query.all()

    total_ventas = len(ventas)
    total_ingresos = sum(v.total for v in ventas)
    total_descuentos = sum(v.descuento for v in ventas)

    productos_vendidos = 0
    for venta in ventas:
        detalles = db.query(models.DetalleVenta).filter(
            models.DetalleVenta.id_venta == venta.id_venta
        ).all()
        productos_vendidos += sum(d.cantidad for d in detalles)

    return schemas.ReporteVentas(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        total_ventas=total_ventas,
        total_ingresos=total_ingresos,
        total_descuentos=total_descuentos,
        productos_vendidos=productos_vendidos
    )


@router.get(
    "/mis-pedidos",
    response_model=list[schemas.VentaResponse],
    responses={401: {"description": "Token inválido o expirado"}}
)
def mis_pedidos(
    db: Annotated[Session, Depends(get_db)],
    usuario: dict = Depends(obtener_usuario_actual)
):
    cliente = db.query(models.Cliente).filter(
        models.Cliente.id_usuario == usuario.get("id_usuario")
    ).first()

    if cliente:
        ventas = db.query(models.Venta).filter(
            models.Venta.id_cliente == cliente.id_cliente
        ).order_by(models.Venta.id_venta.desc()).all()
    else:
        ventas = db.query(models.Venta).filter(
            models.Venta.id_usuario == usuario.get("id_usuario")
        ).order_by(models.Venta.id_venta.desc()).all()

    return [_venta_con_detalles(db, v) for v in ventas]



@router.get(
    "/{id_venta}",
    response_model=schemas.VentaResponse,
    dependencies=[Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))],
    responses={
        401: {"description": "Token inválido o expirado"},
        404: {"description": "Venta no encontrada"}
    }
)
def obtener_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)]
):
    venta = db.query(models.Venta).filter(
        models.Venta.id_venta == id_venta
    ).first()

    if not venta:
        raise HTTPException(status_code=404, detail=MSG_VENTA_NO_ENCONTRADA)

    return _venta_con_detalles(db, venta)


def _comprobante_boleta_de_venta(db: Session, id_venta: int) -> models.ComprobanteElectronico | None:
    """La Boleta más reciente de la venta, sin filtrar por estado -- una
    Boleta `ANULADO` sigue siendo la Boleta real de esta venta (ver
    recibos._es_boleta_anulada()), a diferencia de una fila `PENDIENTE`/
    `RECHAZADO`, que nunca llegó a ser un documento válido."""
    return db.query(models.ComprobanteElectronico).filter(
        models.ComprobanteElectronico.id_venta == id_venta,
        models.ComprobanteElectronico.tipo_documento == "BOLETA",
        models.ComprobanteElectronico.estado.in_(["ACEPTADO", "ANULADO"]),
    ).order_by(models.ComprobanteElectronico.id_comprobante.desc()).first()


def _nota_credito_de(db: Session, comprobante: models.ComprobanteElectronico) -> models.ComprobanteElectronico | None:
    return db.query(models.ComprobanteElectronico).filter(
        models.ComprobanteElectronico.id_comprobante_referencia == comprobante.id_comprobante,
        models.ComprobanteElectronico.tipo_documento == "NOTA_CREDITO",
    ).order_by(models.ComprobanteElectronico.id_comprobante.desc()).first()


@router.get(
    "/{id_venta}/boleta",
    responses={
        401: {"description": "Token inválido o expirado"},
        403: {"description": "No puedes descargar la boleta de otro cliente"},
        404: {"description": "Venta no encontrada"},
    },
)
def descargar_boleta_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)],
    usuario_actual: Annotated[dict, Depends(obtener_usuario_actual)],
):
    venta = db.query(models.Venta).filter(models.Venta.id_venta == id_venta).first()

    if not venta:
        raise HTTPException(status_code=404, detail=MSG_VENTA_NO_ENCONTRADA)

    verificar_propiedad_cliente(usuario_actual, venta.id_cliente, db, roles_adicionales=("RECEPCIONISTA",))

    cliente = None
    if venta.id_cliente:
        cliente = db.query(models.Cliente).filter(
            models.Cliente.id_cliente == venta.id_cliente
        ).first()

    comprobante = _comprobante_boleta_de_venta(db, venta.id_venta)
    nota_credito = _nota_credito_de(db, comprobante) if comprobante else None

    pdf_bytes = generar_boleta_venta(venta, cliente, comprobante, nota_credito)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=boleta-venta-{venta.id_venta}.pdf"},
    )


@router.get(
    "/{id_venta}/nota-credito",
    responses={
        401: {"description": "Token inválido o expirado"},
        403: {"description": "No puedes descargar la nota de crédito de otro cliente"},
        404: {"description": "Venta no encontrada, o sin Nota de Crédito aceptada por SUNAT"},
    },
)
def descargar_nota_credito_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)],
    usuario_actual: Annotated[dict, Depends(obtener_usuario_actual)],
):
    venta = db.query(models.Venta).filter(models.Venta.id_venta == id_venta).first()
    if not venta:
        raise HTTPException(status_code=404, detail=MSG_VENTA_NO_ENCONTRADA)

    verificar_propiedad_cliente(usuario_actual, venta.id_cliente, db, roles_adicionales=("RECEPCIONISTA",))

    comprobante = _comprobante_boleta_de_venta(db, venta.id_venta)
    nota_credito = _nota_credito_de(db, comprobante) if comprobante else None
    if not comprobante or not nota_credito or nota_credito.estado != "ACEPTADO":
        raise HTTPException(status_code=404, detail="Esta venta no tiene una Nota de Crédito aceptada por SUNAT")

    cliente = None
    if venta.id_cliente:
        cliente = db.query(models.Cliente).filter(models.Cliente.id_cliente == venta.id_cliente).first()

    pdf_bytes = generar_nota_credito_venta(venta, cliente, comprobante, nota_credito)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=nota-credito-venta-{venta.id_venta}.pdf"},
    )


@router.get(
    "/{id_venta}/comprobante-electronico",
    response_model=schemas.ComprobanteElectronicoResponse,
    dependencies=[Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))],
    responses={
        401: {"description": "Token inválido o expirado"},
        404: {"description": "Venta no encontrada, o sin comprobante electrónico declarado"},
    },
)
def obtener_comprobante_electronico_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)],
):
    comprobante = db.query(models.ComprobanteElectronico).filter(
        models.ComprobanteElectronico.id_venta == id_venta
    ).order_by(models.ComprobanteElectronico.id_comprobante.desc()).first()

    if not comprobante:
        raise HTTPException(status_code=404, detail="Esta venta no tiene un comprobante electrónico declarado")

    return comprobante


@router.post(
    "/{id_venta}/anular",
    response_model=schemas.VentaResponse,
    responses={
        401: {"description": "Token inválido o expirado"},
        404: {"description": "Venta no encontrada"},
        409: {"description": "Venta no se puede anular"}
    }
)
def anular_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)],
    usuario: dict = Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))
):
    venta = db.query(models.Venta).filter(
        models.Venta.id_venta == id_venta
    ).first()

    if not venta:
        raise HTTPException(status_code=404, detail=MSG_VENTA_NO_ENCONTRADA)

    if venta.estado == "ANULADA":
        raise HTTPException(status_code=409, detail="La venta ya está anulada")

    if venta.estado in ("CONFIRMADA", "ENTREGADA"):
        detalles = db.query(models.DetalleVenta).filter(
            models.DetalleVenta.id_venta == id_venta
        ).all()

        for detalle in detalles:
            inventario = db.query(models.Inventario).filter(
                models.Inventario.id_producto == detalle.id_producto
            ).first()

            if inventario:
                inventario.stock_actual += detalle.cantidad
                inventario.fecha_actualizacion = zona_horaria.ahora()

            movimiento = models.MovimientoStock(
                id_producto=detalle.id_producto,
                id_lote=detalle.id_lote,
                tipo_movimiento="ENTRADA_ANULACION_VENTA",
                referencia_tipo="VENTA",
                referencia_id=venta.id_venta,
                cantidad=detalle.cantidad,
                descripcion=f"Anulación de venta #{venta.id_venta}",
                id_usuario=usuario.get("id_usuario")
            )
            db.add(movimiento)

    venta.estado = "ANULADA"
    db.commit()
    db.refresh(venta)

    registrar_auditoria(db, usuario, "ANULAR", "Venta", venta.id_venta, f"total={venta.total}")

    comprobante = db.query(models.ComprobanteElectronico).filter(
        models.ComprobanteElectronico.id_venta == venta.id_venta,
        models.ComprobanteElectronico.tipo_documento == "BOLETA",
    ).order_by(models.ComprobanteElectronico.id_comprobante.desc()).first()
    if comprobante:
        anular_comprobante(comprobante, db)

    return _venta_con_detalles(db, venta)


@router.post(
    "/solicitar",
    response_model=schemas.VentaResponse,
    responses={
        401: {"description": "Token inválido o expirado"},
        400: {"description": "Validación de datos"},
        409: {"description": "Stock insuficiente"}
    }
)
def solicitar_venta(
    venta: schemas.VentaSolicitarCreate,
    db: Annotated[Session, Depends(get_db)],
    usuario: dict = Depends(obtener_usuario_actual)
):
    if not venta.detalles:
        raise HTTPException(status_code=400, detail=MSG_DETALLE_VACIO)

    cliente = db.query(models.Cliente).filter(
        models.Cliente.id_usuario == usuario.get("id_usuario")
    ).first()

    # Sin Cliente asociado = cuenta de autoregistro público (ver
    # POST /usuarios/registro), no un socio dado de alta por el staff. Para
    # esas cuentas sí se exige correo verificado antes de comprar (evita
    # compras con correos falsos); los socios reales no se ven afectados,
    # por la decision de P-01 de no bloquearlos por esto.
    if not cliente:
        usuario_db = db.query(models.Usuario).filter(
            models.Usuario.id_usuario == usuario.get("id_usuario")
        ).first()
        if not usuario_db or not usuario_db.correo_verificado:
            raise HTTPException(
                status_code=403,
                detail="Verifica tu correo antes de comprar. Revisa tu bandeja de entrada."
            )

    # Mismo motivo que en crear_venta(): si el detalle repite un producto en
    # varias líneas, el stock se valida contra el total pedido de ese
    # producto, no línea por línea.
    cantidad_pedida_por_producto: dict[int, int] = {}
    for detalle in venta.detalles:
        cantidad_pedida_por_producto[detalle.id_producto] = (
            cantidad_pedida_por_producto.get(detalle.id_producto, 0) + detalle.cantidad
        )

    subtotal_total = 0
    detalles_procesados = []

    for detalle in venta.detalles:
        if detalle.cantidad <= 0:
            raise HTTPException(status_code=400, detail=MSG_CANTIDAD_INVALIDA)

        producto = db.query(models.Producto).filter(
            models.Producto.id_producto == detalle.id_producto,
            models.Producto.estado == "ACTIVO"
        ).first()

        if not producto:
            raise HTTPException(status_code=404, detail=MSG_PRODUCTO_INACTIVO)

        inventario = db.query(models.Inventario).filter(
            models.Inventario.id_producto == detalle.id_producto
        ).first()

        stock_disponible = inventario.stock_actual if inventario else 0
        cantidad_total_producto = cantidad_pedida_por_producto[detalle.id_producto]

        if stock_disponible < cantidad_total_producto:
            raise HTTPException(
                status_code=409,
                detail=f"{MSG_STOCK_INSUFICIENTE}: {producto.nombre} (disponible: {stock_disponible})"
            )

        precio = producto.precio_venta
        sub = round(detalle.cantidad * precio, 2)
        subtotal_total += sub
        detalles_procesados.append((detalle, sub, producto, precio))

    descuento = max(0, venta.descuento)
    total = round(subtotal_total - descuento, 2)
    if total < 0:
        total = 0

    nueva_venta = models.Venta(
        id_cliente=cliente.id_cliente if cliente else None,
        id_usuario=usuario.get("id_usuario"),
        subtotal=subtotal_total,
        descuento=descuento,
        total=total,
        metodo_pago=venta.metodo_pago,
        observaciones=venta.observaciones,
        estado="PENDIENTE"
    )
    db.add(nueva_venta)
    db.flush()

    for detalle, sub, producto, precio in detalles_procesados:
        det = models.DetalleVenta(
            id_venta=nueva_venta.id_venta,
            id_producto=detalle.id_producto,
            id_lote=detalle.id_lote,
            cantidad=detalle.cantidad,
            precio_unitario=precio,
            descuento=0,
            subtotal=sub
        )
        db.add(det)

    db.commit()
    db.refresh(nueva_venta)

    return _venta_con_detalles(db, nueva_venta)


@router.post(
    "/{id_venta}/confirmar",
    response_model=schemas.VentaResponse,
    responses={
        401: {"description": "Token inválido o expirado"},
        404: {"description": "Venta no encontrada"},
        409: {"description": "Venta no se puede confirmar"}
    }
)
def confirmar_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)],
    usuario: dict = Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))
):
    venta = db.query(models.Venta).filter(
        models.Venta.id_venta == id_venta
    ).first()

    if not venta:
        raise HTTPException(status_code=404, detail=MSG_VENTA_NO_ENCONTRADA)

    if venta.estado != "PENDIENTE":
        raise HTTPException(status_code=409, detail="Solo se pueden confirmar ventas en estado PENDIENTE")

    aplicar_confirmacion_venta(db, venta, id_usuario=usuario.get("id_usuario"))
    db.refresh(venta)

    registrar_auditoria(db, usuario, "CONFIRMAR", "Venta", venta.id_venta, f"total={venta.total}")

    return _venta_con_detalles(db, venta)


@router.post(
    "/{id_venta}/entregar",
    response_model=schemas.VentaResponse,
    dependencies=[Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA"))],
    responses={
        401: {"description": "Token inválido o expirado"},
        404: {"description": "Venta no encontrada"},
        409: {"description": "Venta no se puede marcar como entregada"},
    },
)
def entregar_venta(
    id_venta: int,
    db: Annotated[Session, Depends(get_db)],
    usuario: dict = Depends(requerir_roles("ADMIN", "ENTRENADOR", "RECEPCIONISTA")),
):
    """El staff la usa cuando el cliente pasa físicamente a recoger un
    pedido ya pagado de la Tienda online (estado CONFIRMADA). Las ventas de
    mostrador no pasan por aquí: ya nacen en ENTREGADA (ver crear_venta)."""
    venta = db.query(models.Venta).filter(
        models.Venta.id_venta == id_venta
    ).first()

    if not venta:
        raise HTTPException(status_code=404, detail=MSG_VENTA_NO_ENCONTRADA)

    if venta.estado != "CONFIRMADA":
        raise HTTPException(
            status_code=409,
            detail="Solo se pueden marcar como entregadas las ventas pagadas (CONFIRMADA)",
        )

    venta.estado = "ENTREGADA"
    db.commit()
    db.refresh(venta)

    registrar_auditoria(db, usuario, "ENTREGAR", "Venta", venta.id_venta, f"total={venta.total}")

    return _venta_con_detalles(db, venta)


def aplicar_confirmacion_venta(db: Session, venta: models.Venta, id_usuario: int | None) -> None:
    """
    Descuenta stock y registra el movimiento de inventario de una venta
    PENDIENTE -> CONFIRMADA. Se mantiene como función aparte de
    confirmar_venta() para no mezclar la validación/cambio de estado del
    endpoint con el efecto de inventario en sí.
    """
    detalles = db.query(models.DetalleVenta).filter(
        models.DetalleVenta.id_venta == venta.id_venta
    ).all()

    for detalle in detalles:
        inventario = db.query(models.Inventario).filter(
            models.Inventario.id_producto == detalle.id_producto
        ).first()

        if inventario:
            # El stock ya se validó al solicitar/crear la venta, pero pudo
            # cambiar entre ese momento y la confirmación (otra venta
            # confirmada de por medio) — se revalida aquí para no dejar
            # stock_actual negativo. Si no alcanza, el pago ya puede estar
            # hecho (confirmación vía webhook), así que no se rechaza la
            # venta: se deja el stock en 0 y se deja rastro en auditoría
            # para que el staff lo reponga/ajuste manualmente.
            if inventario.stock_actual < detalle.cantidad:
                registrar_auditoria(
                    db,
                    {"id_usuario": id_usuario} if id_usuario else None,
                    "STOCK_INSUFICIENTE_AL_CONFIRMAR",
                    "Producto",
                    detalle.id_producto,
                    f"venta={venta.id_venta}, pedido={detalle.cantidad}, disponible={inventario.stock_actual}",
                )
                inventario.stock_actual = 0
            else:
                inventario.stock_actual -= detalle.cantidad
            inventario.fecha_actualizacion = zona_horaria.ahora()

        movimiento = models.MovimientoStock(
            id_producto=detalle.id_producto,
            id_lote=detalle.id_lote,
            tipo_movimiento="SALIDA_VENTA",
            referencia_tipo="VENTA",
            referencia_id=venta.id_venta,
            cantidad=detalle.cantidad,
            costo_unitario=inventario.ultimo_costo if inventario else 0,
            descripcion=f"Venta #{venta.id_venta} confirmada",
            id_usuario=id_usuario
        )
        db.add(movimiento)

    venta.estado = "CONFIRMADA"
    db.commit()

    declarar_venta(venta, db)


def _venta_con_detalles(db: Session, venta: models.Venta) -> schemas.VentaResponse:
    detalles = db.query(models.DetalleVenta).filter(
        models.DetalleVenta.id_venta == venta.id_venta
    ).all()

    cliente = None
    if venta.id_cliente:
        cli = db.query(models.Cliente).filter(
            models.Cliente.id_cliente == venta.id_cliente
        ).first()
        cliente = f"{cli.nombres} {cli.apellidos}" if cli else None

    usuario = db.query(models.Usuario).filter(
        models.Usuario.id_usuario == venta.id_usuario
    ).first()

    detalles_resp = []
    for d in detalles:
        prod = db.query(models.Producto).filter(
            models.Producto.id_producto == d.id_producto
        ).first()
        detalles_resp.append(schemas.DetalleVentaResponse(
            id_detalle_venta=d.id_detalle_venta,
            id_venta=d.id_venta,
            id_producto=d.id_producto,
            id_lote=d.id_lote,
            cantidad=d.cantidad,
            precio_unitario=d.precio_unitario,
            descuento=d.descuento,
            subtotal=d.subtotal,
            nombre_producto=prod.nombre if prod else None
        ))

    return schemas.VentaResponse(
        id_venta=venta.id_venta,
        id_cliente=venta.id_cliente,
        id_usuario=venta.id_usuario,
        fecha_venta=venta.fecha_venta,
        subtotal=venta.subtotal,
        descuento=venta.descuento,
        total=venta.total,
        metodo_pago=venta.metodo_pago,
        estado=venta.estado,
        observaciones=venta.observaciones,
        id_transaccion_externa=venta.id_transaccion_externa,
        detalles=detalles_resp,
        nombre_cliente=cliente,
        nombre_usuario=usuario.correo if usuario else None
    )
