# pyrefly: ignore [missing-import]
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import date, datetime, time
from typing import Optional, List, Literal


# =========================
# TIPOS / ESTADOS
# =========================

RolUsuario = Literal["ADMIN", "ENTRENADOR", "RECEPCIONISTA", "CLIENTE"]
EstadoUsuario = Literal["ACTIVO", "INACTIVO"]

EstadoGeneral = Literal["ACTIVO", "INACTIVO"]
EstadoRutina = Literal["ACTIVA", "INACTIVA"]
EstadoClienteMembresia = Literal["ACTIVA", "PAUSADA", "TERMINADA", "CANCELADA", "PENDIENTE"]
EstadoRevision = Literal["pendiente", "aprobada", "aprobada_con_cambios", "rechazada"]

MetodoPago = Literal["EFECTIVO", "YAPE", "PLIN", "TRANSFERENCIA"]
EstadoPago = Literal["PAGADO", "PENDIENTE", "ANULADO"]


# =========================
# USUARIOS
# =========================

class UsuarioBase(BaseModel):
    correo: EmailStr
    rol: RolUsuario


class UsuarioCreate(UsuarioBase):
    password: str = Field(min_length=6)


class UsuarioRegistroPublico(BaseModel):
    """Registro público de autoservicio (ver POST /usuarios/registro) — a
    diferencia de UsuarioCreate, nunca acepta `rol`: el backend siempre lo
    fuerza a CLIENTE, para que nadie pueda autoregistrarse como ADMIN."""
    correo: EmailStr
    password: str = Field(min_length=6)


class UsuarioUpdate(BaseModel):
    correo: Optional[EmailStr] = None
    rol: Optional[RolUsuario] = None
    estado: Optional[EstadoUsuario] = None


class UsuarioResponse(UsuarioBase):
    id_usuario: int
    estado: EstadoUsuario
    fecha_creacion: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    correo: EmailStr
    password: str


class SolicitarResetRequest(BaseModel):
    correo: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password_nueva: str = Field(min_length=6)


class VerificarCorreoRequest(BaseModel):
    token: str


class CambiarPasswordRequest(BaseModel):
    password_actual: str
    password_nueva: str = Field(min_length=6)


class ResetPasswordAdminRequest(BaseModel):
    password_nueva: str = Field(min_length=6)


# =========================
# CLIENTES
# =========================

class ClienteBase(BaseModel):
    dni: str
    nombres: str
    apellidos: str
    telefono: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    direccion: Optional[str] = None
    edad: Optional[int] = None
    peso: Optional[float] = None
    estatura: Optional[float] = None
    objetivo: Optional[str] = None
    nivel: Optional[str] = None
    restricciones_medicas: Optional[str] = None  # códigos separados por coma, ver constants.RESTRICCIONES_MEDICAS
    restricciones_otras: Optional[str] = None
    nivel_actividad: Optional[str] = None  # ver constants.NIVELES_ACTIVIDAD
    restricciones_alimentarias: Optional[str] = None  # códigos separados por coma, ver constants.RESTRICCIONES_ALIMENTARIAS


class ClienteCreate(ClienteBase):
    correo: EmailStr
    # Opcional: si el correo ya pertenece a una cuenta de autoregistro
    # público sin perfil de socio (ver POST /usuarios/registro), se reusa
    # esa cuenta y su contraseña tal cual, sin pedir una nueva aquí.
    password: Optional[str] = Field(default=None, min_length=6)


class ClienteUpdate(BaseModel):
    dni: Optional[str] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    telefono: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    direccion: Optional[str] = None
    edad: Optional[int] = None
    peso: Optional[float] = None
    estatura: Optional[float] = None
    objetivo: Optional[str] = None
    nivel: Optional[str] = None
    restricciones_medicas: Optional[str] = None
    restricciones_otras: Optional[str] = None
    nivel_actividad: Optional[str] = None
    restricciones_alimentarias: Optional[str] = None
    estado: Optional[EstadoUsuario] = None


class ClienteResponse(ClienteBase):
    id_cliente: int
    id_usuario: int
    estado: EstadoUsuario
    fecha_registro: datetime
    peso_actualizado_en: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ClienteConCorreoResponse(ClienteResponse):
    correo: Optional[EmailStr] = None


