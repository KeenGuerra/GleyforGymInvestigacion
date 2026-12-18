import os
import sys
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.sql import text

# Add backend directory to sys.path to be able to import app
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

# Database configuration to create the database (connecting to default 'postgres' database).
# Solo un default para bootstrap local; nunca reutilizar esta contraseña en un entorno real.
DEFAULT_DB_URL = os.getenv("DEFAULT_DB_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
TARGET_DB_NAME = "gleyforgym"

def create_database_if_not_exists():
    print(f"Connecting to default database to check/create '{TARGET_DB_NAME}'...")
    # autocommit isolation level is required for CREATE DATABASE
    engine = create_engine(DEFAULT_DB_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        # Check if database exists
        result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = :dbname"), {"dbname": TARGET_DB_NAME})
        exists = result.scalar()
        
        if not exists:
            print(f"Database '{TARGET_DB_NAME}' does not exist. Creating...")
            conn.execute(text(f"CREATE DATABASE {TARGET_DB_NAME}"))
            print(f"Database '{TARGET_DB_NAME}' created successfully.")
        else:
            print(f"Database '{TARGET_DB_NAME}' already exists.")

def initialize_tables():
    print("Loading models and initializing tables in the new database...")
    from app.database import Base, engine
    import app.models as models  # Ensure all models are registered on Base.metadata

    # Create all tables
    Base.metadata.create_all(bind=engine)
    print("All tables initialized successfully!")

    print("Checking for missing columns...")
    from sqlalchemy import inspect
    inspector = inspect(engine)
    migrations = [
        ("productos", "imagen_url", "TEXT"),
        ("productos", "cloudinary_public_id", "VARCHAR(255)"),
        ("membresias", "beneficios", "TEXT"),
        ("cliente_membresias", "precio_asignado", "FLOAT"),
        ("clientes", "restricciones_otras", "VARCHAR"),
        ("clientes", "nivel_actividad", "VARCHAR(30)"),
        ("planes_nutricionales", "calorias_reales", "INTEGER"),
        ("planes_nutricionales", "proteinas_reales", "INTEGER"),
        ("planes_nutricionales", "carbohidratos_reales", "INTEGER"),
        ("planes_nutricionales", "grasas_reales", "INTEGER"),
        ("asistencias", "estado", "VARCHAR DEFAULT 'ACTIVO'"),
        ("pagos", "id_transaccion_externa", "VARCHAR(100)"),
        ("ventas", "id_transaccion_externa", "VARCHAR(100)"),
        ("usuarios", "reset_token", "VARCHAR(100)"),
        ("usuarios", "reset_token_expira", "TIMESTAMP"),
        ("usuarios", "correo_verificado", "BOOLEAN DEFAULT FALSE"),
        ("usuarios", "token_verificacion", "VARCHAR(100)"),
        ("usuarios", "token_verificacion_expira", "TIMESTAMP"),
        ("clientes", "restricciones_alimentarias", "VARCHAR"),
        ("clientes", "peso_actualizado_en", "TIMESTAMP"),
        # Revisión del entrenador para rutinas/planes IA (ver Pendientes.md y
        # constants.ESTADOS_REVISION). Sin DEFAULT a propósito: las filas
        # existentes se migran a "aprobada" una sola vez en
        # migrar_estado_revision_existentes(), no vía el DEFAULT de la
        # columna (que las dejaría todas en "pendiente").
        ("rutinas", "estado_revision", "VARCHAR(30)"),
        ("rutinas", "revisado_por", "INTEGER"),
        ("rutinas", "fecha_revision", "TIMESTAMP"),
        ("rutinas", "observaciones_revision", "TEXT"),
        ("rutinas", "editado_antes_revision", "BOOLEAN DEFAULT FALSE"),
        ("planes_nutricionales", "estado_revision", "VARCHAR(30)"),
        ("planes_nutricionales", "revisado_por", "INTEGER"),
        ("planes_nutricionales", "fecha_revision", "TIMESTAMP"),
        ("planes_nutricionales", "observaciones_revision", "TEXT"),
        ("planes_nutricionales", "editado_antes_revision", "BOOLEAN DEFAULT FALSE"),
        ("planes_nutricionales", "fuente_peso", "VARCHAR(20)"),
        ("planes_nutricionales", "peso_usado", "FLOAT"),
        ("planes_nutricionales", "ajuste_tendencia_kcal", "INTEGER DEFAULT 0"),
        ("planes_nutricionales", "justificacion_ajuste", "TEXT"),
        ("ejercicios", "restricciones", "VARCHAR"),
        ("comidas", "restricciones", "VARCHAR"),
        ("plan_comidas", "id_comida_catalogo", "INTEGER"),
        ("rutinas", "origen_ia", "VARCHAR(20)"),
        ("rutinas", "modelo_ia", "VARCHAR(50)"),
        ("rutinas", "tiempo_respuesta_ms", "INTEGER"),
        ("rutinas", "justificacion_ia", "TEXT"),
        ("planes_nutricionales", "origen_ia", "VARCHAR(20)"),
        ("planes_nutricionales", "modelo_ia", "VARCHAR(50)"),
        ("planes_nutricionales", "tiempo_respuesta_ms", "INTEGER"),
        ("planes_nutricionales", "justificacion_ia", "TEXT"),
        # STAFF (POST /pagos/) o AUTOSERVICIO (POST /cliente-membresias/comprar)
        # -- para que el panel admin distinga un pago que el staff debe cobrar
        # de uno que el propio cliente ya va a pagar online (ver Pendientes.md).
        ("pagos", "origen", "VARCHAR(20)"),
        # Por defecto TRUE para no ocultar de golpe los productos ya
        # existentes de la Tienda online -- el admin desmarca manualmente
        # los que solo se venden en el mostrador (ver Producto.visible_tienda
        # en models.py).
        ("productos", "visible_tienda", "BOOLEAN DEFAULT TRUE"),
        # Imagen fija de referencia por ejercicio, para el PDF de la rutina
        # (ver Ejercicio.imagen_referencial_url en models.py).
        ("ejercicios", "imagen_referencial_url", "TEXT"),
        ("ejercicios", "cloudinary_public_id_imagen", "VARCHAR(255)"),
        # Código de barras para escanear el producto en Ventas/Compras (ver
        # Producto.codigo_barras en models.py).
        ("productos", "codigo_barras", "VARCHAR(50)"),
        # Imagen opcional por aviso (ver Aviso.imagen_url en models.py).
        ("avisos", "imagen_url", "TEXT"),
        ("avisos", "cloudinary_public_id", "VARCHAR(255)"),
        # Respaldo del XML firmado y el CDR de SUNAT (ver
        # ComprobanteElectronico en models.py) -- se deben conservar como
        # prueba de la operacion.
        ("comprobantes_electronicos", "xml_firmado", "TEXT"),
        ("comprobantes_electronicos", "cdr_zip", "BYTEA"),
        # Documento del comprador ocasional para la Boleta electronica (ver
        # Venta.tipo_documento_cliente_ocasional en models.py).
        ("ventas", "tipo_documento_cliente_ocasional", "VARCHAR(10)"),
        ("ventas", "numero_documento_cliente_ocasional", "VARCHAR(20)"),
    ]
    existing_tables = inspector.get_table_names()
    for table, column, col_type in migrations:
        if table in existing_tables:
            cols = [c["name"] for c in inspector.get_columns(table)]
            if column not in cols:
                print(f"  Adding column {table}.{column}...")
                with engine.connect() as conn:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
                    conn.commit()

    # Alteraciones de tipo sobre columnas ya existentes (antes vivía duplicado
    # y sin proteccion de concurrencia en app/routes/productos.py:_ensure_columns).
    alteraciones_tipo = [
        ("proveedores", "ruc", "VARCHAR(20)"),
    ]
    for table, column, col_type in alteraciones_tipo:
        if table in existing_tables:
            cols = [c["name"] for c in inspector.get_columns(table)]
            if column in cols:
                # ALTER COLUMN ... TYPE es sintaxis de PostgreSQL; SQLite (usado
                # en desarrollo/tests locales) no soporta cambiar el tipo de una
                # columna existente, así que se omite ahí sin detener el arranque.
                try:
                    print(f"  Altering {table}.{column} to {col_type}...")
                    with engine.connect() as conn:
                        conn.execute(text(f"ALTER TABLE {table} ALTER COLUMN {column} TYPE {col_type}"))
                        conn.commit()
                except Exception as e:
                    print(f"  Skipping type alteration for {table}.{column} (not supported on this DB): {e}")

    # Indice unico parcial: un cliente no puede tener mas de una
    # ClienteMembresia ACTIVA/PAUSADA/PENDIENTE a la vez -- cierra a nivel de
    # BD la condicion de carrera de POST /cliente-membresias/comprar (dos
    # clics rapidos no deben poder crear dos membresias/cobros duplicados).
    # Misma sintaxis de indice parcial en PostgreSQL y SQLite.
    if "cliente_membresias" in existing_tables:
        try:
            with engine.connect() as conn:
                conn.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_cliente_membresia_activa_o_pendiente "
                    "ON cliente_membresias (id_cliente) "
                    "WHERE estado IN ('ACTIVA', 'PAUSADA', 'PENDIENTE')"
                ))
                conn.commit()
        except Exception as e:
            print(f"  No se pudo crear uq_cliente_membresia_activa_o_pendiente: {e}")

    # Índice único para Producto.codigo_barras: create_all() no lo agrega a
    # una tabla "productos" que ya existía antes de este campo, así que hay
    # que crearlo a mano igual que la columna. NULL no choca contra NULL en
    # Postgres/SQLite, así que los productos sin código siguen sin problema.
    if "productos" in existing_tables:
        try:
            with engine.connect() as conn:
                conn.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ux_productos_codigo_barras "
                    "ON productos (codigo_barras)"
                ))
                conn.commit()
        except Exception as e:
            print(f"  No se pudo crear ux_productos_codigo_barras: {e}")

    print("Schema migration completed.")

