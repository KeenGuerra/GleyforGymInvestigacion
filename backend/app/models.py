from .database import Base
# pyrefly: ignore [missing-import]
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Boolean, Time, Text, Index, text, LargeBinary
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import relationship
from . import zona_horaria

# Constantes de llaves foráneas para evitar duplicaciones en SonarQube
FK_CLIENTES_ID_CLIENTE = "clientes.id_cliente"


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True)
    correo = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    rol = Column(String, nullable=False)  # ADMIN, ENTRENADOR, CLIENTE
    estado = Column(String, default="ACTIVO")
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)
    reset_token = Column(String(100), nullable=True)  # token de un solo uso para "olvidé mi contraseña"
    reset_token_expira = Column(DateTime, nullable=True)
    correo_verificado = Column(Boolean, default=False)
    token_verificacion = Column(String(100), nullable=True)
    token_verificacion_expira = Column(DateTime, nullable=True)

    cliente = relationship("Cliente", back_populates="usuario", uselist=False)
    entrenador = relationship("Entrenador", back_populates="usuario", uselist=False)


class Cliente(Base):
    __tablename__ = "clientes"

    id_cliente = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), unique=True, nullable=False)

    dni = Column(String(8), unique=True, index=True, nullable=False)
    nombres = Column(String, nullable=False)
    apellidos = Column(String, nullable=False)
    telefono = Column(String, nullable=True)
    fecha_nacimiento = Column(Date, nullable=True)
    sexo = Column(String, nullable=True)
    direccion = Column(String, nullable=True)

    edad = Column(Integer, nullable=True)
    peso = Column(Float, nullable=True)
    estatura = Column(Float, nullable=True)
    objetivo = Column(String, nullable=True)
    nivel = Column(String, nullable=True)
    restricciones_medicas = Column(String, nullable=True)  # códigos separados por coma, ver app.constants.RESTRICCIONES_MEDICAS
    restricciones_otras = Column(String, nullable=True)  # notas libres no cubiertas por el catálogo
    nivel_actividad = Column(String(30), nullable=True)  # ver app.constants.NIVELES_ACTIVIDAD
    restricciones_alimentarias = Column(String, nullable=True)  # códigos separados por coma, ver app.constants.RESTRICCIONES_ALIMENTARIAS
    peso_actualizado_en = Column(DateTime, nullable=True)  # se actualiza cada vez que cambia `peso`, para comparar contra Progreso

    fecha_registro = Column(DateTime, default=zona_horaria.ahora)
    estado = Column(String, default="ACTIVO")

    usuario = relationship("Usuario", back_populates="cliente")
    membresias = relationship("ClienteMembresia", back_populates="cliente")
    pagos = relationship("Pago", back_populates="cliente")
    asistencias = relationship("Asistencia", back_populates="cliente")
    progresos = relationship("Progreso", back_populates="cliente")
    rutinas = relationship("Rutina", back_populates="cliente")
    planes_nutricionales = relationship("PlanNutricional", back_populates="cliente")


class Entrenador(Base):
    __tablename__ = "entrenadores"

    id_entrenador = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), unique=True, nullable=False)

    dni = Column(String(8), unique=True, index=True, nullable=False)
    nombres = Column(String, nullable=False)
    apellidos = Column(String, nullable=False)
    telefono = Column(String, nullable=True)
    especialidad = Column(String, nullable=True)
    estado = Column(String, default="ACTIVO")

    usuario = relationship("Usuario", back_populates="entrenador")


class Membresia(Base):
    __tablename__ = "membresias"

    id_membresia = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    descripcion = Column(String, nullable=True)
    duracion_dias = Column(Integer, nullable=False)
    precio = Column(Float, nullable=False)
    beneficios = Column(String, nullable=True)  # NUEVO
    estado = Column(String, default="ACTIVO")

    cliente_membresias = relationship("ClienteMembresia", back_populates="membresia")