# =========================
# ENTRENADORES
# =========================

class EntrenadorBase(BaseModel):
    dni: str
    nombres: str
    apellidos: str
    telefono: Optional[str] = None
    especialidad: Optional[str] = None


class EntrenadorCreate(EntrenadorBase):
    correo: EmailStr
    password: str = Field(min_length=6)


class EntrenadorUpdate(BaseModel):
    dni: Optional[str] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    telefono: Optional[str] = None
    especialidad: Optional[str] = None
    estado: Optional[EstadoUsuario] = None


class EntrenadorResponse(EntrenadorBase):
    id_entrenador: int
    id_usuario: int
    estado: EstadoUsuario

    model_config = ConfigDict(from_attributes=True)


# =========================
# MEMBRESÍAS
# =========================

class MembresiaBase(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    duracion_dias: int
    precio: float
    beneficios: Optional[str] = None
    estado: EstadoGeneral = "ACTIVO"


class MembresiaCreate(MembresiaBase):
    pass


class MembresiaUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    duracion_dias: Optional[int] = None
    precio: Optional[float] = None
    beneficios: Optional[str] = None
    estado: Optional[EstadoGeneral] = None


class MembresiaResponse(MembresiaBase):
    id_membresia: int

    model_config = ConfigDict(from_attributes=True)


# =========================
# CLIENTE MEMBRESÍAS
# =========================

class ClienteMembresiaCreate(BaseModel):
    id_cliente: int
    id_membresia: int
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    estado: EstadoClienteMembresia = "ACTIVA"


class ClienteMembresiaComprarCreate(BaseModel):
    """Compra de membresía por el propio cliente (id_cliente se deriva del
    token, igual que VentaSolicitarCreate frente a VentaCreate)."""
    id_membresia: int


class ClienteMembresiaUpdate(BaseModel):
    id_membresia: Optional[int] = None
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    estado: Optional[EstadoClienteMembresia] = None


class ClienteMembresiaResponse(BaseModel):
    id_cliente_membresia: int
    id_cliente: int
    id_membresia: int
    fecha_inicio: date
    fecha_fin: date
    estado: EstadoClienteMembresia
    precio_asignado: Optional[float] = None
    nombre_membresia: Optional[str] = None
    monto_pagado: float = 0
    saldo_pendiente: float = 0

    model_config = ConfigDict(from_attributes=True)


# =========================
# PAGOS
# =========================

class PagoCreate(BaseModel):
    id_cliente: int
    id_cliente_membresia: int  # RN-021: todo pago debe estar asociado a una membresía asignada
    monto: float
    metodo_pago: MetodoPago
    fecha_pago: date
    estado: EstadoPago = "PAGADO"
    observacion: Optional[str] = None


class PagoUpdate(BaseModel):
    id_cliente_membresia: Optional[int] = None
    monto: Optional[float] = None
    metodo_pago: Optional[MetodoPago] = None
    fecha_pago: Optional[date] = None
    estado: Optional[EstadoPago] = None
    observacion: Optional[str] = None


class PagoResponse(PagoCreate):
    id_pago: int
    id_transaccion_externa: Optional[str] = None
    origen: Optional[str] = None  # "STAFF" o "AUTOSERVICIO", ver models.Pago.origen

    # Se leen como str (no MetodoPago/EstadoPago) porque un pago antiguo
    # puede tener un valor de la epoca de Culqi (ej. metodo_pago=TARJETA)
    # que ya no es valido para crear/editar pagos pero sigue existiendo en
    # la base real -- restringir el tipo tambien en la lectura rompia el
    # listado completo (ResponseValidationError) en cuanto apareciera uno.
    metodo_pago: str
    estado: str

    model_config = ConfigDict(from_attributes=True)


# =========================
# ASISTENCIAS
# =========================

class AsistenciaCreate(BaseModel):
    id_cliente: int
    fecha: date
    hora_entrada: time
    hora_salida: Optional[time] = None
    observacion: Optional[str] = None


class AsistenciaUpdate(BaseModel):
    fecha: Optional[date] = None
    hora_entrada: Optional[time] = None
    hora_salida: Optional[time] = None
    observacion: Optional[str] = None


class AsistenciaResponse(AsistenciaCreate):
    id_asistencia: int
    estado: str = "ACTIVO"

    model_config = ConfigDict(from_attributes=True)


# =========================
# PROGRESO
# =========================

class ProgresoCreate(BaseModel):
    id_cliente: int
    peso: float
    porcentaje_grasa: Optional[float] = None

    medida_pecho: Optional[float] = None
    medida_cintura: Optional[float] = None

    medida_brazo_izquierdo: Optional[float] = None
    medida_brazo_derecho: Optional[float] = None

    medida_pierna_izquierda: Optional[float] = None
    medida_pierna_derecha: Optional[float] = None

    fecha_registro: date
    observacion: Optional[str] = None


class ProgresoUpdate(BaseModel):
    peso: Optional[float] = None
    porcentaje_grasa: Optional[float] = None

    medida_pecho: Optional[float] = None
    medida_cintura: Optional[float] = None

    medida_brazo_izquierdo: Optional[float] = None
    medida_brazo_derecho: Optional[float] = None

    medida_pierna_izquierda: Optional[float] = None
    medida_pierna_derecha: Optional[float] = None

    fecha_registro: Optional[date] = None
    observacion: Optional[str] = None


class ProgresoResponse(ProgresoCreate):
    id_progreso: int
    masa_grasa: Optional[float] = None
    masa_magra: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# RUTINAS
# =========================

class RutinaCreate(BaseModel):
    id_cliente: int
    nombre: str
    objetivo: Optional[str] = None
    nivel: Optional[str] = None
    descripcion: Optional[str] = None
    dias_semana: Optional[int] = None
    generada_por_ia: bool = False
    estado: EstadoRutina = "ACTIVA"


class RutinaUpdate(BaseModel):
    nombre: Optional[str] = None
    objetivo: Optional[str] = None
    nivel: Optional[str] = None
    descripcion: Optional[str] = None
    dias_semana: Optional[int] = None
    generada_por_ia: Optional[bool] = None
    estado: Optional[EstadoRutina] = None
    observaciones_revision: Optional[str] = None  # nota del entrenador al editar una rutina pendiente de revisión


class RutinaResponse(RutinaCreate):
    id_rutina: int
    fecha_creacion: datetime
    estado_revision: Optional[EstadoRevision] = None
    revisado_por: Optional[int] = None
    fecha_revision: Optional[datetime] = None
    observaciones_revision: Optional[str] = None
    editado_antes_revision: bool = False
    origen_ia: Optional[str] = None
    modelo_ia: Optional[str] = None
    tiempo_respuesta_ms: Optional[int] = None
    justificacion_ia: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RutinaEjercicioCreate(BaseModel):
    id_rutina: int
    id_ejercicio: Optional[int] = None
    nombre_ejercicio: str
    grupo_muscular: Optional[str] = None
    series: Optional[int] = None
    repeticiones: Optional[str] = None
    descanso_segundos: Optional[int] = None
    dia_semana: Optional[str] = None
    orden: Optional[int] = None


class RutinaEjercicioResponse(RutinaEjercicioCreate):
    id_rutina_ejercicio: int

    model_config = ConfigDict(from_attributes=True)


class RutinaEjercicioItem(BaseModel):
    """Un ítem de la lista enviada a PUT /rutinas/{id}/ejercicios — igual que
    RutinaEjercicioCreate pero sin id_rutina (ya va en la URL)."""
    id_ejercicio: Optional[int] = None
    nombre_ejercicio: str
    grupo_muscular: Optional[str] = None
    series: Optional[int] = None
    repeticiones: Optional[str] = None
    descanso_segundos: Optional[int] = None
    dia_semana: Optional[str] = None
    orden: Optional[int] = None


class ActualizarEjerciciosRutinaRequest(BaseModel):
    ejercicios: List[RutinaEjercicioItem]
    observaciones_revision: Optional[str] = None


class AprobarRevisionResponse(BaseModel):
    mensaje: str
    estado_revision: EstadoRevision


class RechazarRevisionRequest(BaseModel):
    motivo: str = Field(min_length=1)


# =========================
# NUTRICIÓN
# =========================

class PlanComidaCreate(BaseModel):
    id_plan: int
    tipo_comida: str
    descripcion: str
    calorias_aprox: Optional[int] = None
    hora_recomendada: Optional[str] = None
    id_comida_catalogo: Optional[int] = None


class PlanComidaResponse(PlanComidaCreate):
    id_comida: int

    model_config = ConfigDict(from_attributes=True)


class PlanNutricionalCreate(BaseModel):
    id_cliente: int
    objetivo: Optional[str] = None
    calorias_diarias: Optional[int] = None
    proteinas: Optional[int] = None
    carbohidratos: Optional[int] = None
    grasas: Optional[int] = None
    calorias_reales: Optional[int] = None
    proteinas_reales: Optional[int] = None
    carbohidratos_reales: Optional[int] = None
    grasas_reales: Optional[int] = None
    restricciones: Optional[str] = None
    generada_por_ia: bool = False
    estado: EstadoGeneral = "ACTIVO"


class PlanNutricionalUpdate(BaseModel):
    objetivo: Optional[str] = None
    calorias_diarias: Optional[int] = None
    proteinas: Optional[int] = None
    carbohidratos: Optional[int] = None
    grasas: Optional[int] = None
    calorias_reales: Optional[int] = None
    proteinas_reales: Optional[int] = None
    carbohidratos_reales: Optional[int] = None
    grasas_reales: Optional[int] = None
    restricciones: Optional[str] = None
    generada_por_ia: Optional[bool] = None
    estado: Optional[EstadoGeneral] = None
    observaciones_revision: Optional[str] = None  # nota del entrenador al editar un plan pendiente de revisión


class PlanNutricionalResponse(PlanNutricionalCreate):
    id_plan: int
    fecha_creacion: datetime
    comidas: List[PlanComidaResponse] = []
    estado_revision: Optional[EstadoRevision] = None
    revisado_por: Optional[int] = None
    fecha_revision: Optional[datetime] = None
    observaciones_revision: Optional[str] = None
    editado_antes_revision: bool = False
    fuente_peso: Optional[str] = None
    peso_usado: Optional[float] = None
    ajuste_tendencia_kcal: int = 0
    justificacion_ajuste: Optional[str] = None
    origen_ia: Optional[str] = None
    modelo_ia: Optional[str] = None
    tiempo_respuesta_ms: Optional[int] = None
    justificacion_ia: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PlanComidaItem(BaseModel):
    """Un ítem de la lista enviada a PUT /nutricion/{id}/comidas — igual que
    PlanComidaCreate pero sin id_plan (ya va en la URL)."""
    tipo_comida: str
    descripcion: str
    calorias_aprox: Optional[int] = None
    hora_recomendada: Optional[str] = None
    id_comida_catalogo: Optional[int] = None


class ActualizarComidasPlanRequest(BaseModel):
    comidas: List[PlanComidaItem]
    observaciones_revision: Optional[str] = None


# =========================
# IA RUTINAS
# =========================

# =========================
# EJERCICIOS
# =========================

class EjercicioBase(BaseModel):
    nombre: str
    grupo_muscular: str
    nivel: str
    objetivo: Optional[str] = None
    descripcion: Optional[str] = None
    instrucciones: Optional[str] = None
    video_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None
    imagen_referencial_url: Optional[str] = None
    cloudinary_public_id_imagen: Optional[str] = None
    estado: EstadoGeneral = "ACTIVO"
    restricciones: Optional[str] = None  # códigos de constants.RESTRICCIONES_MEDICAS que este ejercicio agrava


class EjercicioCreate(EjercicioBase):
    pass


class EjercicioUpdate(BaseModel):
    nombre: Optional[str] = None
    grupo_muscular: Optional[str] = None
    nivel: Optional[str] = None
    objetivo: Optional[str] = None
    descripcion: Optional[str] = None
    instrucciones: Optional[str] = None
    video_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None
    imagen_referencial_url: Optional[str] = None
    cloudinary_public_id_imagen: Optional[str] = None
    estado: Optional[EstadoGeneral] = None
    restricciones: Optional[str] = None


class EjercicioOut(EjercicioBase):
    id_ejercicio: int

    model_config = ConfigDict(from_attributes=True)


# =========================
# COMIDAS
# =========================

class ComidaCreate(BaseModel):
    nombre: str
    tipo_comida: str
    descripcion: Optional[str] = None
    calorias: Optional[int] = None
    proteinas: Optional[int] = None
    carbohidratos: Optional[int] = None
    grasas: Optional[int] = None
    objetivo: Optional[str] = None
    estado: EstadoGeneral = "ACTIVO"
    restricciones: Optional[str] = None  # códigos de constants.RESTRICCIONES_ALIMENTARIAS que este alimento viola


class ComidaUpdate(BaseModel):
    nombre: Optional[str] = None
    tipo_comida: Optional[str] = None
    descripcion: Optional[str] = None
    calorias: Optional[int] = None
    proteinas: Optional[int] = None
    carbohidratos: Optional[int] = None
    grasas: Optional[int] = None
    objetivo: Optional[str] = None
    estado: Optional[EstadoGeneral] = None
    restricciones: Optional[str] = None


class ComidaOut(ComidaCreate):
    id_comida_catalogo: int

    model_config = ConfigDict(from_attributes=True)


# =========================
# GESTIÓN COMERCIAL - ESTADOS Y TIPOS
# =========================

EstadoProducto = Literal["ACTIVO", "INACTIVO"]
EstadoCompra = Literal["PENDIENTE", "CONFIRMADA", "ANULADA"]
EstadoVenta = Literal["PENDIENTE", "CONFIRMADA", "ENTREGADA", "ANULADA"]
EstadoLote = Literal["ACTIVO", "VENCIDO", "AGOTADO"]
TipoMovimiento = Literal["ENTRADA_COMPRA", "SALIDA_VENTA", "ENTRADA_ANULACION_VENTA", "SALIDA_ANULACION_COMPRA", "AJUSTE"]
MetodoPagoVenta = Literal["EFECTIVO", "YAPE", "PLIN", "TRANSFERENCIA"]


# =========================
# CATEGORÍAS
# =========================

class CategoriaCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    estado: EstadoProducto = "ACTIVO"


class CategoriaUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    estado: Optional[EstadoProducto] = None


class CategoriaResponse(CategoriaCreate):
    id_categoria: int
    fecha_creacion: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================
# PRODUCTOS
# =========================

class ProductoCreate(BaseModel):
    id_categoria: Optional[int] = None
    nombre: str
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None
    codigo_barras: Optional[str] = None
    precio_compra: float = 0
    precio_venta: float = 0
    unidad_medida: str = "UNIDAD"
    stock_minimo: float = 0
    controla_lote: bool = False
    controla_vencimiento: bool = False
    visible_tienda: bool = True
    estado: EstadoProducto = "ACTIVO"


class ProductoUpdate(BaseModel):
    id_categoria: Optional[int] = None
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None
    codigo_barras: Optional[str] = None
    precio_compra: Optional[float] = None
    precio_venta: Optional[float] = None
    unidad_medida: Optional[str] = None
    stock_minimo: Optional[float] = None
    controla_lote: Optional[bool] = None
    controla_vencimiento: Optional[bool] = None
    visible_tienda: Optional[bool] = None
    estado: Optional[EstadoProducto] = None


class ProductoResponse(ProductoCreate):
    id_producto: int
    fecha_creacion: datetime
    stock_actual: Optional[float] = 0
    nombre_categoria: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# PROVEEDORES
# =========================

class ProveedorCreate(BaseModel):
    razon_social: str
    ruc: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    direccion: Optional[str] = None
    contacto: Optional[str] = None
    estado: EstadoProducto = "ACTIVO"


class ProveedorUpdate(BaseModel):
    razon_social: Optional[str] = None
    ruc: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    direccion: Optional[str] = None
    contacto: Optional[str] = None
    estado: Optional[EstadoProducto] = None


class ProveedorResponse(ProveedorCreate):
    id_proveedor: int
    fecha_creacion: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================
# DETALLE COMPRAS
# =========================

class DetalleCompraCreate(BaseModel):
    id_producto: int
    cantidad: float
    precio_unitario: float


class DetalleCompraResponse(DetalleCompraCreate):
    id_detalle_compra: int
    id_compra: int
    subtotal: float
    nombre_producto: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# COMPRAS
# =========================

class CompraCreate(BaseModel):
    id_proveedor: int
    detalles: List[DetalleCompraCreate]
    observaciones: Optional[str] = None


class CompraResponse(BaseModel):
    id_compra: int
    id_proveedor: int
    id_usuario: int
    fecha_compra: datetime
    subtotal: float
    igv: float
    total: float
    estado: EstadoCompra
    observaciones: Optional[str] = None
    detalles: List[DetalleCompraResponse] = []
    nombre_proveedor: Optional[str] = None
    nombre_usuario: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# INVENTARIO
# =========================

class InventarioResponse(BaseModel):
    id_inventario: int
    id_producto: int
    stock_actual: float
    stock_minimo: float
    ultimo_costo: Optional[float] = None
    fecha_actualizacion: datetime
    nombre_producto: Optional[str] = None
    unidad_medida: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AjusteInventarioCreate(BaseModel):
    id_producto: int
    cantidad: float
    descripcion: Optional[str] = None


# =========================
# CONTEO FÍSICO DE INVENTARIO (soporta F-16 / I16: exactitud del inventario)
# =========================

class DetalleConteoCreate(BaseModel):
    id_producto: int
    stock_fisico: float


class ConteoInventarioCreate(BaseModel):
    observaciones: Optional[str] = None
    detalles: List[DetalleConteoCreate]


class DetalleConteoResponse(BaseModel):
    id_detalle_conteo: int
    id_producto: int
    nombre_producto: Optional[str] = None
    stock_sistema: float
    stock_fisico: float
    diferencia: float

    model_config = ConfigDict(from_attributes=True)


class ConteoInventarioResponse(BaseModel):
    id_conteo: int
    id_usuario: Optional[int] = None
    fecha: datetime
    observaciones: Optional[str] = None
    total_productos: int = 0
    productos_correctos: int = 0
    exactitud_pct: Optional[float] = None
    detalles: List[DetalleConteoResponse] = []

    model_config = ConfigDict(from_attributes=True)


# =========================
# LOTES
# =========================

class LoteCreate(BaseModel):
    id_producto: int
    numero_lote: str
    cantidad: float
    fecha_vencimiento: Optional[date] = None


class LoteUpdate(BaseModel):
    numero_lote: Optional[str] = None
    cantidad: Optional[float] = None
    fecha_vencimiento: Optional[date] = None
    estado: Optional[EstadoLote] = None


class LoteResponse(LoteCreate):
    id_lote: int
    fecha_ingreso: datetime
    estado: EstadoLote
    nombre_producto: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AlertaLoteResponse(LoteResponse):
    """LoteResponse + cuántos días faltan para vencer (negativo si ya
    venció) -- usado solo por GET /inventario/alertas/vencimiento, para que
    el frontend pueda separar "vencidos" de "por vencer" y mostrar el
    detalle sin tener que recalcularlo."""
    dias_restantes: int


class AlertasVencimientoResponse(BaseModel):
    vencidos: List[AlertaLoteResponse]
    por_vencer: List[AlertaLoteResponse]


# =========================
# MOVIMIENTOS DE STOCK
# =========================

class MovimientoStockResponse(BaseModel):
    id_movimiento: int
    id_producto: int
    id_lote: Optional[int] = None
    tipo_movimiento: str
    referencia_tipo: Optional[str] = None
    referencia_id: Optional[int] = None
    cantidad: float
    costo_unitario: Optional[float] = None
    descripcion: Optional[str] = None
    id_usuario: Optional[int] = None
    fecha_movimiento: datetime
    nombre_producto: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# DETALLE VENTAS
# =========================

class DetalleVentaCreate(BaseModel):
    id_producto: int
    cantidad: float
    id_lote: Optional[int] = None


class DetalleVentaResponse(BaseModel):
    id_detalle_venta: int
    id_venta: int
    id_producto: int
    id_lote: Optional[int] = None
    cantidad: float
    precio_unitario: float
    descuento: float
    subtotal: float
    nombre_producto: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# VENTAS
# =========================

class VentaCreate(BaseModel):
    id_cliente: Optional[int] = None
    metodo_pago: MetodoPagoVenta = "EFECTIVO"
    descuento: float = 0
    observaciones: Optional[str] = None
    detalles: List[DetalleVentaCreate]
    # Documento del comprador ocasional (sin id_cliente) -- SUNAT exige
    # identificarlo cuando el total de la venta supera S/700 (ver
    # app/routes/ventas.py, crear_venta()).
    tipo_documento_cliente_ocasional: Optional[str] = None
    numero_documento_cliente_ocasional: Optional[str] = None


class VentaSolicitarCreate(BaseModel):
    metodo_pago: MetodoPagoVenta = "EFECTIVO"
    descuento: float = 0
    observaciones: Optional[str] = None
    detalles: List[DetalleVentaCreate]


class VentaResponse(BaseModel):
    id_venta: int
    id_cliente: Optional[int] = None
    id_usuario: int
    fecha_venta: datetime
    subtotal: float
    descuento: float
    total: float
    metodo_pago: str
    estado: EstadoVenta
    observaciones: Optional[str] = None
    id_transaccion_externa: Optional[str] = None
    detalles: List[DetalleVentaResponse] = []
    nombre_cliente: Optional[str] = None
    nombre_usuario: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# FACTURACION ELECTRONICA
# =========================

class ComprobanteElectronicoResponse(BaseModel):
    id_comprobante: int
    tipo_operacion: str
    id_venta: Optional[int] = None
    id_pago: Optional[int] = None
    tipo_documento: str
    id_comprobante_referencia: Optional[int] = None
    motivo_codigo: Optional[str] = None
    motivo_descripcion: Optional[str] = None
    serie: str
    correlativo: int
    estado: str
    codigo_respuesta_sunat: Optional[str] = None
    mensaje_sunat: Optional[str] = None
    fecha_emision: datetime
    fecha_envio: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# =========================
# REPORTE VENTAS
# =========================

class ReporteVentas(BaseModel):
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    total_ventas: int = 0
    total_ingresos: float = 0
    total_descuentos: float = 0
    productos_vendidos: float = 0


class ResumenVentas(BaseModel):
    ventas_hoy: int = 0
    ingresos_hoy: float = 0
    ventas_mes: int = 0
    ingresos_mes: float = 0
    productos_bajo_stock: int = 0
    productos_por_vencer: int = 0


# =========================
# AUDITORÍA
# =========================

class RegistroAuditoriaResponse(BaseModel):
    id_registro: int
    id_usuario: Optional[int] = None
    correo_usuario: Optional[str] = None
    accion: str
    entidad: str
    id_entidad: Optional[int] = None
    detalle: Optional[str] = None
    fecha: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================
# AVISOS POR WHATSAPP (registro de envíos, ver app/models.py::EnvioWhatsApp)
# =========================

TipoAvisoWhatsApp = Literal[
    "VENCIMIENTO", "SALDO_PENDIENTE", "FERIADO", "CUMPLEANOS", "BIENVENIDA", "INACTIVIDAD",
]


class EnvioWhatsAppCreate(BaseModel):
    id_cliente: int
    tipo: TipoAvisoWhatsApp


class EnvioWhatsAppResponse(BaseModel):
    id_envio: int
    id_cliente: int
    tipo: str
    fecha_envio: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================
# AVISOS
# =========================

TipoAviso = Literal["HORARIO", "COACHES", "BAILE", "COMUNICADO", "EVENTO"]


class AvisoBase(BaseModel):
    titulo: str
    contenido: str
    tipo: TipoAviso = "COMUNICADO"
    fecha_evento: Optional[date] = None
    estado: EstadoGeneral = "ACTIVO"
    imagen_url: Optional[str] = None
    cloudinary_public_id: Optional[str] = None


class AvisoCreate(AvisoBase):
    pass


class AvisoUpdate(BaseModel):
    titulo: Optional[str] = None
    contenido: Optional[str] = None
    tipo: Optional[TipoAviso] = None
    fecha_evento: Optional[date] = None
    estado: Optional[EstadoGeneral] = None


class AvisoResponse(AvisoBase):
    id_aviso: int
    fecha_creacion: datetime

    model_config = ConfigDict(from_attributes=True)


# =========================
# CONFIGURACIÓN DEL SITIO
# =========================

class ConfiguracionSitioResponse(BaseModel):
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    facebook_url: Optional[str] = None
    instagram_url: Optional[str] = None
    tiktok_url: Optional[str] = None
    whatsapp_numero: Optional[str] = None
    mapa_embed_url: Optional[str] = None
    logo_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ConfiguracionSitioUpdate(BaseModel):
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    facebook_url: Optional[str] = None
    instagram_url: Optional[str] = None
    tiktok_url: Optional[str] = None
    whatsapp_numero: Optional[str] = None
    mapa_embed_url: Optional[str] = None