def migrar_restricciones_medicas():
    """
    Migración de datos de una sola vez: convierte el texto libre histórico de
    Cliente.restricciones_medicas a los códigos fijos de constants.RESTRICCIONES_MEDICAS,
    preservando el texto original en restricciones_otras. Es idempotente: una fila
    ya migrada tiene restricciones_medicas compuesto solo por códigos conocidos
    separados por coma, así que se detecta y se salta en corridas futuras.
    """
    print("Revisando restricciones médicas de clientes existentes...")
    from app.database import SessionLocal
    from app.models import Cliente
    from app.constants import RESTRICCIONES_MEDICAS, RESTRICCION_NINGUNA, RESTRICCION_PALABRAS_CLAVE

    codigos_validos = set(RESTRICCIONES_MEDICAS)

    def ya_migrado(valor):
        if not valor:
            return True
        codigos = [c.strip() for c in valor.split(",") if c.strip()]
        return bool(codigos) and all(c in codigos_validos for c in codigos)

    db = SessionLocal()
    try:
        clientes = db.query(Cliente).filter(Cliente.restricciones_medicas.isnot(None)).all()
        migrados = 0
        for cliente in clientes:
            valor = cliente.restricciones_medicas
            if ya_migrado(valor):
                continue

            texto = valor.lower()
            codigos_detectados = [
                codigo for codigo, palabras in RESTRICCION_PALABRAS_CLAVE.items()
                if any(palabra in texto for palabra in palabras)
            ]

            cliente.restricciones_otras = valor
            cliente.restricciones_medicas = ",".join(codigos_detectados) if codigos_detectados else RESTRICCION_NINGUNA
            migrados += 1

        if migrados:
            db.commit()
            print(f"  {migrados} cliente(s) migrados de texto libre a catálogo de restricciones.")
        else:
            print("  No había restricciones en texto libre pendientes de migrar.")
    finally:
        db.close()