class ClienteMembresia(Base):
    __tablename__ = "cliente_membresias"

    id_cliente_membresia = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=False)
    id_membresia = Column(Integer, ForeignKey("membresias.id_membresia"), nullable=False)

    fecha_inicio = Column(Date, nullable=False)
    fecha_fin = Column(Date, nullable=False)
    estado = Column(String, default="ACTIVA")  # ACTIVA, PAUSADA, TERMINADA, CANCELADA

    cliente = relationship("Cliente", back_populates="membresias")
    membresia = relationship("Membresia", back_populates="cliente_membresias")
    pagos = relationship("Pago", back_populates="cliente_membresia")
    precio_asignado = Column(Float, nullable=True)

    @property
    def nombre_membresia(self):
        return self.membresia.nombre if self.membresia else None

    @property
    def monto_pagado(self):
        return round(sum(p.monto for p in self.pagos if p.estado == "PAGADO"), 2)

    @property
    def saldo_pendiente(self):
        precio = self.precio_asignado or 0
        return max(round(precio - self.monto_pagado, 2), 0)

    # Un cliente no puede tener mas de una membresia ACTIVA/PAUSADA/PENDIENTE
    # a la vez -- cierra a nivel de BD la condicion de carrera de
    # POST /cliente-membresias/comprar (ver create_db.py para la migracion
    # equivalente sobre una tabla de produccion ya existente).
    __table_args__ = (
        Index(
            "uq_cliente_membresia_activa_o_pendiente",
            "id_cliente",
            unique=True,
            sqlite_where=text("estado IN ('ACTIVA', 'PAUSADA', 'PENDIENTE')"),
            postgresql_where=text("estado IN ('ACTIVA', 'PAUSADA', 'PENDIENTE')"),
        ),
    )


class Pago(Base):
    __tablename__ = "pagos"

    id_pago = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=False)
    id_cliente_membresia = Column(Integer, ForeignKey("cliente_membresias.id_cliente_membresia"), nullable=True)

    monto = Column(Float, nullable=False)
    metodo_pago = Column(String(50), nullable=False)  # EFECTIVO, YAPE, PLIN, TRANSFERENCIA
    fecha_pago = Column(Date, nullable=False)
    estado = Column(String(30), default="PAGADO")  # PAGADO, PENDIENTE, ANULADO
    observacion = Column(String, nullable=True)
    id_transaccion_externa = Column(String(100), nullable=True)  # vestigio de la pasarela de pago eliminada; ninguna ruta lo asigna hoy
    origen = Column(String(20), nullable=True)  # STAFF (POST /pagos/) o AUTOSERVICIO (POST /cliente-membresias/comprar)

    cliente = relationship("Cliente", back_populates="pagos")
    cliente_membresia = relationship("ClienteMembresia", back_populates="pagos")


class Asistencia(Base):
    __tablename__ = "asistencias"

    id_asistencia = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=False)

    fecha = Column(Date, nullable=False)
    hora_entrada = Column(Time, nullable=False)
    hora_salida = Column(Time, nullable=True)
    observacion = Column(String, nullable=True)
    estado = Column(String, default="ACTIVO")  # ACTIVO, ANULADO (RN-024: no se borra físicamente)

    cliente = relationship("Cliente", back_populates="asistencias")


class Progreso(Base):
    __tablename__ = "progreso"

    id_progreso = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=False)

    peso = Column(Float, nullable=False)
    porcentaje_grasa = Column(Float, nullable=True)
    masa_grasa = Column(Float, nullable=True)
    masa_magra = Column(Float, nullable=True)
    medida_pecho = Column(Float, nullable=True)
    medida_cintura = Column(Float, nullable=True)
    medida_brazo_izquierdo = Column(Float, nullable=True)
    medida_brazo_derecho = Column(Float, nullable=True)
    medida_pierna_izquierda = Column(Float, nullable=True)
    medida_pierna_derecha = Column(Float, nullable=True)
    fecha_registro = Column(Date, nullable=False)
    observacion = Column(String, nullable=True)

    cliente = relationship("Cliente", back_populates="progresos")


class Rutina(Base):
    __tablename__ = "rutinas"

    id_rutina = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=False)

    nombre = Column(String, nullable=False)
    objetivo = Column(String, nullable=True)
    nivel = Column(String, nullable=True)
    descripcion = Column(String, nullable=True)
    dias_semana = Column(Integer, nullable=True)
    generada_por_ia = Column(Boolean, default=False)
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)
    estado = Column(String, default="ACTIVA")  # ACTIVA, INACTIVA

    # Revisión del entrenador (ver app.constants.ESTADOS_REVISION). Sin default
    # a nivel de columna a propósito: las filas existentes se migran a
    # "aprobada" una sola vez en create_db.py; las nuevas lo fijan en el
    # endpoint que las crea.
    estado_revision = Column(String(30), nullable=True)
    revisado_por = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_revision = Column(DateTime, nullable=True)
    observaciones_revision = Column(Text, nullable=True)
    editado_antes_revision = Column(Boolean, default=False)

    # Integración híbrida con Claude (ver app/ia/claude_client.py). NULL en
    # filas generadas antes de esta feature o creadas manualmente.
    origen_ia = Column(String(20), nullable=True)  # "claude" | "reglas_respaldo"
    modelo_ia = Column(String(50), nullable=True)  # solo si origen_ia == "claude"
    tiempo_respuesta_ms = Column(Integer, nullable=True)
    justificacion_ia = Column(Text, nullable=True)

    cliente = relationship("Cliente", back_populates="rutinas")
    ejercicios = relationship("RutinaEjercicio", back_populates="rutina")


class RutinaEjercicio(Base):
    __tablename__ = "rutina_ejercicios"

    id_rutina_ejercicio = Column(Integer, primary_key=True, index=True)
    id_rutina = Column(Integer, ForeignKey("rutinas.id_rutina"), nullable=False)
    id_ejercicio = Column(Integer, ForeignKey("ejercicios.id_ejercicio"), nullable=True)

    nombre_ejercicio = Column(String, nullable=True)
    grupo_muscular = Column(String, nullable=True)
    series = Column(Integer, nullable=True)
    repeticiones = Column(String, nullable=True)
    descanso_segundos = Column(Integer, nullable=True)
    dia_semana = Column(String, nullable=True)
    orden = Column(Integer, nullable=True)

    rutina = relationship("Rutina", back_populates="ejercicios")
    ejercicio = relationship("Ejercicio", back_populates="rutina_ejercicios")


class PlanNutricional(Base):
    __tablename__ = "planes_nutricionales"

    id_plan = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=False)

    objetivo = Column(String, nullable=True)
    calorias_diarias = Column(Integer, nullable=True)  # calorías OBJETIVO (Mifflin-St Jeor)
    proteinas = Column(Integer, nullable=True)  # proteínas OBJETIVO (g)
    carbohidratos = Column(Integer, nullable=True)  # carbohidratos OBJETIVO (g)
    grasas = Column(Integer, nullable=True)  # grasas OBJETIVO (g)
    calorias_reales = Column(Integer, nullable=True)  # suma real de las comidas asignadas
    proteinas_reales = Column(Integer, nullable=True)
    carbohidratos_reales = Column(Integer, nullable=True)
    grasas_reales = Column(Integer, nullable=True)
    restricciones = Column(String, nullable=True)
    generada_por_ia = Column(Boolean, default=False)
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)
    estado = Column(String, default="ACTIVO")

    # Revisión del entrenador (mismo mecanismo que Rutina, ver ahí el comentario).
    estado_revision = Column(String(30), nullable=True)
    revisado_por = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_revision = Column(DateTime, nullable=True)
    observaciones_revision = Column(Text, nullable=True)
    editado_antes_revision = Column(Boolean, default=False)

    # Uso del progreso del cliente para ajustar las calorías (ver app.ia.nutricion).
    fuente_peso = Column(String(20), nullable=True)  # "cliente" | "progreso"
    peso_usado = Column(Float, nullable=True)
    ajuste_tendencia_kcal = Column(Integer, default=0)
    justificacion_ajuste = Column(Text, nullable=True)

    # Integración híbrida con Claude (ver app/ia/claude_client.py). NULL en
    # filas generadas antes de esta feature o creadas manualmente.
    origen_ia = Column(String(20), nullable=True)  # "claude" | "reglas_respaldo"
    modelo_ia = Column(String(50), nullable=True)  # solo si origen_ia == "claude"
    tiempo_respuesta_ms = Column(Integer, nullable=True)
    justificacion_ia = Column(Text, nullable=True)

    cliente = relationship("Cliente", back_populates="planes_nutricionales")
    comidas = relationship("PlanComida", back_populates="plan")