def migrar_estado_revision_existentes():
    """
    Migración de datos de una sola vez: las rutinas/planes nutricionales que
    ya existían antes del flujo de revisión del entrenador no deben quedar
    como "pendiente" (nadie las generó para ser revisadas). Se marcan como
    "aprobada". Es idempotente: solo toca filas con estado_revision NULL, que
    tras la primera corrida ya no existen (las nuevas filas siempre lo fijan
    explícitamente en el endpoint que las crea).
    """
    print("Revisando estado_revision de rutinas y planes existentes...")
    from app.database import SessionLocal
    from app.models import Rutina, PlanNutricional
    from app.constants import ESTADO_REVISION_APROBADA

    db = SessionLocal()
    try:
        rutinas = db.query(Rutina).filter(Rutina.estado_revision.is_(None)).all()
        for rutina in rutinas:
            rutina.estado_revision = ESTADO_REVISION_APROBADA

        planes = db.query(PlanNutricional).filter(PlanNutricional.estado_revision.is_(None)).all()
        for plan in planes:
            plan.estado_revision = ESTADO_REVISION_APROBADA

        total = len(rutinas) + len(planes)
        if total:
            db.commit()
            print(f"  {len(rutinas)} rutina(s) y {len(planes)} plan(es) migrados a estado_revision='aprobada'.")
        else:
            print("  No había rutinas ni planes pendientes de migrar a estado_revision.")
    finally:
        db.close()


def seed_admin_user():
    # Credenciales de ejemplo solo para desarrollo local. Cambiar la contraseña
    # del admin inmediatamente en cualquier entorno que no sea localhost.
    print("Checking if default admin user exists...")
    from app.database import SessionLocal
    from app.models import Usuario
    from app.security import encriptar_password
    
    db = SessionLocal()
    try:
        admin = db.query(Usuario).filter(Usuario.correo == "admin@gleyforgym.com").first()
        if not admin:
            print("Creating default admin user (admin@gleyforgym.com)...")
            new_admin = Usuario(
                correo="admin@gleyforgym.com",
                password_hash=encriptar_password("Admin123*"),
                rol="ADMIN",
                estado="ACTIVO"
            )
            db.add(new_admin)
            db.commit()
            print("Default admin user created successfully.")
        else:
            print("Default admin user already exists.")
    finally:
        db.close()


def seed_avisos_iniciales():
    """
    Avisos.jsx era 100% contenido estático hardcodeado (horarios, coaches,
    clases de baile, comunicados). Al migrarlo a la tabla `avisos`, se siembra
    ese mismo contenido una sola vez para no perderlo — de ahí en adelante el
    admin lo edita desde el panel, no desde código.
    """
    print("Checking if initial avisos exist...")
    from app.database import SessionLocal
    from app.models import Aviso

    db = SessionLocal()
    try:
        if db.query(Aviso).count() > 0:
            print("Avisos already exist, skipping seed.")
            return

        print("Seeding initial avisos...")
        avisos_iniciales = [
            ("Lunes a Sábado", "6:00 am – 10:00 pm", "HORARIO"),
            ("Domingos", "8:00 am – 12:00 pm", "HORARIO"),
            ("Deyvi", "Lun – Vie: 6:00 am – 12:00 pm | 3:00 pm – 9:00 pm", "COACHES"),
            ("Jhony", "Lun – Sáb: 3:00 pm – 8:00 pm", "COACHES"),
            ("Alfrado", "Dom: 8:00 am – 12:00 pm | Sáb: 3:00 pm – 9:00 pm", "COACHES"),
            ("Katy Cambias Fit", "Martes / Viernes: 7:00 pm – 8:00 pm", "BAILE"),
            ("Miguel Rodriguez – Zumba", "Jueves: 7:00 pm – 8:00 pm", "BAILE"),
            ("Yanina Barreto – X-tream", "Lun / Mié / Vie: 8:00 pm – 9:00 pm", "BAILE"),
            ("Live en TikTok", "Jueves 7:00 pm – @gleyforgym. ¡Sortearemos un premio!", "EVENTO"),
        ]
        for titulo, contenido, tipo in avisos_iniciales:
            db.add(Aviso(titulo=titulo, contenido=contenido, tipo=tipo, estado="ACTIVO"))
        db.commit()
        print(f"{len(avisos_iniciales)} avisos sembrados correctamente.")
    finally:
        db.close()