class PlanComida(Base):
    __tablename__ = "plan_comidas"

    id_comida = Column(Integer, primary_key=True, index=True)
    id_plan = Column(Integer, ForeignKey("planes_nutricionales.id_plan"), nullable=False)

    tipo_comida = Column(String, nullable=False)
    descripcion = Column(String, nullable=False)
    calorias_aprox = Column(Integer, nullable=True)
    hora_recomendada = Column(String, nullable=True)
    id_comida_catalogo = Column(Integer, ForeignKey("comidas.id_comida_catalogo"), nullable=True)  # trazabilidad al alimento de origen, para verificar restricciones (F-09)

    plan = relationship("PlanNutricional", back_populates="comidas")


class Ejercicio(Base):
    __tablename__ = "ejercicios"

    id_ejercicio = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    grupo_muscular = Column(String(50), nullable=False)
    nivel = Column(String(50), nullable=False)
    objetivo = Column(String(100), nullable=True)
    descripcion = Column(Text, nullable=True)
    instrucciones = Column(Text, nullable=True)
    video_url = Column(Text, nullable=True)
    cloudinary_public_id = Column(String(255), nullable=True)
    # Imagen fija de referencia (ej. foto de la postura del ejercicio), para
    # usar en el PDF de la rutina -- un PDF no reproduce el video, y un GIF
    # ahí se vería como una sola imagen fija de todas formas.
    imagen_referencial_url = Column(Text, nullable=True)
    cloudinary_public_id_imagen = Column(String(255), nullable=True)
    estado = Column(String(20), default="ACTIVO")
    restricciones = Column(String, nullable=True)  # códigos de app.constants.RESTRICCIONES_MEDICAS que este ejercicio puede agravar (ej. RODILLA)

    rutina_ejercicios = relationship("RutinaEjercicio", back_populates="ejercicio")


class Comida(Base):
    __tablename__ = "comidas"

    id_comida_catalogo = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    tipo_comida = Column(String, nullable=False)
    descripcion = Column(String, nullable=True)

    calorias = Column(Integer, nullable=True)
    proteinas = Column(Integer, nullable=True)
    carbohidratos = Column(Integer, nullable=True)
    grasas = Column(Integer, nullable=True)

    objetivo = Column(String, nullable=True)
    estado = Column(String, default="ACTIVO")
    restricciones = Column(String, nullable=True)  # códigos de app.constants.RESTRICCIONES_ALIMENTARIAS que este alimento viola


# =========================
# GESTIÓN COMERCIAL
# =========================

class Categoria(Base):
    __tablename__ = "categorias"

    id_categoria = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    descripcion = Column(Text, nullable=True)
    estado = Column(String(20), default="ACTIVO")
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)

    productos = relationship("Producto", back_populates="categoria")