def seed_configuracion_sitio():
    """
    Los datos de contacto/redes sociales/mapa que antes estaban escritos a
    mano en web-admin/src/pages/Inicio.jsx. Se siembra la fila única (id=1)
    con esos mismos valores para que, al pasar a leerse de la base de datos,
    la landing se vea exactamente igual hasta que un ADMIN decida editarla
    desde el nuevo panel de Configuración.
    """
    print("Checking if configuracion_sitio exists...")
    from app.database import SessionLocal
    from app.models import ConfiguracionSitio

    db = SessionLocal()
    try:
        if db.query(ConfiguracionSitio).filter(ConfiguracionSitio.id == 1).first():
            print("configuracion_sitio already exists, skipping seed.")
            return

        print("Seeding configuracion_sitio...")
        db.add(ConfiguracionSitio(
            id=1,
            telefono="+51 902321009",
            email="gleyfor3@gmail.com",
            direccion="Chupaca, Perú",
            facebook_url="https://www.facebook.com/p/Gleyfor-GYM-61579024964992/",
            instagram_url="https://www.instagram.com/gleyforgym/",
            tiktok_url="https://www.tiktok.com/@gleyforgym",
            whatsapp_numero="51902321009",
            mapa_embed_url=(
                "https://www.google.com/maps/embed?pb=!1m14!1m12!1m3!1d243.85664196895084"
                "!2d-75.28908014431451!3d-12.06371950223546!2m3!1f0!2f0!3f0!3m2!1i1024!2i768"
                "!4f13.1!5e0!3m2!1ses!2spe!4v1777926809952!5m2!1ses!2spe"
            ),
        ))
        db.commit()
        print("configuracion_sitio sembrada correctamente.")
    finally:
        db.close()