class Producto(Base):
    __tablename__ = "productos"

    id_producto = Column(Integer, primary_key=True, index=True)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), nullable=True)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(Text, nullable=True)
    imagen_url = Column(Text, nullable=True)
    cloudinary_public_id = Column(String(255), nullable=True)
    # Código EAN/UPC (o uno propio, si el producto no trae uno de fábrica)
    # para que un lector de código de barras USB/Bluetooth (que escribe el
    # código como si fuera un teclado) lo agregue directo a una venta o
    # compra, sin tener que buscarlo manualmente en el selector.
    codigo_barras = Column(String(50), unique=True, nullable=True, index=True)
    precio_compra = Column(Float, nullable=False, default=0)
    precio_venta = Column(Float, nullable=False, default=0)
    unidad_medida = Column(String(30), nullable=False, default="UNIDAD")
    stock_minimo = Column(Float, nullable=False, default=0)
    controla_lote = Column(Boolean, default=False)
    controla_vencimiento = Column(Boolean, default=False)
    # Algunos productos (ej. una gaseosa de S/1) solo se venden en el
    # mostrador y no tiene sentido ofrecerlos en la Tienda online -- este
    # campo no afecta el listado del staff (Productos.jsx/Ventas.jsx), solo
    # GET /productos/disponibles cuando lo consulta alguien que no es staff.
    visible_tienda = Column(Boolean, default=True, nullable=False)
    estado = Column(String(20), default="ACTIVO")
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)

    categoria = relationship("Categoria", back_populates="productos")
    inventario = relationship("Inventario", back_populates="producto", uselist=False)
    lotes = relationship("Lote", back_populates="producto")
    movimientos = relationship("MovimientoStock", back_populates="producto")
    detalle_compras = relationship("DetalleCompra", back_populates="producto")
    detalle_ventas = relationship("DetalleVenta", back_populates="producto")


class Proveedor(Base):
    __tablename__ = "proveedores"

    id_proveedor = Column(Integer, primary_key=True, index=True)
    razon_social = Column(String(150), nullable=False)
    ruc = Column(String(20), nullable=True)
    telefono = Column(String(20), nullable=True)
    correo = Column(String(100), nullable=True)
    direccion = Column(String(200), nullable=True)
    contacto = Column(String(100), nullable=True)
    estado = Column(String(20), default="ACTIVO")
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)

    compras = relationship("Compra", back_populates="proveedor")


class Compra(Base):
    __tablename__ = "compras"

    id_compra = Column(Integer, primary_key=True, index=True)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id_proveedor"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_compra = Column(DateTime, default=zona_horaria.ahora)
    subtotal = Column(Float, nullable=False, default=0)
    igv = Column(Float, nullable=False, default=0)
    total = Column(Float, nullable=False, default=0)
    estado = Column(String(20), default="PENDIENTE")  # PENDIENTE, CONFIRMADA, ANULADA
    observaciones = Column(Text, nullable=True)
    created_at = Column(DateTime, default=zona_horaria.ahora)
    updated_at = Column(DateTime, default=zona_horaria.ahora, onupdate=zona_horaria.ahora)

    proveedor = relationship("Proveedor", back_populates="compras")
    usuario = relationship("Usuario")
    detalles = relationship("DetalleCompra", back_populates="compra", cascade="all, delete-orphan")


class DetalleCompra(Base):
    __tablename__ = "detalle_compras"

    id_detalle_compra = Column(Integer, primary_key=True, index=True)
    id_compra = Column(Integer, ForeignKey("compras.id_compra"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    cantidad = Column(Float, nullable=False)
    precio_unitario = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False, default=0)

    compra = relationship("Compra", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalle_compras")


class Inventario(Base):
    __tablename__ = "inventario"

    id_inventario = Column(Integer, primary_key=True, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), unique=True, nullable=False)
    stock_actual = Column(Float, nullable=False, default=0)
    stock_minimo = Column(Float, nullable=False, default=0)
    ultimo_costo = Column(Float, nullable=True)
    fecha_actualizacion = Column(DateTime, default=zona_horaria.ahora, onupdate=zona_horaria.ahora)

    producto = relationship("Producto", back_populates="inventario")


class Lote(Base):
    __tablename__ = "lotes"

    id_lote = Column(Integer, primary_key=True, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    numero_lote = Column(String(50), nullable=False)
    cantidad = Column(Float, nullable=False, default=0)
    fecha_vencimiento = Column(Date, nullable=True)
    fecha_ingreso = Column(DateTime, default=zona_horaria.ahora)
    estado = Column(String(20), default="ACTIVO")  # ACTIVO, VENCIDO, AGOTADO

    producto = relationship("Producto", back_populates="lotes")
    movimientos = relationship("MovimientoStock", back_populates="lote")


class MovimientoStock(Base):
    __tablename__ = "movimientos_stock"

    id_movimiento = Column(Integer, primary_key=True, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    id_lote = Column(Integer, ForeignKey("lotes.id_lote"), nullable=True)
    tipo_movimiento = Column(String(30), nullable=False)  # ENTRADA (stock inicial), ENTRADA_COMPRA, SALIDA_VENTA, ENTRADA_ANULACION_VENTA, SALIDA_ANULACION_COMPRA, AJUSTE
    referencia_tipo = Column(String(30), nullable=True)  # COMPRA, VENTA, AJUSTE
    referencia_id = Column(Integer, nullable=True)
    cantidad = Column(Float, nullable=False)
    costo_unitario = Column(Float, nullable=True)
    descripcion = Column(Text, nullable=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_movimiento = Column(DateTime, default=zona_horaria.ahora)

    producto = relationship("Producto", back_populates="movimientos")
    lote = relationship("Lote", back_populates="movimientos")
    usuario = relationship("Usuario")


class Venta(Base):
    __tablename__ = "ventas"

    id_venta = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey(FK_CLIENTES_ID_CLIENTE), nullable=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_venta = Column(DateTime, default=zona_horaria.ahora)
    subtotal = Column(Float, nullable=False, default=0)
    descuento = Column(Float, nullable=False, default=0)
    total = Column(Float, nullable=False, default=0)
    metodo_pago = Column(String(50), nullable=False, default="EFECTIVO")
    # PENDIENTE (online, sin pagar) -> CONFIRMADA (pagada, pendiente de
    # recojo en el gimnasio -- solo aplica a ventas de la Tienda online) ->
    # ENTREGADA (ya se la llevó) -> ANULADA. Una venta de mostrador
    # (POST /ventas/, el staff entrega en el momento) nace directo en
    # ENTREGADA, sin pasar por CONFIRMADA.
    estado = Column(String(20), default="PENDIENTE")  # PENDIENTE, CONFIRMADA, ENTREGADA, ANULADA
    observaciones = Column(Text, nullable=True)
    id_transaccion_externa = Column(String(100), nullable=True)  # vestigio de la pasarela de pago eliminada; ninguna ruta lo asigna hoy

    # Documento del comprador ocasional (sin Cliente registrado) para la
    # Boleta electronica -- SUNAT exige identificarlo cuando el total supera
    # S/700 (ver app/facturacion_electronica/servicio.py, _declarar()). No
    # aplica si la venta ya tiene id_cliente: ahi se usa Cliente.dni.
    tipo_documento_cliente_ocasional = Column(String(10), nullable=True)  # "1" = DNI, catalogo 06 SUNAT
    numero_documento_cliente_ocasional = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=zona_horaria.ahora)
    updated_at = Column(DateTime, default=zona_horaria.ahora, onupdate=zona_horaria.ahora)

    cliente = relationship("Cliente")
    usuario = relationship("Usuario")
    detalles = relationship("DetalleVenta", back_populates="venta", cascade="all, delete-orphan")


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"

    id_detalle_venta = Column(Integer, primary_key=True, index=True)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    id_lote = Column(Integer, ForeignKey("lotes.id_lote"), nullable=True)
    cantidad = Column(Float, nullable=False)
    precio_unitario = Column(Float, nullable=False)
    descuento = Column(Float, nullable=False, default=0)
    subtotal = Column(Float, nullable=False, default=0)

    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalle_ventas")
    lote = relationship("Lote")


class RegistroAuditoria(Base):
    """RN-039 / RF-165: trazabilidad de operaciones críticas (dinero y accesos)."""
    __tablename__ = "registros_auditoria"

    id_registro = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    correo_usuario = Column(String, nullable=True)  # copia al momento del evento, sobrevive si el usuario cambia de correo
    accion = Column(String(30), nullable=False)  # CREAR, EDITAR, ANULAR, CONFIRMAR, LOGIN_FALLIDO...
    entidad = Column(String(50), nullable=False)  # "Usuario", "Pago", "ClienteMembresia", "Venta", "Compra"...
    id_entidad = Column(Integer, nullable=True)
    detalle = Column(String, nullable=True)
    fecha = Column(DateTime, default=zona_horaria.ahora)

    usuario = relationship("Usuario")


class RegistroTiempoSistema(Base):
    """Instrumentación para el indicador I4 (comportamiento en el tiempo) de
    la tesis: tiempo de respuesta del sistema en sus operaciones de registro,
    consulta y generación, medido por el middleware de app/main.py. No mide
    tiempo de proceso humano (eso se cronometra a mano en el postest para ser
    comparable con el pretest manual, ver I10/I11/I13/I14/I17/I18)."""
    __tablename__ = "registro_tiempos_sistema"

    id_registro = Column(Integer, primary_key=True, index=True)
    metodo = Column(String(10), nullable=False)
    ruta = Column(String(200), nullable=False)
    modulo = Column(String(50), nullable=False)
    duracion_ms = Column(Float, nullable=False)
    fecha = Column(DateTime, default=zona_horaria.ahora)


class EnvioWhatsApp(Base):
    """Registro de qué aviso por WhatsApp (tipo libre: VENCIMIENTO,
    SALDO_PENDIENTE, FERIADO, CUMPLEANOS, BIENVENIDA, INACTIVIDAD) se le
    mandó a qué cliente y cuándo -- el envío real sigue siendo manual (un
    link wa.me por persona, ver Reportes.jsx), esto solo evita que el staff
    le mande el mismo aviso dos veces el mismo día sin darse cuenta al
    recorrer una lista larga."""
    __tablename__ = "envios_whatsapp"

    id_envio = Column(Integer, primary_key=True, index=True)
    id_cliente = Column(Integer, ForeignKey("clientes.id_cliente"), nullable=False)
    tipo = Column(String(30), nullable=False)
    fecha_envio = Column(DateTime, default=zona_horaria.ahora)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)


class ConteoInventario(Base):
    """Conteo físico de inventario (soporta la ficha F-16, indicador I16:
    exactitud del inventario). Cada conteo guarda, por producto, el stock que
    tenía el sistema en ese momento y el stock que el staff contó físicamente."""
    __tablename__ = "conteos_inventario"

    id_conteo = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha = Column(DateTime, default=zona_horaria.ahora)
    observaciones = Column(Text, nullable=True)

    usuario = relationship("Usuario")
    detalles = relationship(
        "DetalleConteoInventario", back_populates="conteo", cascade="all, delete-orphan"
    )


class DetalleConteoInventario(Base):
    __tablename__ = "detalle_conteos_inventario"

    id_detalle_conteo = Column(Integer, primary_key=True, index=True)
    id_conteo = Column(Integer, ForeignKey("conteos_inventario.id_conteo"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    stock_sistema = Column(Float, nullable=False)
    stock_fisico = Column(Float, nullable=False)
    diferencia = Column(Float, nullable=False)  # stock_sistema - stock_fisico

    conteo = relationship("ConteoInventario", back_populates="detalles")
    producto = relationship("Producto")


class Aviso(Base):
    """Avisos/horarios/comunicados públicos. Antes Avisos.jsx era 100%
    contenido estático hardcodeado en el frontend."""
    __tablename__ = "avisos"

    id_aviso = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(150), nullable=False)
    contenido = Column(Text, nullable=False)
    tipo = Column(String(30), default="COMUNICADO")  # HORARIO, COACHES, BAILE, COMUNICADO, EVENTO
    fecha_evento = Column(Date, nullable=True)  # solo aplica si tipo=EVENTO
    estado = Column(String, default="ACTIVO")
    fecha_creacion = Column(DateTime, default=zona_horaria.ahora)
    imagen_url = Column(Text, nullable=True)
    cloudinary_public_id = Column(String(255), nullable=True)


class ConfiguracionSitio(Base):
    """Fila única (id=1) con los datos de contacto/redes sociales/logo que
    se muestran en la página pública -- antes estaban escritos a mano en
    Inicio.jsx y cambiarlos exigía tocar código y volver a desplegar. No
    confundir con RUC_EMPRESA/RAZON_SOCIAL (backend/app/config.py): esos son
    datos legales del comprobante de pago, no de la landing pública."""
    __tablename__ = "configuracion_sitio"

    id = Column(Integer, primary_key=True)
    telefono = Column(String(30), nullable=True)
    email = Column(String(100), nullable=True)
    direccion = Column(String(200), nullable=True)
    facebook_url = Column(Text, nullable=True)
    instagram_url = Column(Text, nullable=True)
    tiktok_url = Column(Text, nullable=True)
    whatsapp_numero = Column(String(30), nullable=True)
    mapa_embed_url = Column(Text, nullable=True)
    logo_url = Column(Text, nullable=True)
    cloudinary_public_id_logo = Column(String(255), nullable=True)


class SerieComprobante(Base):
    """Correlativo vigente de una serie de comprobante electronico (ej.
    "B001" para Boleta). Fila por serie, incrementada atomicamente por
    `app/facturacion_electronica/numeracion.py` (UPDATE ... RETURNING, no
    leer-luego-escribir) para evitar que dos ventas casi simultaneas reciban
    el mismo correlativo -- mismo problema que ya resolvio el indice unico
    de ClienteMembresia, aqui resuelto a nivel de fila en vez de constraint."""
    __tablename__ = "series_comprobante"

    serie = Column(String(10), primary_key=True)
    correlativo_actual = Column(Integer, nullable=False, default=0)


class ComprobanteElectronico(Base):
    """Una fila por intento de declarar una Boleta de venta electronica
    ante SUNAT, a partir de una Venta o un Pago ya confirmados (ver
    docs/07_Gestion_Proyecto/Pendientes.md P-24). No reemplaza el PDF
    interno que ya genera `recibos.py` -- convive con el, como respaldo
    visual."""
    __tablename__ = "comprobantes_electronicos"
    __table_args__ = (
        Index("ix_comprobantes_serie_correlativo", "serie", "correlativo", unique=True),
    )

    id_comprobante = Column(Integer, primary_key=True, index=True)
    tipo_operacion = Column(String(10), nullable=False)  # VENTA, PAGO
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=True)
    id_pago = Column(Integer, ForeignKey("pagos.id_pago"), nullable=True)

    # BOLETA (tipo SUNAT 03) o NOTA_CREDITO (tipo SUNAT 07). Una Nota de
    # Credito referencia la Boleta que esta corrigiendo/anulando via
    # id_comprobante_referencia -- ver app/facturacion_electronica/servicio.py,
    # anular_comprobante().
    tipo_documento = Column(String(20), nullable=False, default="BOLETA")
    id_comprobante_referencia = Column(Integer, ForeignKey("comprobantes_electronicos.id_comprobante"), nullable=True)
    motivo_codigo = Column(String(5), nullable=True)  # catalogo 09 SUNAT (ej. "01" = anulacion de la operacion)
    motivo_descripcion = Column(String(200), nullable=True)

    serie = Column(String(10), nullable=False)
    correlativo = Column(Integer, nullable=False)

    tipo_documento_cliente = Column(String(10), nullable=True)  # "1" = DNI (catalogo 06 SUNAT), None = sin documento
    numero_documento_cliente = Column(String(20), nullable=True)

    estado = Column(String(20), default="PENDIENTE")  # PENDIENTE, ACEPTADO, RECHAZADO, ANULADO
    codigo_respuesta_sunat = Column(String(10), nullable=True)
    mensaje_sunat = Column(Text, nullable=True)

    # Respaldo de lo enviado/recibido con SUNAT -- se debe conservar como
    # prueba de la operacion. xml_firmado es el XML tal cual se envio;
    # cdr_zip es el .zip de respuesta tal cual lo devolvio SUNAT (el CDR
    # esta adentro, comprimido).
    xml_firmado = Column(Text, nullable=True)
    cdr_zip = Column(LargeBinary, nullable=True)

    fecha_emision = Column(DateTime, default=zona_horaria.ahora)
    fecha_envio = Column(DateTime, nullable=True)

    venta = relationship("Venta")
    pago = relationship("Pago")
    comprobante_referencia = relationship("ComprobanteElectronico", remote_side=[id_comprobante])