def seed_ejercicios_iniciales():
    """
    El catálogo de Ejercicios en producción tenía muy pocos registros por
    grupo muscular (1-4), lo que limitaba la variedad de las rutinas que
    genera la IA (ver app/ia/rutina/recomendador_rutinas.py). Se siembra un
    banco de ejercicios reales y conocidos, repartido entre los grupos que ya
    existían y los 4 nuevos de pierna (Cuádriceps/Gemelos/Glúteos/Femorales).

    A diferencia de seed_avisos_iniciales() (que se salta todo si ya hay
    avisos), acá la idempotencia es por nombre: solo se inserta cada
    ejercicio cuyo nombre todavía no exista, para no duplicar ni tocar nada
    que el dueño ya haya cargado a mano desde el panel.
    """
    print("Checking which seed exercises are missing...")
    from app.database import SessionLocal
    from app.models import Ejercicio
    from app.constants import (
        GRUPO_PECHO, GRUPO_TRICEPS, GRUPO_ESPALDA, GRUPO_BICEPS,
        GRUPO_CUADRICEPS, GRUPO_GEMELOS, GRUPO_GLUTEOS, GRUPO_FEMORALES,
        GRUPO_HOMBROS, GRUPO_ABDOMEN,
        RESTRICCION_RODILLA, RESTRICCION_CADERA,
    )

    # (nombre, grupo_muscular, nivel, restricciones)
    EJERCICIOS_INICIALES = [
        ("Press de banca plano", GRUPO_PECHO, "Intermedio", None),
        ("Press inclinado con mancuernas", GRUPO_PECHO, "Principiante", None),
        ("Aperturas en polea alta", GRUPO_PECHO, "Principiante", None),
        ("Flexiones de pecho", GRUPO_PECHO, "Principiante", None),

        ("Fondos en paralelas", GRUPO_TRICEPS, "Intermedio", None),
        ("Extensión de tríceps en polea alta con cuerda", GRUPO_TRICEPS, "Principiante", None),
        ("Press francés con barra Z", GRUPO_TRICEPS, "Intermedio", None),
        ("Patada de tríceps con mancuerna", GRUPO_TRICEPS, "Principiante", None),

        ("Jalón al pecho en polea alta", GRUPO_ESPALDA, "Principiante", None),
        ("Remo con barra", GRUPO_ESPALDA, "Intermedio", None),
        ("Remo unilateral con mancuerna", GRUPO_ESPALDA, "Principiante", None),
        ("Pull-over en polea alta con cuerda", GRUPO_ESPALDA, "Principiante", None),
        ("Remo sentado en polea baja", GRUPO_ESPALDA, "Principiante", None),

        ("Curl de bíceps con barra", GRUPO_BICEPS, "Principiante", None),
        ("Curl martillo con mancuernas", GRUPO_BICEPS, "Principiante", None),
        ("Curl concentrado en polea baja", GRUPO_BICEPS, "Principiante", None),

        ("Sentadilla libre con barra", GRUPO_CUADRICEPS, "Intermedio", RESTRICCION_RODILLA),
        ("Prensa de piernas inclinada", GRUPO_CUADRICEPS, "Principiante", RESTRICCION_RODILLA),
        ("Extensiones de cuádriceps en máquina", GRUPO_CUADRICEPS, "Principiante", RESTRICCION_RODILLA),
        ("Zancadas caminando con mancuernas", GRUPO_CUADRICEPS, "Intermedio", RESTRICCION_RODILLA),

        ("Elevación de talones de pie", GRUPO_GEMELOS, "Principiante", None),
        ("Elevación de talones sentado", GRUPO_GEMELOS, "Principiante", None),

        ("Hip Thrust con barra", GRUPO_GLUTEOS, "Intermedio", RESTRICCION_CADERA),
        ("Peso muerto rumano con barra", GRUPO_GLUTEOS, "Intermedio", RESTRICCION_CADERA),
        ("Hiperextensiones en banco a 45 grados", GRUPO_GLUTEOS, "Principiante", RESTRICCION_CADERA),
        ("Patada de glúteo en polea baja", GRUPO_GLUTEOS, "Principiante", None),
        ("Puente de glúteo en máquina", GRUPO_GLUTEOS, "Principiante", None),

        ("Curl femoral tumbado en máquina", GRUPO_FEMORALES, "Principiante", None),
        ("Abducción de cadera en máquina", GRUPO_FEMORALES, "Principiante", None),

        ("Press de hombros con mancuernas", GRUPO_HOMBROS, "Intermedio", None),
        ("Elevaciones laterales con mancuernas", GRUPO_HOMBROS, "Principiante", None),
        ("Pájaros (elevaciones posteriores)", GRUPO_HOMBROS, "Principiante", None),
        ("Face Pull en polea", GRUPO_HOMBROS, "Principiante", None),

        ("Elevaciones de piernas colgado", GRUPO_ABDOMEN, "Intermedio", None),
        ("Crunch en polea alta", GRUPO_ABDOMEN, "Principiante", None),
        ("Plancha abdominal (Plank)", GRUPO_ABDOMEN, "Principiante", None),
        ("Dead Bug", GRUPO_ABDOMEN, "Principiante", None),
    ]

    db = SessionLocal()
    try:
        nombres_existentes = {n for (n,) in db.query(Ejercicio.nombre).all()}
        nuevos = [
            Ejercicio(nombre=nombre, grupo_muscular=grupo, nivel=nivel, restricciones=restricciones, estado="ACTIVO")
            for nombre, grupo, nivel, restricciones in EJERCICIOS_INICIALES
            if nombre not in nombres_existentes
        ]
        if not nuevos:
            print("All seed exercises already exist, skipping.")
            return

        db.add_all(nuevos)
        db.commit()
        print(f"{len(nuevos)} ejercicio(s) nuevo(s) sembrado(s) correctamente.")
    finally:
        db.close()


if __name__ == "__main__":
    try:
        try:
            create_database_if_not_exists()
        except Exception as e:
            print(f"Skipping database creation (likely running on Render or managed DB): {e}")
        initialize_tables()
        migrar_restricciones_medicas()
        migrar_estado_revision_existentes()
        seed_admin_user()
        seed_avisos_iniciales()
        seed_configuracion_sitio()
        seed_ejercicios_iniciales()
        print("Database setup completed successfully.")
    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)
