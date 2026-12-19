# Intervención Metodológica

# Sistema Gimnasio GleyforGym

> La información de este capítulo se obtuvo mediante la revisión directa del código fuente del sistema web (backend FastAPI y panel de administración React) y de su historial de control de versiones.
>
> **Relación con el Plan de Tesis**: este documento describe el proceso de *ingeniería de software* (cómo se construyó, probó y desplegó el sistema). El diseño de *investigación* formal del proyecto — enfoque cuantitativo, diseño preexperimental con pretest y postest en un solo grupo (`G: O₁ → X → O₂`), población de 120 usuarios activos con muestra censal (los mismos 120 usuarios), 18 fichas de recolección validadas por juicio de expertos y análisis estadístico (Shapiro-Wilk, t de Student para muestras relacionadas o Wilcoxon) — se define en el Capítulo III del Plan de Tesis y no se duplica aquí. Donde este documento mide un indicador de la matriz de operacionalización del Plan de Tesis (por ejemplo, I4 tiempo de respuesta del sistema o I6 cumplimiento funcional), se cita explícitamente la correspondencia.

---

## 1. Comprensión del negocio

### 1.1. Definición del problema

GLEYFORGYM es un gimnasio ubicado en la provincia de Chupaca, región Junín, Perú, cuyos procesos administrativos, deportivos y comerciales se gestionan de forma manual: registro de clientes y membresías en cuadernos y hojas sueltas, control de pagos sin sistema unificado, registro de asistencias sin consolidación, seguimiento físico sin registro sistemático, e inexistencia de reportes consolidados para la toma de decisiones (véase Plan de Tesis, Tabla 3, "Situación actual de la gestión de procesos del gimnasio GLEYFORGYM"). Esta situación generaba duplicidad de registros, pérdida de información, demoras en la atención e incapacidad para ajustar oportunamente rutinas y planes nutricionales.

El proyecto responde a esta problemática con una plataforma web que centraliza: control de acceso por rol, ficha biométrica del socio, venta y control de membresías, registro de asistencia física, seguimiento de progreso corporal, y generación asistida de rutinas y planes nutricionales mediante un motor de recomendación. Incluye además la **gestión comercial** prevista en el Plan de Tesis: una tienda de productos del gimnasio (suplementos y merchandising) con control de inventario, categorías, proveedores, compras y ventas.

**Población y muestra** (tomadas del Plan de Tesis, sección 3.4): la población está conformada por los **120 usuarios activos** del gimnasio GLEYFORGYM que participan en los procesos administrativos, deportivos y comerciales. La fórmula de poblaciones finitas (95 % de confianza, 5 % de error) arroja 92 usuarios, el 76.7 % de la población; como la reducción no es significativa, se toma a toda la población y la muestra es de tipo **censal**, conformada por los **120 usuarios activos**, lo que evita el error de muestreo.

El negocio del gimnasio no está sujeto a ninguna normativa ISO obligatoria por tratarse de un servicio no regulado. Las referencias a estándares en el proyecto corresponden a calidad de software, no a normativa de negocio: los requerimientos no funcionales de este documento se alinean al modelo de calidad ISO/IEC 25010 (ver sección 3.1), el mismo que usa el Plan de Tesis para la dimensión de eficiencia del sistema y sus tres indicadores: comportamiento en el tiempo (I4), utilización de recursos (I5) y cumplimiento de la eficiencia (I6).

#### 1.1.1. Identificación de procesos (macroprocesos y procedimientos)

**Tabla 1**

*Identificación de macroprocesos y procedimientos del sistema*

| ID | Proceso | Actor principal | Estado |
|---|---|---|---|
| P01 | Autenticación y control de roles (JWT, RBAC) | Todos los usuarios | Implementado |
| P02 | Gestión de fichas de clientes | Administrador / Entrenador / Recepcionista | Implementado |
| P03 | Ventas, pagos y membresías | Administrador / Recepcionista | Implementado |
| P04 | Registro de asistencia diaria | Cliente / Administrador / Entrenador / Recepcionista | Implementado |
| P05 | Prescripción y gestión de ejercicios | Entrenador / Administrador | Implementado |
| P06 | Generación de rutinas (motor de recomendación) | Motor de reglas / Entrenador | Implementado |
| P07 | Generación de nutrición (motor de recomendación) | Motor de reglas / Entrenador | Implementado |
| P08 | Control de progreso físico | Cliente / Entrenador | Implementado |
| P09 | Gestión comercial: categorías, productos, proveedores, compras, inventario, ventas | Administrador | Implementado |
| P10 | Avisos y comunicados públicos | Administrador | Implementado |
| P11 | Auditoría y trazabilidad de operaciones críticas | Administrador (panel web) | Implementado |
| P12 | Gestión de entrenadores como entidad de negocio | Administrador (panel web) | Implementado |
| P13 | Configuración de datos de contacto, redes sociales y logo del gimnasio | Administrador (panel web) | Implementado |

*Nota.* Elaboración propia, a partir de las rutas del backend del sistema (`backend/app/routes/`).

Los procesos P09 a P13 (gestión comercial, avisos, auditoría, gestión de entrenadores y configuración del sitio) completan el alcance funcional del sistema definido en el Plan de Tesis, junto a la gestión administrativa y deportiva; sus requerimientos funcionales se detallan en la sección 3.1.

#### 1.1.2. Diagrama de procesos

Flujo general de autenticación y acceso por rol (P01–P08):

**Figura 1**

*Diagrama de flujo: autenticación y acceso por rol (P01–P08)*

```plantuml
@startuml fig01_flujo_autenticacion
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam monochrome false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
skinparam ActivityBackgroundColor #F2F2F2
skinparam ActivityBorderColor #333333
skinparam ActivityDiamondBackgroundColor #FFFFFF
skinparam ActivityDiamondBorderColor #333333
start
:Usuario solicita acceso;
while (¿Posee credenciales válidas?) is (No)
  :Error de autenticación;
  :Usuario solicita acceso;
endwhile (Sí)
:Emitir JWT con el rol del usuario;
switch (Rol)
case (ADMIN)
  :Dashboard general;
  :Clientes / usuarios, membresías, pagos;
case (ENTRENADOR)
  :Gestión deportiva;
  :Ejercicios / comidas, rutinas / nutrición,\nfichas de clientes;
case (RECEPCIONISTA)
  :Atención de mostrador;
  :Clientes / asistencias, membresías y pagos,\nventa de mostrador;
case (CLIENTE)
  :Perfil de socio;
  :Membresía / pagos, rutina / dieta,\nprogreso diario;
endswitch
:Lectura y escritura en PostgreSQL;
stop
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/main.py` y los routers protegidos por rol.

Proceso P09 — gestión comercial:

**Figura 2**

*Diagrama de flujo: proceso P09, gestión comercial (compras y ventas)*

```plantuml
@startuml fig02_flujo_comercial
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam monochrome false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
skinparam ActivityBackgroundColor #F2F2F2
skinparam ActivityBorderColor #333333
skinparam ActivityDiamondBackgroundColor #FFFFFF
skinparam ActivityDiamondBorderColor #333333
start
split
  :Solicitud de venta;
  if (Origen) then (Staff, mostrador)
    :Registrar venta directa;
  else (Cliente, tienda pública)
    :POST /ventas/solicitar;
  endif
  :Venta PENDIENTE;
  if (¿Pago confirmado por el staff?) then (Sí)
    :Venta CONFIRMADA;
    :Movimiento SALIDA_VENTA;
    :Inventario actualizado;
  else (No / anulada)
    :Venta ANULADA;
    :Reversa de stock si ya estaba confirmada;
  endif
split again
  :Compra a proveedor;
  :Compra PENDIENTE;
  if (¿Confirmar compra?) then (Sí)
    :Movimiento ENTRADA_COMPRA;
    :Inventario actualizado;
  else (No)
    :Compra ANULADA;
  endif
end split
stop
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/routes/compras.py` y `backend/app/routes/ventas.py`.

Los procesos P10 a P13 son operaciones de registro, consulta, actualización y baja (CRUD) de menor complejidad, protegidas por rol, por lo que no requieren un diagrama de flujo propio.

Diagrama de proceso con carriles (BPMN) para el flujo de asignación de membresía y registro de pago (P02–P03), el de mayor relevancia de negocio:

**Figura 3**

*Diagrama de proceso con carriles (BPMN): asignación de membresía y registro de pago (P02–P03)*

```plantuml
@startuml fig03_bpmn_membresia_pago
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam monochrome false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
skinparam ActivityBackgroundColor #F2F2F2
skinparam ActivityBorderColor #333333
skinparam ActivityDiamondBackgroundColor #FFFFFF
skinparam ActivityDiamondBorderColor #333333
skinparam SwimlaneBorderColor #333333
|ADMIN|
start
:Registrar cliente;
:Seleccionar plan de membresía;
:Asignar membresía al cliente;
|SISTEMA|
:Calcular fecha de fin;
:Congelar precio_asignado;
|ENTRENADOR|
:Evaluar objetivo y nivel del cliente;
|CLIENTE|
if (¿Acepta el plan?) then (Sí)
  :Realiza el pago;
  |ADMIN|
  repeat
    :Registrar pago;
    |SISTEMA|
    :Validar monto;
  repeat while (¿Monto > 0?) is (No, monto inválido)
  :Registrar pago con estado PAGADO;
else (No)
endif
|ADMIN|
stop
@enduml
```

*Nota.* Elaboración propia, equivalente funcional a un diagrama BPMN de Bizagi, expresado como diagrama de actividad UML con carriles (PlantUML) para mantener una notación uniforme con el resto de diagramas del documento.


### 1.2. Identificación de actores

**Actores de negocio (roles definidos en el sistema):**
- **ADMIN**: administrador del gimnasio, con acceso completo al sistema.
- **ENTRENADOR**: staff deportivo, gestiona clientes, rutinas y nutrición.
- **RECEPCIONISTA**: staff de mostrador; gestiona el registro de clientes, asistencias, asignación de membresías a un cliente ya registrado, pagos y ventas directas. Sin acceso a la definición de planes de membresía, al seguimiento deportivo (progreso, ejercicios, comidas, rutinas, nutrición), a los reportes, ni al resto del módulo de Comercio (categorías, productos, proveedores, compras, inventario) más allá de la búsqueda de un producto por código de barras al vender.
- **CLIENTE**: socio del gimnasio, con acceso a su propia información.
- **Visitante público** (sin autenticarse): consulta la página de inicio, avisos y el catálogo de la tienda.

**Matriz RACI de procesos de negocio** (R = Responsable, A = Aprobador, C = Consultado, I = Informado):

**Tabla 2**

*Matriz RACI de procesos de negocio por rol del sistema*

| Proceso | ADMIN | ENTRENADOR | CLIENTE | RECEPCIONISTA |
|---|---|---|---|---|
| Autenticación y control de roles (P01) | A | I | I | I |
| Gestión de fichas de clientes (P02) | A | R | C | R |
| Ventas, pagos y membresías (P03) | R | C | I | R |
| Registro de asistencia (P04) | A | R | R | R |
| Gestión de ejercicios (P05) | A | R | I | — |
| Generación de rutinas (P06) | A | R | C | — |
| Generación de nutrición (P07) | A | R | C | — |
| Control de progreso físico (P08) | I | C | R | — |
| Gestión comercial (P09) | R | I | C | C |
| Avisos y comunicados (P10) | R | I | I | — |
| Auditoría y trazabilidad (P11) | R | I | I | — |
| Gestión de entrenadores (P12) | R | I | I | — |
| Configuración del sitio (P13) | R | I | I | — |

*Nota.* Elaboración propia, a partir de los permisos por rol definidos en el sistema. La "C" de RECEPCIONISTA en Gestión comercial (P09) corresponde únicamente a la venta de mostrador, no al resto del proceso (categorías, productos, proveedores, compras, inventario), al que no tiene acceso.

**Equipo de desarrollo del proyecto:**
- Keen Guerra Lozano
- Yago Imanol Espinoza Tiza
- Elizabeth Antonela Inciso Aguilar

**Matriz RACI del equipo de desarrollo:**

**Tabla 3**

*Matriz RACI del equipo de desarrollo por actividad*

| Actividad | Keen Guerra Lozano | Yago Espinoza Tiza | Elizabeth Inciso Aguilar |
|---|---|---|---|
| Definición del problema y alcance | C | R | A |
| Levantamiento de requisitos (RF/RNF) | C | R | A |
| Diseño de base de datos y arquitectura | R | C | C |
| Desarrollo backend (FastAPI) | R | C | I |
| Desarrollo frontend (React) | R | C | I |
| Motor de recomendación (rutinas/nutrición) | R | C | I |
| Diseño y ejecución de pruebas | C | C | R |
| Documentación técnica | C | R | A |
| Despliegue (Render) | R | I | I |
| Control de calidad / revisión final | C | C | A |

*Nota.* Elaboración propia. R = Responsable, A = Aprobador, C = Consultado, I = Informado.

### 1.3. Definición del modelo de recomendación

El motor de generación de rutinas y planes nutricionales de GLEYFORGYM es un **sistema de recomendación basado en conocimiento** que combina dos capas: un **motor de reglas determinístico**, que se ejecuta siempre, y un **modelo de lenguaje (Claude, de Anthropic)** como capa opcional de selección. Constituye la inteligencia artificial del sistema porque, conforme a las bases teóricas del Plan de Tesis (sección 2.2.1.1), los sistemas de recomendación basados en conocimiento emplean reglas y criterios explícitos del dominio para sugerir a cada usuario los elementos más adecuados a partir de su información, y porque la capa generativa razona sobre el perfil del cliente para elegir y ordenar esas opciones. No es un modelo de machine learning entrenado con datos del gimnasio; esta decisión de arquitectura se justifica por tres razones:

1. **Trazabilidad y seguridad clínica**: las restricciones médicas del cliente deben excluir determinísticamente ciertos grupos musculares (ej. una lesión de rodilla excluye ejercicios de pierna). Un modelo probabilístico introduciría el riesgo de recomendar, aunque sea ocasionalmente, un ejercicio contraindicado — inaceptable en un contexto de seguridad física.
2. **Volumen de datos insuficiente para entrenamiento supervisado confiable**: el sistema es de reciente despliegue y no cuenta todavía con el historial de uso necesario para entrenar y validar un modelo con métricas estadísticamente significativas (ver limitación detallada más abajo).
3. **Auditabilidad**: cada recomendación puede explicarse exactamente por la regla que la generó, lo cual es relevante tanto para la confianza del entrenador en la herramienta como para la propia evaluación académica del sistema.

**Variables de entrada:**
- Motor de rutinas: objetivo, nivel físico y restricciones médicas del cliente.
- Motor de nutrición: peso, estatura, edad (derivada de la fecha de nacimiento), sexo, nivel de actividad física, objetivo y restricciones alimentarias.

**Algoritmo — rutinas:** reglas que mapean objetivo → series/repeticiones/descanso, y nivel → días de entrenamiento por semana; una tabla de exclusión descarta grupos musculares según la restricción médica declarada. La selección final de ejercicios dentro de cada grupo permitido se realiza aleatoriamente entre los que cumplen los filtros de estado activo y nivel apto.

**Algoritmo — nutrición:** fórmula de Mifflin-St Jeor (`TMB = 10·peso + 6.25·estatura_cm − 5·edad + constante_sexo`, `GET = TMB × multiplicador_de_actividad`), con ajuste calórico según objetivo (déficit de 500 kcal o superávit de 350 kcal) y reparto de macronutrientes (proteína 1.8 g/kg de peso, grasa 25% de las calorías totales, el resto en carbohidratos). Las comidas concretas se seleccionan por cercanía al presupuesto calórico de cada franja horaria, filtradas por objetivo y estado activo.

**Capa de IA generativa:** cuando el sistema tiene configurada una clave de la API de Anthropic, el motor de reglas entrega a Claude únicamente la lista de ejercicios o comidas que ya pasaron todos los filtros (estado activo, nivel, objetivo, restricciones médicas y restricciones alimentarias). Claude elige y ordena las opciones dentro de esa lista —los ejercicios de cada día con sus series, repeticiones, descanso y una justificación breve, o las comidas de cada franja horaria con su porción— y no puede incorporar elementos que no estén en ella. Solo recibe datos biométricos anónimos (código interno, edad, sexo, peso, estatura, nivel y objetivo), nunca el nombre, el DNI, el teléfono ni el correo del cliente. Su respuesta se valida y se descarta si no cumple el formato estructurado exigido, si incluye un elemento fuera de la lista de candidatos o, en nutrición, si las calorías se desvían más de ±5 % del requerimiento del cliente. Ante cualquier fallo (clave no configurada, error de red, tiempo de espera de 20 segundos o respuesta inválida), y tras un reintento, el sistema entrega el resultado del motor de reglas, de modo que siempre se genera una rutina o un plan completo. Las restricciones alimentarias filtran el catálogo de comidas del mismo modo que las restricciones médicas filtran los ejercicios. Si después del filtrado una franja horaria o un grupo muscular se queda sin opciones compatibles, el sistema no omite el filtro: genera la rutina o el plan con lo disponible, deja vacía esa franja, lo informa al entrenador en pantalla y lo registra en el historial de auditoría. Cada resultado registra su origen (Claude o reglas de respaldo) y queda sujeto a la revisión del entrenador, que lo aprueba o lo rechaza; al aprobarlo, el sistema distingue automáticamente si se aprobó tal como se generó (aprobada) o si se editó antes de aprobarse (aprobada con cambios), dato con el que se calcula el indicador I8 del Plan de Tesis (rutinas aprobadas sin modificaciones).

**Evaluación de factibilidad de un modelo predictivo complementario:** se evaluó la posibilidad de incorporar, además del motor de reglas, un modelo de aprendizaje supervisado para predecir la no renovación de membresías (*churn*), usando como variables de entrada la frecuencia de asistencia, los días desde la última visita, los pagos atrasados, el tipo de membresía, el objetivo y la edad del socio, comparando algoritmos como Regresión Logística, Random Forest y XGBoost mediante F1-score, AUC-ROC y matriz de confusión. Esta línea de trabajo queda planteada como una extensión futura del proyecto y no se implementa en la presente versión, dado que el volumen de datos históricos reales disponible en producción aún no es suficiente para entrenar y validar un modelo cuyas métricas sean estadísticamente representativas: reportar cifras de un modelo entrenado sobre una muestra insuficiente produciría resultados poco confiables.

---

## 2. Planificación del proyecto

### 2.1. Plan de trabajo

El cronograma cubre el ciclo completo del proyecto, desde su concepción (enero de 2026) hasta la consolidación final de la documentación (septiembre de 2026). Las etapas de enero a mayo corresponden a los hitos de versión documentados del proyecto (v1.0.0 a v2.1.0); las etapas de junio en adelante se reconstruyen con precisión diaria a partir del historial de control de versiones del repositorio Git.

**Figura 4**

*Cronograma del proyecto*

```mermaid
gantt
    dateFormat YYYY-MM-DD
    title Cronograma del proyecto
    section Fase inicial (analisis y base)
    Analisis y diseño inicial, backend base, CRUDs (v1.0.0) :2026-01-05, 2026-01-15
    Autenticacion JWT, bcrypt, roles (v1.1.0) :2026-01-20, 2026-02-12
    section Motor de recomendacion e integracion
    Motor de rutinas/nutricion, Cloudinary (v2.0.0) :2026-02-13, 2026-04-10
    Rediseño visual, cobertura de pruebas inicial (v2.1.0) :2026-04-11, 2026-05-20
    section Consolidacion en repositorio y despliegue
    Config BD, deploy Render, PostgreSQL produccion :2026-06-02, 2026-06-15
    Documentacion inicial :2026-06-23, 1d
    section Modulo Comercio
    Tienda publica, Ventas, Avisos, Inventario :2026-07-12, 2026-07-13
    section Iteraciones de consolidación
    Iteración 1 (RBAC, motor de reglas, entrenadores) :2026-09-13, 1d
    Iteración 2 (auditoría, recuperación de contraseña, recibos PDF) :2026-09-14, 1d
    Iteración 3 (autogestión de clave, avisos editables, paginación) :2026-09-14, 1d
    Documentación técnica :2026-09-14, 2026-09-15
    section Iteración 4 de consolidación
    Pago por QR de Yape en la tienda en línea :2026-11-09, 2026-11-10
    Saldo pendiente y rol de recepcionista :2026-11-10, 1d
    Motor de rutinas IA - mas ejercicios por dia, piernas en subgrupos :2026-11-10, 1d
    Comprobantes con RUC/IGV, formato ticket 80mm, avisos por WhatsApp :2026-11-12, 1d
    Dashboard (membresias por estado, productos mas vendidos) y reportes :2026-11-12, 1d
    section Iteración 5 de consolidación
    Diseno unificado, modal de confirmacion, codigo de barras :2026-11-14, 1d
    Confirmación manual de todos los pagos :2026-11-14, 1d
    Reportes Excel (general completo y fichas del postest) :2026-11-15, 1d
    Corrección de defectos detectados en pruebas :2026-11-15, 1d
    section Iteración 6 de consolidación
    Correccion de fecha y hora a zona horaria de Peru :2026-11-20, 1d
    Avisos con imagen, configuracion editable del sitio :2026-11-20, 1d
    Ventas rediseñada como tabla :2026-11-20, 1d
```

*Nota.* Elaboración propia, reconstruido a partir del historial de control de versiones del repositorio Git y los hitos de versión documentados del proyecto.

Las fases de enero a mayo (análisis, base del backend, autenticación, motor de recomendación, rediseño visual) representan el grueso del esfuerzo de desarrollo del proyecto; las iteraciones de consolidación de septiembre y noviembre son etapas posteriores y más breves de revisión, mejora y documentación sobre un sistema ya desplegado.

**Recursos del proyecto:**

**Tabla 4**

*Recursos empleados en el proyecto*

| Recurso | Uso | Duración |
|---|---|---|
| Equipo de desarrollo (3 integrantes) | Análisis, desarrollo full-stack, documentación, pruebas y despliegue | Todo el proyecto |
| Render (plan gratuito) | Hosting del backend, frontend y base de datos PostgreSQL | Desde el despliegue inicial |
| Cloudinary (plan gratuito) | CDN de videos e imágenes | Desde la integración del módulo de ejercicios |
| SonarQube (instancia local) | Análisis estático de calidad de código | Continuo durante el desarrollo |
| GitHub Actions (gratuito en repositorio público) | Integración continua: pytest (backend) y lint + Vitest (frontend) en cada *push*/PR a `main` | Desde la primera iteración de consolidación (septiembre de 2026) |
| Brevo (plan gratuito) | Envío real de correo transaccional (verificación de cuenta, recuperación de contraseña) vía su API HTTPS | Desde la incorporación de la verificación de cuenta por correo |

*Nota.* Elaboración propia.

El proyecto no incurrió en gastos económicos directos, ya que todos los servicios externos utilizados operan en su plan gratuito.

### 2.2. Modelo de ciclo de vida

Se adoptó un **ciclo de vida iterativo-incremental**, organizado en fases funcionales que entregan, cada una, una porción del sistema verificable e independientemente desplegable en producción. La elección se sustenta en tres factores del proyecto:

1. **Tamaño del equipo.** Un equipo de tres integrantes no justifica la sobrecarga de coordinación de un marco ágil formal como Scrum (roles dedicados, ceremonias periódicas, backlog gestionado en herramienta dedicada); un ciclo iterativo más ligero permite mantener la misma lógica de entregas cortas y verificables sin ese costo de gestión.
2. **Despliegue continuo real.** A diferencia de un modelo en cascada, cada fase se integra y despliega de inmediato en el entorno de producción de Render, lo que permite validar cada incremento contra el sistema real antes de iniciar la siguiente fase.
3. **Revisión entre fases.** Cada iteración de consolidación parte de una revisión del estado real del sistema (código y documentación) antes de decidir el alcance de la siguiente, lo que cumple la función de una retrospectiva: identificar brechas, corregirlas y dejar registro del cambio.

Etapas internas de cada fase:
1. Revisión del estado real del sistema para identificar la brecha o funcionalidad a resolver.
2. Implementación de la corrección o funcionalidad.
3. Verificación mediante las suites de prueba automatizadas (sección 6) y despliegue.
4. Documentación del cambio.

### 2.3. Definición de roles del equipo

**Tabla 5**

*Roles del equipo de desarrollo*

| Rol | Responsable |
|---|---|
| Analista de requisitos | Yago Espinoza Tiza |
| Arquitecto / Desarrollador full-stack | Keen Guerra Lozano |
| Tester / QA | Elizabeth Inciso Aguilar |
| Documentación técnica | Yago Espinoza Tiza, Elizabeth Inciso Aguilar |
| DevOps (despliegue en Render) | Keen Guerra Lozano |

*Nota.* Elaboración propia.

### 2.4. Herramientas de gestión

El equipo, de tamaño reducido, no empleó herramientas formales de gestión de proyectos (JIRA, Trello, MS Project); la coordinación de tareas se realizó mediante mensajes de commit estructurados por fase, que cumplieron la función de un backlog informal.

**Tabla 6**

*Herramientas y tecnologías empleadas en el proyecto*

| Categoría | Herramienta |
|---|---|
| Comunicación y coordinación | WhatsApp (coordinación diaria) y Google Meet (reuniones) |
| Lenguaje de programación (backend) | Python 3.12 |
| Lenguaje de programación (frontend) | JavaScript (JSX) |
| Framework backend | FastAPI 0.136 + SQLAlchemy 2.0 + Pydantic 2.13 |
| Framework frontend | React 19 + Vite 8 + React Router DOM 7 + Axios 1.15 + Recharts 3.8 |
| Gestor de base de datos | PostgreSQL |
| IDE de desarrollo | Visual Studio Code |
| Prototipos y mockups | Imágenes estáticas |
| Modelado de sistema | PlantUML (diagramas UML y de actividad) y Mermaid (cronograma) |
| Testing backend | pytest, pytest-cov |
| Testing frontend | Vitest, @testing-library/react, @vitest/coverage-v8 |
| Calidad de código | SonarQube (instancia local) |
| Control de versiones | Git + GitHub |
| Integración continua | GitHub Actions |
| Envío de correo transaccional | Brevo (API HTTPS) |

*Nota.* Elaboración propia. WhatsApp (envío de avisos y recordatorios vía enlaces `wa.me`) y Yape/Plin (métodos de pago que el cliente usa y que el staff confirma a mano) no se incluyen en esta tabla: no son herramientas ni librerías integradas al stack de desarrollo, sino canales operativos del negocio sin SDK ni dependencia que instalar.

### 2.5. Planificación de pruebas

La estrategia de pruebas abarca todos los módulos del sistema, incluidos Comercio, Avisos, Auditoría y Entrenadores. Se aplicaron dos estrategias complementarias: pruebas basadas en requisitos (trazabilidad entre requerimientos funcionales y casos de prueba) y pruebas basadas en riesgo, priorizando los módulos que manejan dinero y stock (Pagos, Compras, Ventas). No se incorporó automatización de pruebas end-to-end (Selenium o Cypress no forman parte del stack del proyecto).

---

## 3. Análisis de requisitos

### 3.1. Requerimientos funcionales y no funcionales

Los requerimientos funcionales y no funcionales completos se documentan en la especificación de requisitos del proyecto. A continuación se resume su distribución por módulo:

**Tabla 7**

*Distribución de requerimientos funcionales por módulo*

| Módulo | Requerimientos funcionales | Prioridad predominante |
|---|---|---|
| Usuarios y autenticación | RF-001 a RF-015 | Alta |
| Clientes | RF-016 a RF-035 | Alta |
| Membresías | RF-036 a RF-050 | Alta |
| Cliente-Membresías | RF-051 a RF-065 | Alta |
| Pagos | RF-066 a RF-080 | Alta |
| Asistencias | RF-081 a RF-090 | Alta |
| Progreso físico | RF-091 a RF-110 | Media-Alta |
| Ejercicios | RF-111 a RF-125 | Alta |
| Comidas | RF-126 a RF-135 | Alta |
| Rutinas (motor de reglas) | RF-136 a RF-145 | Alta |
| Nutrición (motor de reglas) | RF-146 a RF-155 | Alta |
| Seguridad y control de acceso | RF-156 a RF-165 | Alta |
| Dashboard y reportes | RF-166 a RF-175 | Media |
| Entrenadores, Avisos, Auditoría | RF-176 a RF-190 | Media-Alta |
| Comercio (categorías, productos, proveedores, compras, inventario, ventas) | RF-191 a RF-224 | Media-Alta |
| Confirmación manual de pagos de autoservicio | RF-225 | Alta |
| Reportes consolidados | RF-226 | Media |
| Avisos con imagen | RF-227 | Baja |
| Configuración del sitio (contacto, redes sociales, logo) | RF-228 a RF-230 | Media-Baja |

*Nota.* Elaboración propia, a partir de la especificación de requerimientos funcionales del proyecto.

Los requerimientos no funcionales (`RNF-001` a `RNF-030`) se organizan según el modelo de calidad ISO/IEC 25010, en ocho categorías: seguridad, rendimiento, disponibilidad, usabilidad, compatibilidad, mantenibilidad, escalabilidad e integración multimedia.



### 3.2. Historias de usuario y criterios de aceptación

Cada requerimiento funcional se tradujo en una o varias historias de usuario con su correspondiente criterio de aceptación. A continuación se presenta una muestra representativa por módulo (el detalle completo de los 226 requerimientos funcionales se encuentra en la especificación de requisitos del proyecto):

**Tabla 8**

*Muestra de historias de usuario y su trazabilidad RF → HU → CP*

| ID | RF | Historia de usuario | Criterio de aceptación | CP relacionados |
|---|---|---|---|---|
| HU-01 | RF-004 | Como administrador, quiero iniciar sesión con correo y contraseña para acceder al panel según mi rol. | El sistema genera un token JWT válido y redirige al panel correspondiente al rol (ADMIN, ENTRENADOR, RECEPCIONISTA o CLIENTE). | CP-001, CP-002, CP-003 |
| HU-02 | RF-016 | Como administrador, quiero registrar un cliente con su ficha biométrica para llevar su historial deportivo. | El cliente queda registrado con DNI único, vinculado a un usuario con rol CLIENTE. | CP-004, CP-017 |
| HU-03 | RF-051 | Como administrador, quiero asignar una membresía a un cliente para formalizar su suscripción. | La fecha de fin se calcula automáticamente y el precio vigente queda congelado en el registro de la asignación. | CP-013, CP-014, CP-015 |
| HU-04 | RF-081 | Como cliente, quiero registrar mi asistencia al ingresar al gimnasio para llevar un historial de mi concurrencia. | La asistencia queda asociada al cliente con fecha y hora de ingreso. | CP-023, CP-025 |
| HU-05 | RF-136 | Como entrenador, quiero generar una rutina para un cliente para ahorrar tiempo de planificación manual. | La rutina generada excluye ejercicios de grupos musculares contraindicados por la restricción médica del cliente. | CP-036, CP-039 |
| HU-06 | RF-146 | Como entrenador, quiero generar un plan nutricional para un cliente según su perfil. | El plan calcula las calorías de mantenimiento mediante la fórmula de Mifflin-St Jeor y distribuye las comidas por franja horaria. | CP-041, CP-042 |
| HU-07 | RF-105 | Como cliente, quiero visualizar mi progreso físico histórico para evaluar mi evolución. | El cliente visualiza únicamente sus propios registros, ordenados cronológicamente. | CP-028, CP-029 |
| HU-08 | RF-191, RF-211 | Como administrador, quiero registrar una venta de productos para controlar los ingresos de la tienda. | El stock del producto se descuenta automáticamente al confirmar la venta. | CP-070, CP-072 |
| HU-09 | RF-180 | Como visitante, quiero consultar los avisos del gimnasio sin necesidad de iniciar sesión. | Solo se muestran los avisos en estado activo a los visitantes no autenticados. | CP-058 |
| HU-10 | RF-185 | Como administrador, quiero consultar el historial de auditoría de operaciones críticas para dar trazabilidad al sistema. | Cada operación crítica (ej. anulación de un pago) genera un registro con usuario, entidad y fecha. | CP-060, CP-061 |

*Nota.* Elaboración propia, a partir de la especificación de requisitos y del catálogo de casos de prueba del proyecto.

La cadena de trazabilidad **RF → HU → CP** queda así verificable de extremo a extremo: por ejemplo, RF-136 (generación de rutinas) se concreta en HU-05, y se valida mediante CP-036 (generar rutina) y CP-039 (validar ejercicios activos).

### 3.3. Priorización de requerimientos

La priorización se realizó mediante la técnica **MoSCoW**, aplicada sobre los módulos del sistema y contrastada con la prioridad asignada a cada requerimiento funcional (sección 3.1), de modo que la clasificación refleje tanto el criterio de negocio como la prioridad Alta/Media/Baja ya documentada por requerimiento:

**Tabla 9**

*Priorización MoSCoW de módulos y funcionalidades*

| Categoría | Módulos / funcionalidades |
|---|---|
| **Must have** (imprescindible) | Autenticación y roles (RF-001 a RF-015, Alta), gestión de clientes (RF-016 a RF-035, Alta), membresías y asignación (RF-036 a RF-065, Alta), pagos (RF-066 a RF-080, Alta), asistencias (RF-081 a RF-090, Alta), motor de recomendación de rutinas y nutrición (RF-136 a RF-155, Alta — es el componente que distingue al sistema del resto de software administrativo de gimnasios) |
| **Should have** (debería tener) | Seguimiento de progreso físico (RF-091 a RF-110, Media-Alta), catálogos de ejercicios y comidas (RF-111 a RF-135, Alta), dashboard de KPIs (RF-166 a RF-175, Media), módulo de Comercio (RF-191 a RF-224, Media-Alta — ya implementado y desplegado, pero no forma parte del núcleo original de gestión deportiva), confirmación manual de pagos de autoservicio y reportes consolidados (RF-225 y RF-226) |
| **Could have** (podría tener) | Avisos editables desde el panel (RF-176 a RF-190, Media-Alta), exportación CSV/PDF, paginación de listados, avisos con imagen y configuración editable de los datos de contacto y el logo del gimnasio (RF-227 a RF-230, Media-Baja) |
| **Won't have** (esta versión) | Pasarela de pago en línea (los pagos por Yape, Plin o efectivo se confirman manualmente por el personal), modelo predictivo de no renovación de membresías |

*Nota.* Elaboración propia.

A diferencia de una clasificación MoSCoW genérica, aquí el motor de recomendación se ubica explícitamente en **Must have**: es el requerimiento de mayor prioridad documentada (RF-136 a RF-155) y el componente que justifica el enfoque de inteligencia artificial del proyecto.

### 3.4. Product backlog

El backlog, reconstruido en orden real de implementación:

1. Configuración de base de datos, modelos iniciales y operaciones CRUD de clientes, membresías y ejercicios.
2. Autenticación: login, JWT, cifrado de contraseñas, roles.
3. Motor de recomendación (rutinas y nutrición), integración con Cloudinary.
4. Rediseño visual de la interfaz, despliegue en Render, migración a PostgreSQL en producción.
5. Módulo de Comercio completo (categorías, productos, proveedores, compras, inventario, ventas, tienda pública) y módulo de Avisos.
6. Primera iteración de consolidación: control de acceso por roles completo, motor de recomendación con restricciones médicas, entidad de entrenadores, indicadores del panel, limitación de intentos de acceso.
7. Segunda iteración de consolidación: auditoría y trazabilidad, recuperación de contraseña, recibos en PDF.
8. Tercera iteración de consolidación: autogestión de contraseñas, avisos editables desde el panel, indicador de asistencias, paginación de listados.
9. Documentación técnica de requisitos, casos de prueba y arquitectura de los módulos de Comercio, Avisos, Auditoría y Entrenadores.
10. Cuarta iteración de consolidación: pago de la tienda en línea mediante código QR de Yape confirmado por el personal; incorporación del rol RECEPCIONISTA; saldo pendiente para membresías pagadas en partes; motor de rutinas con más ejercicios por día y la división "Piernas" separada en subgrupos (Cuádriceps, Gemelos, Glúteos, Femorales); comprobantes de venta con RUC, razón social y desglose de IGV, en formato ticket de 80 mm para impresora térmica; avisos masivos por WhatsApp (cumpleaños, bienvenida, inactividad, feriados); dashboard con gráficos de ingresos, asistencias, membresías por estado y productos más vendidos; reporte de clientes con saldo pendiente.
11. Quinta iteración de consolidación: unificación del diseño visual y modal de confirmación propio; lector de código de barras en Productos, Ventas y Compras; confirmación manual por el personal de todos los pagos (Yape, Plin o efectivo); reporte general del negocio y reporte de apoyo a las fichas de campo del postest, exportables a Excel; corrección de defectos detectados en las pruebas.
12. Sexta iteración de consolidación: corrección del cálculo de fecha y hora para que use siempre la hora de Perú en vez de la hora UTC del servidor; avisos con imagen; configuración editable desde el panel de los datos de contacto, redes sociales, mapa y logo del gimnasio que antes estaban fijos en el código de la página pública; rediseño de Ventas como listado tipo tabla, con el mismo patrón visual que Rutinas generadas.

---

## 4. Diseño y modelado del sistema

### 4.1. Arquitectura del software

La arquitectura general se organiza en capas (presentación → servicios FastAPI → lógica de negocio → datos PostgreSQL → servicios externos). El backend expone 23 routers agrupados por módulo, más un submódulo de inteligencia artificial (el motor de recomendación) y módulos de soporte transversales: limitador de intentos de inicio de sesión, generación de comprobantes en PDF, registro de auditoría y exportación de reportes consolidados y de las fichas del postest a Excel. Todo pago, ya sea en mostrador o de autoservicio desde la tienda en línea, se confirma manualmente por el personal tras verificar la transferencia por Yape o Plin, o el pago en efectivo.

El backend se organiza por módulos, sin capas MVC explícitas: la validación de datos se define con esquemas de Pydantic, la persistencia con modelos de SQLAlchemy, y la lógica de negocio reside en cada módulo de rutas o en el submódulo del motor de recomendación.

### 4.2. Diseño de base de datos

**Modelo conceptual.** El dominio se organiza en dos bloques relacionados: el bloque de gestión deportiva (usuarios → clientes → {asistencias, progreso, membresías, rutinas, nutrición}) y el bloque comercial (productos ↔ inventario ↔ lotes ↔ movimientos de stock ↔ {compras, ventas}).

**Figura 5**

*Modelo conceptual de la base de datos*

```plantuml
@startuml fig05_modelo_conceptual
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
hide circle
hide empty members
skinparam ClassBackgroundColor #F7F7F7
skinparam ClassBorderColor #333333
skinparam PackageBorderColor #777777
left to right direction

package "Gestión deportiva" {
  entity USUARIO
  entity CLIENTE
  entity ENTRENADOR
  entity MEMBRESIA
  entity CLIENTE_MEMBRESIA
  entity PAGO
  entity ASISTENCIA
  entity PROGRESO
  entity RUTINA
  entity RUTINA_EJERCICIO
  entity EJERCICIO
  entity PLAN_NUTRICIONAL
  entity PLAN_COMIDA
  entity COMIDA
}

package "Gestión comercial" {
  entity CATEGORIA
  entity PRODUCTO
  entity INVENTARIO
  entity LOTE
  entity MOVIMIENTO_STOCK
  entity PROVEEDOR
  entity COMPRA
  entity DETALLE_COMPRA
  entity VENTA
  entity DETALLE_VENTA
  entity CONTEO_INVENTARIO
  entity DETALLE_CONTEO_INVENTARIO
}

package "Soporte transversal" {
  entity REGISTRO_AUDITORIA
  entity AVISO
  entity CONFIGURACION_SITIO
  entity ENVIO_WHATSAPP
  entity REGISTRO_TIEMPO_SISTEMA
}

USUARIO ||--o| CLIENTE : tiene
USUARIO ||--o| ENTRENADOR : tiene
CLIENTE ||--o{ CLIENTE_MEMBRESIA : contrata
MEMBRESIA ||--o{ CLIENTE_MEMBRESIA : "es plan de"
CLIENTE_MEMBRESIA ||--o{ PAGO : genera
CLIENTE ||--o{ ASISTENCIA : registra
CLIENTE ||--o{ PROGRESO : registra
CLIENTE ||--o{ RUTINA : recibe
RUTINA ||--|{ RUTINA_EJERCICIO : contiene
EJERCICIO ||--o{ RUTINA_EJERCICIO : "se usa en"
CLIENTE ||--o{ PLAN_NUTRICIONAL : recibe
PLAN_NUTRICIONAL ||--|{ PLAN_COMIDA : contiene
COMIDA ||--o{ PLAN_COMIDA : "se usa en"

CATEGORIA ||--o{ PRODUCTO : agrupa
PRODUCTO ||--|| INVENTARIO : tiene
PRODUCTO ||--o{ LOTE : "se almacena en"
PRODUCTO ||--o{ MOVIMIENTO_STOCK : registra
PROVEEDOR ||--o{ COMPRA : abastece
COMPRA ||--|{ DETALLE_COMPRA : detalla
PRODUCTO ||--o{ DETALLE_COMPRA : "se adquiere en"
VENTA ||--|{ DETALLE_VENTA : detalla
PRODUCTO ||--o{ DETALLE_VENTA : "se vende en"
CONTEO_INVENTARIO ||--|{ DETALLE_CONTEO_INVENTARIO : detalla
PRODUCTO ||--o{ DETALLE_CONTEO_INVENTARIO : "se cuenta en"

USUARIO ||--o{ REGISTRO_AUDITORIA : realiza
CLIENTE ||--o{ ENVIO_WHATSAPP : recibe
USUARIO ||--o{ ENVIO_WHATSAPP : registra
USUARIO ||--o{ CONTEO_INVENTARIO : realiza
USUARIO ||--o{ RUTINA : revisa
USUARIO ||--o{ PLAN_NUTRICIONAL : revisa
CLIENTE ||--o{ VENTA : realiza
USUARIO ||--o{ VENTA : registra
USUARIO ||--o{ COMPRA : registra
USUARIO ||--o{ MOVIMIENTO_STOCK : registra
LOTE ||--o{ MOVIMIENTO_STOCK : afecta
LOTE ||--o{ DETALLE_VENTA : "se vende de"
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/models.py`. El diagrama muestra las 31 entidades del esquema físico, agrupadas en gestión deportiva, gestión comercial y soporte transversal (auditoría, avisos, configuración del sitio, envíos por WhatsApp e instrumentación del postest); los atributos de cada tabla se detallan en las Figuras 6a y 6b.

**Primera forma normal (1FN).** Se eliminaron los grupos repetitivos: las medidas corporales del progreso físico se almacenan en columnas atómicas independientes (brazo izquierdo, brazo derecho, pierna izquierda, pierna derecha, pecho, cintura) en lugar de una lista o campo compuesto.

**Modelo lógico.** El esquema físico implementado comprende 31 tablas en PostgreSQL, con sus tipos de datos y restricciones definidos mediante SQLAlchemy. El monto pagado y el saldo pendiente de una membresía se calculan a partir de los pagos registrados, sin columnas adicionales; el RUC, la razón social y el desglose de IGV del comprobante se obtienen de variables de entorno del servidor, sin tabla propia, por ser datos fiscales de ciclo de cambio distinto al resto; el rol RECEPCIONISTA tampoco agrega una tabla, ya que es un valor más del campo `rol` de Usuario; y los datos de contacto, redes sociales, mapa y logo que se muestran en la página pública sí tienen una tabla propia (`ConfiguracionSitio`, fila única), por ser datos operativos que el administrador cambia desde el panel sin necesitar un nuevo despliegue. Los dos diagramas siguientes muestran el modelo lógico completo de las 31 tablas, con su cardinalidad, divididos en bloque deportivo (Figura 6a) y bloque comercial y de soporte transversal (Figura 6b):

**Figura 6a**

*Modelo lógico de la base de datos (1/2): bloque deportivo*

```plantuml
@startuml fig06a_modelo_logico_deportivo
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
hide circle
skinparam linetype ortho
skinparam ClassBackgroundColor #F7F7F7
skinparam ClassBorderColor #333333
skinparam ClassAttributeIconSize 0

entity "Usuario" as USUARIO {
  * id_usuario : int <<PK>>
  --
  correo : varchar <<UK>>
  password_hash : varchar
  rol : varchar
  estado : varchar
  fecha_creacion : datetime
  reset_token : varchar(100)
  reset_token_expira : datetime
  correo_verificado : boolean
  token_verificacion : varchar(100)
  token_verificacion_expira : datetime
}
entity "Cliente" as CLIENTE {
  * id_cliente : int <<PK>>
  --
  id_usuario : int <<FK>> <<UK>>
  dni : varchar(8) <<UK>>
  nombres : varchar
  apellidos : varchar
  telefono : varchar
  fecha_nacimiento : date
  sexo : varchar
  direccion : varchar
  edad : int
  peso : float
  estatura : float
  objetivo : varchar
  nivel : varchar
  restricciones_medicas : varchar
  restricciones_otras : varchar
  nivel_actividad : varchar(30)
  restricciones_alimentarias : varchar
  peso_actualizado_en : datetime
  fecha_registro : datetime
  estado : varchar
}
entity "Entrenador" as ENTRENADOR {
  * id_entrenador : int <<PK>>
  --
  id_usuario : int <<FK>> <<UK>>
  dni : varchar(8) <<UK>>
  nombres : varchar
  apellidos : varchar
  telefono : varchar
  especialidad : varchar
  estado : varchar
}
entity "Membresia" as MEMBRESIA {
  * id_membresia : int <<PK>>
  --
  nombre : varchar
  descripcion : varchar
  duracion_dias : int
  precio : float
  beneficios : varchar
  estado : varchar
}
entity "ClienteMembresia" as CLIENTE_MEMBRESIA {
  * id_cliente_membresia : int <<PK>>
  --
  id_cliente : int <<FK>>
  id_membresia : int <<FK>>
  fecha_inicio : date
  fecha_fin : date
  estado : varchar
  precio_asignado : float
}
entity "Pago" as PAGO {
  * id_pago : int <<PK>>
  --
  id_cliente : int <<FK>>
  id_cliente_membresia : int <<FK>>
  monto : float
  metodo_pago : varchar(50)
  fecha_pago : date
  estado : varchar(30)
  observacion : varchar
  id_transaccion_externa : varchar(100)
  origen : varchar(20)
}
entity "Asistencia" as ASISTENCIA {
  * id_asistencia : int <<PK>>
  --
  id_cliente : int <<FK>>
  fecha : date
  hora_entrada : time
  hora_salida : time
  observacion : varchar
  estado : varchar
}
entity "Progreso" as PROGRESO {
  * id_progreso : int <<PK>>
  --
  id_cliente : int <<FK>>
  peso : float
  porcentaje_grasa : float
  masa_grasa : float
  masa_magra : float
  medida_pecho : float
  medida_cintura : float
  medida_brazo_izquierdo : float
  medida_brazo_derecho : float
  medida_pierna_izquierda : float
  medida_pierna_derecha : float
  fecha_registro : date
  observacion : varchar
}
entity "Rutina" as RUTINA {
  * id_rutina : int <<PK>>
  --
  id_cliente : int <<FK>>
  revisado_por : int <<FK>>
  nombre : varchar
  objetivo : varchar
  nivel : varchar
  descripcion : varchar
  dias_semana : int
  generada_por_ia : boolean
  fecha_creacion : datetime
  estado : varchar
  estado_revision : varchar(30)
  fecha_revision : datetime
  observaciones_revision : text
  editado_antes_revision : boolean
  origen_ia : varchar(20)
  modelo_ia : varchar(50)
  tiempo_respuesta_ms : int
  justificacion_ia : text
}
entity "RutinaEjercicio" as RUTINA_EJERCICIO {
  * id_rutina_ejercicio : int <<PK>>
  --
  id_rutina : int <<FK>>
  id_ejercicio : int <<FK>>
  nombre_ejercicio : varchar
  grupo_muscular : varchar
  series : int
  repeticiones : varchar
  descanso_segundos : int
  dia_semana : varchar
  orden : int
}
entity "Ejercicio" as EJERCICIO {
  * id_ejercicio : int <<PK>>
  --
  nombre : varchar(100)
  grupo_muscular : varchar(50)
  nivel : varchar(50)
  objetivo : varchar(100)
  descripcion : text
  instrucciones : text
  video_url : text
  cloudinary_public_id : varchar(255)
  imagen_referencial_url : text
  cloudinary_public_id_imagen : varchar(255)
  estado : varchar(20)
  restricciones : varchar
}
entity "PlanNutricional" as PLAN_NUTRICIONAL {
  * id_plan : int <<PK>>
  --
  id_cliente : int <<FK>>
  revisado_por : int <<FK>>
  objetivo : varchar
  calorias_diarias : int
  proteinas : int
  carbohidratos : int
  grasas : int
  calorias_reales : int
  proteinas_reales : int
  carbohidratos_reales : int
  grasas_reales : int
  restricciones : varchar
  generada_por_ia : boolean
  fecha_creacion : datetime
  estado : varchar
  estado_revision : varchar(30)
  fecha_revision : datetime
  observaciones_revision : text
  editado_antes_revision : boolean
  fuente_peso : varchar(20)
  peso_usado : float
  ajuste_tendencia_kcal : int
  justificacion_ajuste : text
  origen_ia : varchar(20)
  modelo_ia : varchar(50)
  tiempo_respuesta_ms : int
  justificacion_ia : text
}
entity "PlanComida" as PLAN_COMIDA {
  * id_comida : int <<PK>>
  --
  id_plan : int <<FK>>
  id_comida_catalogo : int <<FK>>
  tipo_comida : varchar
  descripcion : varchar
  calorias_aprox : int
  hora_recomendada : varchar
}
entity "Comida" as COMIDA {
  * id_comida_catalogo : int <<PK>>
  --
  nombre : varchar
  tipo_comida : varchar
  descripcion : varchar
  calorias : int
  proteinas : int
  carbohidratos : int
  grasas : int
  objetivo : varchar
  estado : varchar
  restricciones : varchar
}
entity "RegistroAuditoria" as REGISTRO_AUDITORIA {
  * id_registro : int <<PK>>
  --
  id_usuario : int <<FK>>
  correo_usuario : varchar
  accion : varchar(30)
  entidad : varchar(50)
  id_entidad : int
  detalle : varchar
  fecha : datetime
}

USUARIO ||--o| CLIENTE
USUARIO ||--o| ENTRENADOR
CLIENTE ||--o{ CLIENTE_MEMBRESIA
MEMBRESIA ||--o{ CLIENTE_MEMBRESIA
CLIENTE_MEMBRESIA ||--o{ PAGO
CLIENTE ||--o{ PAGO
CLIENTE ||--o{ ASISTENCIA
CLIENTE ||--o{ PROGRESO
CLIENTE ||--o{ RUTINA
USUARIO ||--o{ RUTINA : revisa
RUTINA ||--|{ RUTINA_EJERCICIO
EJERCICIO ||--o{ RUTINA_EJERCICIO
CLIENTE ||--o{ PLAN_NUTRICIONAL
USUARIO ||--o{ PLAN_NUTRICIONAL : revisa
PLAN_NUTRICIONAL ||--|{ PLAN_COMIDA
COMIDA ||--o{ PLAN_COMIDA
USUARIO ||--o{ REGISTRO_AUDITORIA
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/models.py`. Primera parte del modelo lógico (bloque deportivo); continúa en la Figura 6b. El nombre de la membresía, el monto pagado y el saldo pendiente de `ClienteMembresia` no son columnas almacenadas, sino propiedades calculadas a partir de los pagos asociados (ver Figura 8).

**Figura 6b**

*Modelo lógico de la base de datos (2/2): bloque comercial y soporte transversal*

```plantuml
@startuml fig06b_modelo_logico_comercial
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
hide circle
skinparam linetype ortho
skinparam ClassBackgroundColor #F7F7F7
skinparam ClassBorderColor #333333
skinparam ClassAttributeIconSize 0

entity "Usuario" as USUARIO {
  * id_usuario : int <<PK>>
}
entity "Cliente" as CLIENTE {
  * id_cliente : int <<PK>>
}

entity "Categoria" as CATEGORIA {
  * id_categoria : int <<PK>>
  --
  nombre : varchar(100) <<UK>>
  descripcion : text
  estado : varchar(20)
  fecha_creacion : datetime
}
entity "Producto" as PRODUCTO {
  * id_producto : int <<PK>>
  --
  id_categoria : int <<FK>>
  nombre : varchar(150)
  descripcion : text
  imagen_url : text
  cloudinary_public_id : varchar(255)
  codigo_barras : varchar(50) <<UK>>
  precio_compra : float
  precio_venta : float
  unidad_medida : varchar(30)
  stock_minimo : float
  controla_lote : boolean
  controla_vencimiento : boolean
  visible_tienda : boolean
  estado : varchar(20)
  fecha_creacion : datetime
}
entity "Inventario" as INVENTARIO {
  * id_inventario : int <<PK>>
  --
  id_producto : int <<FK>> <<UK>>
  stock_actual : float
  stock_minimo : float
  ultimo_costo : float
  fecha_actualizacion : datetime
}
entity "Lote" as LOTE {
  * id_lote : int <<PK>>
  --
  id_producto : int <<FK>>
  numero_lote : varchar(50)
  cantidad : float
  fecha_vencimiento : date
  fecha_ingreso : datetime
  estado : varchar(20)
}
entity "MovimientoStock" as MOVIMIENTO_STOCK {
  * id_movimiento : int <<PK>>
  --
  id_producto : int <<FK>>
  id_lote : int <<FK>>
  id_usuario : int <<FK>>
  tipo_movimiento : varchar(30)
  referencia_tipo : varchar(30)
  referencia_id : int
  cantidad : float
  costo_unitario : float
  descripcion : text
  fecha_movimiento : datetime
}
entity "Proveedor" as PROVEEDOR {
  * id_proveedor : int <<PK>>
  --
  razon_social : varchar(150)
  ruc : varchar(20)
  telefono : varchar(20)
  correo : varchar(100)
  direccion : varchar(200)
  contacto : varchar(100)
  estado : varchar(20)
  fecha_creacion : datetime
}
entity "Compra" as COMPRA {
  * id_compra : int <<PK>>
  --
  id_proveedor : int <<FK>>
  id_usuario : int <<FK>>
  fecha_compra : datetime
  subtotal : float
  igv : float
  total : float
  estado : varchar(20)
  observaciones : text
  created_at : datetime
  updated_at : datetime
}
entity "DetalleCompra" as DETALLE_COMPRA {
  * id_detalle_compra : int <<PK>>
  --
  id_compra : int <<FK>>
  id_producto : int <<FK>>
  cantidad : float
  precio_unitario : float
  subtotal : float
}
entity "Venta" as VENTA {
  * id_venta : int <<PK>>
  --
  id_cliente : int <<FK>>
  id_usuario : int <<FK>>
  fecha_venta : datetime
  subtotal : float
  descuento : float
  total : float
  metodo_pago : varchar(50)
  estado : varchar(20)
  observaciones : text
  id_transaccion_externa : varchar(100)
  created_at : datetime
  updated_at : datetime
}
entity "DetalleVenta" as DETALLE_VENTA {
  * id_detalle_venta : int <<PK>>
  --
  id_venta : int <<FK>>
  id_producto : int <<FK>>
  id_lote : int <<FK>>
  cantidad : float
  precio_unitario : float
  descuento : float
  subtotal : float
}
entity "ConteoInventario" as CONTEO_INVENTARIO {
  * id_conteo : int <<PK>>
  --
  id_usuario : int <<FK>>
  fecha : datetime
  observaciones : text
}
entity "DetalleConteoInventario" as DETALLE_CONTEO_INVENTARIO {
  * id_detalle_conteo : int <<PK>>
  --
  id_conteo : int <<FK>>
  id_producto : int <<FK>>
  stock_sistema : float
  stock_fisico : float
  diferencia : float
}
entity "Aviso" as AVISO {
  * id_aviso : int <<PK>>
  --
  titulo : varchar(150)
  contenido : text
  tipo : varchar(30)
  fecha_evento : date
  estado : varchar
  fecha_creacion : datetime
  imagen_url : text
  cloudinary_public_id : varchar(255)
}
entity "ConfiguracionSitio" as CONFIGURACION_SITIO {
  * id : int <<PK>>
  --
  telefono : varchar(30)
  email : varchar(100)
  direccion : varchar(200)
  facebook_url : text
  instagram_url : text
  tiktok_url : text
  whatsapp_numero : varchar(30)
  mapa_embed_url : text
  logo_url : text
  cloudinary_public_id_logo : varchar(255)
}
entity "EnvioWhatsApp" as ENVIO_WHATSAPP {
  * id_envio : int <<PK>>
  --
  id_cliente : int <<FK>>
  id_usuario : int <<FK>>
  tipo : varchar(30)
  fecha_envio : datetime
}
entity "RegistroTiempoSistema" as REGISTRO_TIEMPO_SISTEMA {
  * id_registro : int <<PK>>
  --
  metodo : varchar(10)
  ruta : varchar(200)
  modulo : varchar(50)
  duracion_ms : float
  fecha : datetime
}

CATEGORIA ||--o{ PRODUCTO
PRODUCTO ||--|| INVENTARIO
PRODUCTO ||--o{ LOTE
PRODUCTO ||--o{ MOVIMIENTO_STOCK
LOTE ||--o{ MOVIMIENTO_STOCK
USUARIO ||--o{ MOVIMIENTO_STOCK
PROVEEDOR ||--o{ COMPRA
USUARIO ||--o{ COMPRA
COMPRA ||--|{ DETALLE_COMPRA
PRODUCTO ||--o{ DETALLE_COMPRA
CLIENTE ||--o{ VENTA
USUARIO ||--o{ VENTA
VENTA ||--|{ DETALLE_VENTA
PRODUCTO ||--o{ DETALLE_VENTA
LOTE ||--o{ DETALLE_VENTA
CONTEO_INVENTARIO ||--|{ DETALLE_CONTEO_INVENTARIO
PRODUCTO ||--o{ DETALLE_CONTEO_INVENTARIO
USUARIO ||--o{ CONTEO_INVENTARIO
CLIENTE ||--o{ ENVIO_WHATSAPP
USUARIO ||--o{ ENVIO_WHATSAPP
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/models.py`. Segunda parte del modelo lógico (bloque comercial y soporte transversal), continuación de la Figura 6a. `Usuario` y `Cliente` se muestran aquí solo con su llave primaria, por ser las tablas referenciadas desde este bloque; su detalle completo está en la Figura 6a.

**Segunda forma normal (2FN) y relaciones N:M.** Las relaciones muchos-a-muchos se resuelven mediante tablas intermedias: `cliente_membresias` (entre clientes y membresías, con la fecha de asignación y el precio vigente al momento de la asignación), y `detalle_compras`/`detalle_ventas` (entre compras/ventas y productos, con cantidad y precio unitario). No existen dependencias parciales sobre claves compuestas.

**Modelo físico (3FN) y excepciones intencionales.** El esquema se encuentra en tercera forma normal, con dos excepciones deliberadas, que responden a decisiones de diseño y no a errores:

1. El campo `precio_asignado` en `cliente_membresias` almacena una copia del precio de la membresía al momento de la asignación, para que cambios posteriores en el precio del plan no alteren retroactivamente el monto ya contratado por un socio.
2. El modelo `Pago` guarda tanto `id_cliente` como `id_cliente_membresia`, aunque el cliente ya es derivable a través de `cliente_membresias.id_cliente`, lo cual es, en sentido estricto, una dependencia transitiva. Es intencional por **rendimiento de consulta**: la consulta de pagos por cliente, la más frecuente del módulo de pagos, filtra directamente por `Pago.id_cliente` sin necesitar un JOIN contra `cliente_membresias`. La columna `id_cliente_membresia` admite valores nulos a nivel de base de datos por compatibilidad con registros históricos, pero la validación de entrada la exige como obligatoria al crear un pago nuevo; exigirla también como `NOT NULL` en la base de datos habría requerido una migración retroactiva de los pagos antiguos registrados sin membresía asociada.

### 4.3. Modelado del sistema (UML)

#### 4.3.1. Diagrama de casos de uso

**Figura 7**

*Diagrama de casos de uso*

```plantuml
@startuml fig07_casos_de_uso
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
left to right direction
skinparam actorStyle stick
skinparam UsecaseBackgroundColor #F7F7F7
skinparam UsecaseBorderColor #333333
skinparam RectangleBorderColor #333333
skinparam ActorBorderColor #333333

actor "Visitante público" as Publico
actor "CLIENTE" as Cliente
actor "RECEPCIONISTA" as Recepcion
actor "ENTRENADOR" as Entrenador
actor "ADMIN" as Admin

rectangle "Sistema GleyforGym" {
  usecase "UC1 Ver landing" as UC1
  usecase "UC2 Ver avisos" as UC2
  usecase "UC3 Ver productos en tienda" as UC3
  usecase "UC4 Ver mi perfil, rutina,\nnutrición y progreso" as UC4
  usecase "UC5 Ver mi membresía y pagos" as UC5
  usecase "UC6 Registrar asistencia" as UC6
  usecase "UC7 Solicitar compra en tienda" as UC7
  usecase "UC8 Gestionar clientes,\nejercicios y comidas" as UC8
  usecase "UC9 Generar rutina y nutrición" as UC9
  usecase "UC10 Gestionar usuarios,\nmembresías y pagos" as UC10
  usecase "UC11 Gestionar Comercio" as UC11
  usecase "UC12 Gestionar avisos" as UC12
  usecase "UC13 Consultar auditoría" as UC13
  usecase "UC14 Gestionar clientes\ny asistencias" as UC14
  usecase "UC15 Asignar membresía\ny confirmar pago" as UC15
  usecase "UC16 Registrar venta\nde mostrador" as UC16
  usecase "UC17 Configurar datos de\ncontacto, redes y logo" as UC17
}

Publico --> UC1
Publico --> UC2
Publico --> UC3
Cliente --> UC4
Cliente --> UC5
Cliente --> UC6
Cliente --> UC7
Recepcion --> UC14
Recepcion --> UC15
Recepcion --> UC16
Entrenador --> UC8
Entrenador --> UC9
UC8 <-- Admin
UC9 <-- Admin
UC10 <-- Admin
UC11 <-- Admin
UC12 <-- Admin
UC13 <-- Admin
UC14 <-- Admin
UC15 <-- Admin
UC16 <-- Admin
UC17 <-- Admin
@enduml
```

*Nota.* Elaboración propia, a partir de las rutas y permisos por rol verificados en `backend/app/routes/`. RECEPCIONISTA no tiene acceso a UC9, UC11 (fuera de la venta de mostrador, ya cubierta en UC16), UC12, UC13 ni UC17.

#### 4.3.2. Diagrama de clases (modelo de datos)

**Figura 8**

*Diagrama de clases (modelo de datos)*

```plantuml
@startuml fig08_diagrama_clases
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
hide empty members
hide circle
skinparam ClassBackgroundColor #F7F7F7
skinparam ClassBorderColor #333333
skinparam PackageBorderColor #777777
skinparam ClassAttributeIconSize 0

package "Gestión deportiva" {
  class Usuario {
    id_usuario : int
    correo : str
    password_hash : str
    rol : str
  }
  class Cliente {
    id_cliente : int
    dni : str
    nombres : str
    objetivo : str
    nivel : str
    restricciones_medicas : str
  }
  class Entrenador {
    dni : str
    nombres : str
    apellidos : str
    telefono : str
    especialidad : str
    estado : str
  }
  class Membresia {
    id_membresia : int
    nombre : str
    duracion_dias : int
    precio : float
  }
  class ClienteMembresia {
    fecha_inicio : date
    fecha_fin : date
    precio_asignado : float
    estado : str
    monto_pagado() : float
    saldo_pendiente() : float
  }
  class Pago {
    id_pago : int
    monto : float
    estado : str
  }
  class Asistencia
  class Progreso {
    medida_brazo_izquierdo : float
    medida_brazo_derecho : float
    medida_pierna_izquierda : float
    medida_pierna_derecha : float
    medida_pecho : float
    medida_cintura : float
  }
  class Rutina
  class RutinaEjercicio
  class Ejercicio
  class PlanNutricional
  class PlanComida
  class Comida
}

package "Gestión comercial" {
  class Categoria
  class Producto
  class Inventario
  class Lote
  class MovimientoStock
  class Proveedor
  class Compra {
    igv : float
  }
  class DetalleCompra
  class Venta
  class DetalleVenta
  class ConteoInventario
  class DetalleConteoInventario
}

package "Soporte transversal" {
  class RegistroAuditoria
  class Aviso
  class ConfiguracionSitio
  class EnvioWhatsApp
  class RegistroTiempoSistema
}

Usuario "1" -- "0..1" Cliente
Usuario "1" -- "0..1" Entrenador
Cliente "1" --> "*" Asistencia
Cliente "1" --> "*" Progreso
Cliente "1" --> "*" ClienteMembresia
ClienteMembresia "*" --> "1" Membresia
ClienteMembresia "1" --> "*" Pago
Cliente "1" --> "*" Rutina
Rutina "1" *-- "*" RutinaEjercicio
RutinaEjercicio "*" --> "1" Ejercicio
Cliente "1" --> "*" PlanNutricional
PlanNutricional "1" *-- "*" PlanComida
PlanComida "*" --> "1" Comida

Categoria "1" --> "*" Producto
Producto "1" -- "1" Inventario
Producto "1" --> "*" Lote
Producto "1" --> "*" MovimientoStock
Proveedor "1" --> "*" Compra
Compra "1" *-- "*" DetalleCompra
DetalleCompra "*" --> "1" Producto
Venta "1" *-- "*" DetalleVenta
DetalleVenta "*" --> "1" Producto
ConteoInventario "1" *-- "*" DetalleConteoInventario
DetalleConteoInventario "*" --> "1" Producto

Usuario "1" --> "*" RegistroAuditoria
Cliente "1" --> "*" EnvioWhatsApp
Usuario "1" --> "*" EnvioWhatsApp
Usuario "1" --> "*" ConteoInventario
Usuario "1" --> "*" Rutina : revisa
Usuario "1" --> "*" PlanNutricional : revisa
Cliente "1" --> "*" Venta
Usuario "1" --> "*" Venta
Usuario "1" --> "*" Compra
Usuario "1" --> "*" MovimientoStock
Lote "1" --> "*" MovimientoStock
Lote "1" --> "*" DetalleVenta
Comida -[hidden]down- Categoria
Comida -[hidden]down- Proveedor
Pago -[hidden]down- ConteoInventario
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/models.py`. Incluye las 31 clases del modelo de datos con sus multiplicidades; se detallan los atributos de las clases centrales del bloque deportivo, y el detalle de columnas de todas las tablas está en las Figuras 6a y 6b. `monto_pagado()` y `saldo_pendiente()` se muestran como métodos, no como atributos, porque son propiedades calculadas a partir de los pagos asociados y no columnas almacenadas.

#### 4.3.3. Diagrama de secuencia — inicio de sesión

**Figura 9**

*Diagrama de secuencia: inicio de sesión*

```plantuml
@startuml fig09_secuencia_login
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
skinparam ParticipantBackgroundColor #F7F7F7
skinparam ParticipantBorderColor #333333
skinparam ActorBorderColor #333333
skinparam SequenceLifeLineBorderColor #777777
autonumber
actor Usuario as U
participant "React\n(Login.jsx)" as F
participant "FastAPI\n(/usuarios/login)" as A
database "PostgreSQL" as DB
U -> F : correo + contraseña
F -> A : POST /usuarios/login
activate A
A -> DB : SELECT usuario WHERE correo
DB --> A : usuario + password_hash
A -> A : verificar bcrypt y límite de intentos
alt credenciales válidas
  A --> F : JWT {id_usuario, rol}
  F -> F : almacenar sesión local
  F --> U : redirige al panel según el rol
else credenciales inválidas o límite superado
  A --> F : 401 / 429
  F --> U : mensaje de error
end
deactivate A
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/routes/usuarios.py` y `backend/app/security.py`.

#### 4.3.4. Diagrama de secuencia — generación de rutina

**Figura 10**

*Diagrama de secuencia: generación de rutina*

```plantuml
@startuml fig10_secuencia_rutina
skinparam defaultFontName Arial
skinparam defaultFontSize 13
skinparam shadowing false
skinparam backgroundColor white
skinparam ArrowColor #333333
skinparam roundcorner 6
skinparam ParticipantBackgroundColor #F7F7F7
skinparam ParticipantBorderColor #333333
skinparam ActorBorderColor #333333
skinparam SequenceLifeLineBorderColor #777777
autonumber
actor "Cliente / Entrenador" as C
participant "React" as F
participant "FastAPI\n(/ia/rutina/generar)" as A
database "PostgreSQL" as DB
C -> F : solicita generar rutina
F -> A : POST /ia/rutina/generar/{id_cliente}
activate A
A -> DB : obtener objetivo, nivel y restricciones
DB --> A : perfil del cliente
A -> A : excluir grupos musculares por restricción
A -> DB : seleccionar ejercicios activos filtrados
DB --> A : ejercicios candidatos
A -> A : aplicar reglas de series, repeticiones y días
A -> DB : registrar rutina generada
A --> F : rutina generada
deactivate A
F --> C : mostrar rutina por día
@enduml
```

*Nota.* Elaboración propia, a partir de `backend/app/ia/rutina/recomendador_rutinas.py`.

### 4.4. Modelado de interfaces (prototipos)

Se diseñó un mockup del panel administrativo web en estilo visual "Dark Luxury Glassmorphic", que corresponde directamente al dashboard implementado en el sistema. Las capturas siguientes muestran las pantallas principales tal como quedaron implementadas:

**Figura 11**

*Pantalla de inicio de sesión del panel administrativo*

*(captura de pantalla)*

*Nota.* Fuente: panel administrativo, `http://localhost:5173/login`.

**Figura 12**

*Panel principal (dashboard) por rol: (a) ADMIN, (b) ENTRENADOR, (c) CLIENTE*

*(capturas de pantalla, una por rol)*

*Nota.* Fuente: panel administrativo, `/dashboard`, iniciando sesión sucesivamente con un usuario de cada rol.

**Figura 13**

*Gestión de clientes: listado y formulario de ficha biométrica*

*(captura de pantalla)*

*Nota.* Fuente: panel administrativo, `/clientes`.

**Figura 14**

*Generación de rutina y plan nutricional por el motor de recomendación*

*(captura de pantalla)*

*Nota.* Fuente: panel administrativo, `/rutinas` y `/nutricion`.

---

## 5. Desarrollo y codificación del sistema

### 5.1. Implementación de funcionalidades

La implementación siguió el backlog retrospectivo descrito en la sección 3.4, ejecutado en las siguientes fases (fechas tomadas del cronograma de la sección 2.1):

**Tabla 10**

*Fases de implementación y entregables*

| Fase | Fecha | Funcionalidades | Entregable |
|---|---|---|---|
| 1 — Base | Ene 2026 | Modelos iniciales, CRUDs de clientes/membresías/ejercicios | Backend funcional en SQLite (v1.0.0) |
| 2 — Seguridad | Ene–Feb 2026 | Login, JWT, cifrado de contraseñas, roles | Autenticación completa (v1.1.0) |
| 3 — Motor de recomendación | Feb–Abr 2026 | Motor de rutinas y nutrición, integración Cloudinary | Generación de rutinas/planes desplegada (v2.0.0) |
| 4 — Interfaz | Abr–May 2026 | Rediseño visual, primera cobertura de pruebas | Panel administrativo estable (v2.1.0) |
| 5 — Despliegue | Jun 2026 | Configuración de Render, migración a PostgreSQL | Sistema accesible públicamente |
| 6 — Comercio | Jul 2026 | Categorías, productos, proveedores, compras, inventario, ventas, avisos | Tienda pública y gestión de inventario desplegadas |
| 7 — Consolidación 1 | Sep 2026 | RBAC completo, motor de recomendación con restricciones médicas, entrenadores, limitador de intentos | Sistema con control de acceso reforzado |
| 8 — Consolidación 2 | Sep 2026 | Auditoría, recuperación de contraseña, recibos PDF | Trazabilidad y comprobantes desplegados |
| 9 — Consolidación 3 | Sep 2026 | Autogestión de contraseñas, avisos editables, indicadores de asistencia, paginación | Panel administrativo completo |
| 10 — Documentación técnica | Sep 2026 | Documentación de requisitos, casos de prueba y arquitectura | Documentación técnica consistente con el sistema |
| 11 — Consolidación 4 | 9–12 Nov 2026 | Pago por QR de Yape en la tienda en línea, rol RECEPCIONISTA, saldo pendiente, motor de rutinas con más ejercicios por día y piernas en subgrupos, comprobantes con RUC/IGV en formato ticket de 80 mm, avisos masivos por WhatsApp, dashboard con nuevos gráficos y reportes | Tienda, dashboard y comprobantes mejorados |
| 12 — Consolidación 5 | 14–15 Nov 2026 | Diseño unificado y modal de confirmación propio, lector de código de barras, confirmación manual de todos los pagos, reporte Excel general del negocio y de apoyo a las fichas del postest (F-04 a F-18), corrección de defectos | Pagos sin dependencia de terceros y reportes listos para el postest |
| 13 — Documentación final | Nov 2026 | Redacción de la intervención metodológica del sistema | Documentación de tesis consistente con el sistema |
| 14 — Consolidación 6 | 20 Nov 2026 | Corrección de fecha y hora a la zona horaria de Perú, avisos con imagen, configuración editable de contacto/redes/logo del gimnasio, Ventas rediseñada como tabla | Fecha de negocio correcta y datos de contacto editables sin desplegar |
| 15 — Consolidación 7 | Nov–Dic 2026 | Emisión de comprobantes electrónicos (boleta de venta y nota de crédito) directamente ante los servicios web de SUNAT, con firma digital y código QR en la representación impresa que recibe el cliente | Comprobantes con validez tributaria emitidos automáticamente desde la confirmación de ventas y pagos |

*Nota.* Elaboración propia, a partir del historial de control de versiones del repositorio Git.

### 5.2. Control de versiones

El flujo de trabajo definido para el proyecto contempla una estrategia de ramas `main`/`develop`/`feature-*` con *Conventional Commits*. En la práctica, el desarrollo se realizó mediante commits directos agrupados por fase funcional, con mensajes descriptivos del tipo `"Fase 2 (backend): motor de recomendación - restricciones médicas, nivel y calorías"`, que cumplieron la función de hitos de entrega verificables.

### 5.3. Buenas prácticas de programación

El proyecto sigue convenciones de codificación definidas por el equipo: nomenclatura `snake_case` en el backend (Python), `PascalCase` para componentes y clases, y `camelCase` en JavaScript. Se aplica además el patrón de borrado lógico (columna `estado`) en lugar de eliminación física de registros en la mayoría de las entidades, para preservar el historial de operaciones del gimnasio.

---

## 6. Desarrollo de pruebas

### 6.1. Diseño de casos de prueba

El backend cuenta con 200 funciones de prueba que cubren el núcleo de la API, el módulo de Comercio, el motor de rutinas, la recomendación nutricional (incluido el filtro por restricciones alimentarias), los comprobantes, la integración con el asistente de IA, la compra de membresías, las operaciones CRUD, el registro de nuevos socios, el envío de correo y el cálculo de fecha/hora en zona horaria de Perú; se ejecutan sobre un cliente de pruebas de FastAPI con base de datos SQLite aislada. El frontend cuenta con 410 pruebas basadas en Vitest y Testing Library, organizadas en un archivo por cada página, componente o utilidad con lógica propia, que simulan las llamadas a la API y verifican el comportamiento de la interfaz. La trazabilidad entre requerimientos y pruebas se documenta en 77 casos de prueba (CP-001 a CP-077).

#### 6.1.1. Casos de prueba de verificación (análisis estático)

La verificación del software, previa a su ejecución, se realizó mediante **SonarQube** (instancia local), analizando duplicación de código, code smells, bugs potenciales y vulnerabilidades según el conjunto de reglas estándar de la herramienta. Una primera ejecución detectó 6 bugs, 1 vulnerabilidad y calificaciones de confiabilidad y seguridad en C; los hallazgos se corrigieron en el propio código (no se ocultaron ni se suprimieron) y se volvió a ejecutar el análisis. Resultado de la segunda ejecución (septiembre de 2026):

**Tabla 11**

*Métricas de calidad de código (SonarQube), tras la corrección*

| Métrica | Total | `backend/` | `web-admin/src/` |
|---|---|---|---|
| Cobertura (Sonar) | 79.6% | 89.5% | 76.6% |
| Bugs | 0 | 0 | 0 |
| Vulnerabilidades | 0 | 0 | 0 |
| Code smells | 111 | 36 | 75 |
| Líneas duplicadas | 2.5% | 1.7% | 3.0% |
| Calificación de mantenibilidad | A | — | — |
| Calificación de confiabilidad | A | — | — |
| Calificación de seguridad | A | — | — |

*Nota.* Elaboración propia, a partir del análisis de SonarQube (instancia local).

Las tres calificaciones (mantenibilidad, confiabilidad, seguridad) son A tras la corrección. El aumento de cobertura en `backend/` (80.2% → 89.5%) corresponde a las nuevas pruebas del módulo de Comercio (sección 6.2). La cobertura de `web-admin/src/` (76.6%) corresponde a esa medición; posteriormente se agregaron pruebas dedicadas a las siete páginas de Comercio del frontend, con lo que la cobertura medida por Vitest alcanzó 94.33% (sección 6.2). Ambas cifras no son directamente comparables, porque SonarQube y Vitest difieren en los archivos que excluyen y en si cuentan líneas o sentencias.

**Hallazgos de la primera ejecución y su resolución:**

1. **Vulnerabilidad (MAJOR)** en el motor de rutinas: SonarQube marcó el uso del generador pseudoaleatorio estándar de Python (`random.shuffle`) como potencialmente inseguro (regla `python:S2245`). Se revisó y se resolvió como **falso positivo** en la propia herramienta, no mediante una supresión en el código: `random` se usa únicamente para variar qué ejercicios se eligen dentro de un grupo muscular ya filtrado como seguro (sección 1.3), no para ningún fin criptográfico o de seguridad (tokens, contraseñas).
2. **3 bugs MINOR** en el componente de diseño general del panel: elementos con manejador de clic sin manejador de teclado equivalente (accesibilidad). **Corregido**: se añadieron atributos de accesibilidad (`role`, `tabIndex`, `aria-label`) y manejo de teclado al menú desplegable de pantallas pequeñas y a la navegación lateral, y el logo de esa vista pasó a ser un botón.
3. **3 bugs MAJOR** en los formularios de Clientes, Ejercicios y Pagos: botones sin atributo `type` explícito, que por defecto toman `type="submit"` dentro de un formulario y podrían disparar un envío no intencionado. **Corregido**: se declaró `type="submit"` en los tres botones, que son efectivamente los botones de envío de cada formulario, por lo que su comportamiento no cambia.

Las correcciones se verificaron sin introducir regresiones: la suite completa de Vitest (143 pruebas en esa fecha) siguió pasando al 100% después de los cambios.

#### 6.1.2. Casos de prueba de validación (análisis dinámico)

La validación del software en ejecución se realizó mediante las suites de pruebas automatizadas (pytest y Vitest), cuyos resultados se presentan en la sección 6.2, combinando pruebas de caja negra (verificación de funcionalidad frente a los requerimientos, ej. CP-001 Login), pruebas de caja blanca (cobertura de línea mediante `pytest-cov` y `@vitest/coverage-v8`) y pruebas exploratorias manuales realizadas durante las iteraciones de consolidación del proyecto.

### 6.2. Resultados de pruebas

**Tabla 12**

*Resultados generales de las suites de pruebas automatizadas*

| Suite | Resultado |
|---|---|
| Backend (`pytest`) | 200 pruebas aprobadas, 0 fallidas (verificado el 20/11/2026) |
| Frontend (`vitest run`) | 410 pruebas aprobadas, 0 fallidas (verificado el 20/11/2026) |

*Nota.* Elaboración propia. Conteos de pruebas verificados el 20/11/2026, confirmados por el pipeline de integración continua; las cifras de cobertura por línea de la Tabla 13 corresponden a la medición de septiembre de 2026. El incremento respecto a la medición anterior (193/397) corresponde a las pruebas de la sexta iteración de consolidación (zona horaria, avisos con imagen y configuración del sitio).

**Desglose de pruebas de backend por módulo** (medición de septiembre de 2026):

**Tabla 13**

*Desglose de pruebas de backend y cobertura de línea por módulo*

| Módulo | Pruebas | Cobertura de línea de los archivos de ruta asociados |
|---|---|---|
| Seguridad y control de acceso (JWT, roles, límite de intentos, propiedad de datos) | 13 | `security.py` 91%, `rate_limit.py` 100% |
| Usuarios (CRUD, cambio y reseteo de contraseña) | 5 | `routes/usuarios.py` 97% |
| Clientes (CRUD, búsqueda, paginación) | 5 | `routes/clientes.py` 93% |
| Membresías y asignaciones | 5 | `routes/membresias.py` 100%, `routes/cliente_membresias.py` 98% |
| Pagos (CRUD, confirmación de pago, recibo PDF) | 6 | `routes/pagos.py` 97%, `recibos.py` 97% |
| Asistencias y progreso | 4 | `routes/asistencias.py` 93%, `routes/progreso.py` 97% |
| Contenido deportivo (ejercicios, comidas, rutinas, nutrición) | 8 | `routes/ejercicios.py` 95%, `routes/comidas.py` 100%, `routes/rutinas.py` 98%, `routes/nutricion.py` 98% |
| Motor de recomendación (generación IA, cálculo de macros) | 5 | `ia/rutina/recomendador_rutinas.py` 94%, `ia/nutricion/calculos_nutricion.py` 96% |
| Avisos | 1 | `routes/avisos.py` 100% |
| Auditoría | 1 | `routes/auditoria.py` 100% |
| Entrenadores | 1 | `routes/entrenadores.py` 88% |
| Dashboard y KPIs | 1 | `routes/reportes.py` 100% |
| Comercio (categorías, proveedores, compras, ventas, inventario, productos) | 10 | `categorias.py` 88%, `proveedores.py` 86%, `compras.py` 83%, `ventas.py` 69%, `inventario.py` 56%, `productos.py` 48% |

*Nota.* Elaboración propia, a partir de `backend/tests/test_backend.py`, `test_crud.py` y `test_comercio.py`.

El módulo de Comercio cuenta con 10 pruebas propias que ejercitan su lógica de negocio real: alta y baja de categorías y proveedores con validación de nombre duplicado, confirmación y anulación de compras con su efecto correcto sobre el inventario y el registro de movimientos de stock (incluido el cálculo del IGV de 18%), venta directa con descuento inmediato de stock, rechazo de ventas sin stock suficiente, anulación de ventas con reversión de stock, el flujo de "venta solicitada" por un cliente hasta su confirmación por el gimnasio, y ajustes manuales de inventario. Esto elevó la cobertura de línea de esos seis archivos de un rango de 17%–43% (solo por el registro de rutas al iniciar la aplicación, sin ejercitar lógica) a un rango de 48%–88%. Posteriormente se agregó una prueba dedicada a cada una de las siete páginas de Comercio del frontend, lo que elevó su cobertura de un rango de 1.3%–2.8% a 87.9%–100%, y la cobertura total del frontend de 78.21% a 94.33%.

**Correspondencia con los indicadores de la variable independiente del Plan de Tesis (Anexo 02, Matriz de Operacionalización de Variables).** Según el Plan de Tesis, estos indicadores describen el sistema ya construido: no tienen pretest y su resultado se compara con el valor objetivo definido para cada uno, sin contraste de hipótesis.

- *I6 — Cumplimiento de la eficiencia* (`Cumplimiento = Funciones correctas / Total de funciones evaluadas × 100`, ficha F-06): sobre las 200 pruebas de backend y 410 de frontend ejecutadas al 20/11/2026, el cumplimiento funcional medido sobre las funciones efectivamente evaluadas por una prueba automatizada es **100%** (610 de 610 pruebas aprobadas, 0 fallidas, 0 observadas). Este porcentaje describe la tasa de éxito de las pruebas existentes, no la cobertura total del sistema.
- *I4 — Comportamiento en el tiempo* (tiempo de respuesta del sistema en sus operaciones principales, ficha F-04), en la operación de generación de rutinas y planes nutricionales: medido con un script propio que invoca los endpoints reales `POST /ia/rutina/generar/{id_cliente}` y `POST /ia/nutricion/generar/{id_cliente}` de extremo a extremo (20 repeticiones, catálogo representativo en SQLite local):

  **Tabla 14**

  *Tiempo de respuesta de los endpoints del motor de recomendación (entorno local)*

  | Endpoint | Promedio | Mediana | Mínimo | Máximo |
  |---|---|---|---|---|
  | `POST /ia/rutina/generar/{id_cliente}` | 29.7 ms | 27.8 ms | 21.1 ms | 62.1 ms |
  | `POST /ia/nutricion/generar/{id_cliente}` | 23.2 ms | 22.0 ms | 19.6 ms | 32.5 ms |

  *Nota.* Elaboración propia, a partir de `backend/medir_tiempo_respuesta.py`.

  **Alcance de esta medición**: se obtuvo en un entorno local de prueba, por lo que no incluye la latencia de red real ni el *cold start* descrito en 7.2. La medición de I4 sobre el despliegue en Render, en las operaciones de registro, consulta y generación, se realizará durante el periodo de uso con el catálogo real del gimnasio y se comparará con el valor objetivo del indicador.

  **Alcance respecto al diseño preexperimental.** El contraste antes y después (O₁ y O₂) corresponde a la variable dependiente, gestión de los procesos del gimnasio (indicadores I10 a I18). El pretest (O₁) mide el proceso manual —tiempos de registro de clientes, membresías, pagos y ventas, tiempo de elaboración de rutinas y planes nutricionales, registros sin errores ni duplicidad, seguimiento del progreso físico, exactitud del inventario y tiempo de consulta de stock— mediante las fichas F-10 a F-18 aplicadas a los 120 usuarios de la muestra censal; el postest (O₂) repite esas mediciones con el sistema en uso. La comparación entre O₁ y O₂, con las pruebas estadísticas correspondientes (Shapiro-Wilk y t de Student para muestras relacionadas o Wilcoxon), se presentará en el capítulo de resultados de la tesis, conforme al Capítulo III del Plan de Tesis.

### 6.3. Automatización de pruebas

Las pruebas se automatizaron con pytest-cov (backend) y Vitest con @vitest/coverage-v8 (frontend). Desde la primera iteración de consolidación, la ejecución está integrada en un pipeline de integración continua en GitHub Actions, con dos trabajos independientes que se disparan automáticamente en cada *push* o *pull request* contra la rama `main`: `backend` (instala las dependencias y ejecuta `pytest`) y `frontend` (instala con `npm ci`, ejecuta `npm run lint` y luego `npm run test`). Un cambio solo se considera integrado cuando ambos trabajos terminan correctamente; este pipeline permitió detectar condiciones de carrera reales en pruebas de frontend que no se habían manifestado en ejecuciones manuales. No se emplearon herramientas de automatización end-to-end como Selenium o Cypress.

---

## 7. Implementación o despliegue

### 7.1. Configuración de entorno de despliegue

El despliegue en producción se automatiza mediante un plano `render.yaml`, que define tres servicios en la plataforma Render:

- **Servicio web** `gleyforgym-backend` (FastAPI): instala las dependencias de `requirements.txt` e inicia con `uvicorn`. Variables de entorno: cadena de conexión a la base de datos (enlazada automáticamente), clave secreta (generada automáticamente), algoritmo de cifrado, tiempo de expiración del token, credenciales de Cloudinary y orígenes permitidos para CORS.
- **Sitio estático** `gleyforgym-frontend` (React/Vite): se compila con `npm run build` y se sirve con reescritura de rutas para soportar el enrutado de una aplicación de página única.
- **Base de datos administrada** `gleyforgym-db` (PostgreSQL, plan gratuito).

El despliegue en producción no usa contenedores: depende de los sistemas de construcción nativos de la plataforma Render (`pip install` y `uvicorn` para el backend, `npm run build` para el frontend). Para el desarrollo local, el proyecto cuenta además con contenerización mediante Docker (imágenes para el backend y el frontend, este último con compilación multietapa servida por nginx, orquestadas con Docker Compose), como alternativa reproducible al entorno virtual de Python y al servidor de desarrollo de Vite.

### 7.2. Validación de funcionamiento en producción

Se verificó el funcionamiento en vivo de ambos servicios de producción:

**Tabla 15**

*Validación de funcionamiento del despliegue en Render*

| Servicio | URL | Resultado |
|---|---|---|
| Backend (documentación interactiva) | `https://gleyforgym-backend.onrender.com/docs` | Respuesta HTTP 503 en el primer intento (servicio inactivo por falta de uso reciente); HTTP 200 al reintentar aproximadamente 17 segundos después, con la documentación interactiva de la API cargando correctamente |
| Frontend | `https://gleyforgym-frontend.onrender.com` | Respuesta HTTP 200 inmediata |

*Nota.* Elaboración propia.

El comportamiento observado en el backend corresponde al *cold start* característico del plan gratuito de Render: el servicio se suspende tras un período de inactividad y tarda unos segundos en reactivarse ante la primera solicitud. Este riesgo operativo del plan gratuito queda confirmado empíricamente mediante esta prueba (ver sección 9.3).

**Figura 15**

*Documentación interactiva de la API (`/docs`) cargando desde el backend desplegado*

*(captura de pantalla)*

*Nota.* Fuente: `https://gleyforgym-backend.onrender.com/docs`.

**Figura 16**

*Panel web cargando desde el frontend desplegado*

*(captura de pantalla)*

*Nota.* Fuente: `https://gleyforgym-frontend.onrender.com`.

---

## 8. Monitoreo del sistema — motor de recomendación basado en reglas

Esta sección se reformula respecto al enfoque de machine learning tradicional (comprensión de datos, entrenamiento 80/20, métricas de clasificación), dado que el motor de recomendación del sistema es determinístico y no un modelo entrenado (ver justificación en la sección 1.3). En su lugar, se documenta la validación real aplicada al componente de recomendación del sistema.

### 8.1. Comprensión de los datos del motor

#### 8.1.1. Identificación de fuente de datos

Las fuentes de datos del motor son las propias tablas operativas del sistema, persistidas en PostgreSQL y accedidas mediante los modelos de SQLAlchemy: la tabla `clientes` (perfil biométrico y preferencias del cliente), y los catálogos `ejercicios` y `comidas`, administrados por el equipo del gimnasio desde el panel administrativo (módulos Ejercicios y Comidas). No se usa ninguna fuente de datos externa ni ningún dataset de terceros: el motor razona exclusivamente sobre datos que el propio sistema genera y almacena.

#### 8.1.2. Características de los datos

**Variables de entrada**, con su tipo y unidad:

**Tabla 16**

*Variables de entrada del motor de recomendación*

| Variable | Origen | Tipo | Unidad / dominio |
|---|---|---|---|
| `objetivo` | Cliente | Enum (texto) | {Bajar de peso, Ganar masa muscular, Mejorar resistencia, Ganar fuerza, Mantener condición física} |
| `nivel` | Cliente | Enum (texto) | {Principiante, Intermedio, Avanzado} |
| `restricciones_medicas` | Cliente | Lista de códigos (texto) | {NINGUNA, RODILLA, HOMBRO, ESPALDA, MUNECA_CODO, CADERA} |
| `peso` | Cliente | Float | kilogramos |
| `estatura` | Cliente | Float | metros (convertido a cm internamente) |
| `fecha_nacimiento` | Cliente | Date | usada para derivar la edad en años |
| `sexo` | Cliente | Enum (texto) | {M, F, no declarado} |
| `nivel_actividad` | Cliente | Enum (texto) | {SEDENTARIO, LIGERO, MODERADO, ACTIVO, MUY_ACTIVO} |
| `restricciones_alimentarias` | Cliente | Lista de códigos (texto) | {LACTOSA, GLUTEN, VEGETARIANO, VEGANO, FRUTOS_SECOS, MARISCOS, HUEVO, DIABETES_AZUCARES} |
| `grupo_muscular`, `nivel`, `estado`, `restricciones` | Ejercicio (catálogo) | Texto / Enum | 8 grupos musculares × 3 niveles |
| `tipo_comida`, `objetivo`, `calorias`, `estado`, `restricciones` | Comida (catálogo) | Texto / Entero | 5 franjas horarias |

*Nota.* Elaboración propia, a partir de `backend/app/models.py`.

#### 8.1.3. Análisis exploratorio de datos

**Exploración del catálogo.** Para verificar que el catálogo de ejercicios tiene suficiente variedad como para que el motor de reglas opere correctamente en todos los casos, se construyó un catálogo representativo de prueba (2 ejercicios por combinación de grupo muscular × nivel, 48 en total) y se contó la disponibilidad real por celda:

**Tabla 17**

*Disponibilidad de ejercicios en el catálogo representativo de prueba*

| Grupo muscular | Principiante | Intermedio | Avanzado |
|---|---|---|---|
| Pecho, Tríceps, Espalda, Bíceps, Piernas, Hombros, Abdomen, Full body | 2 | 2 | 2 |

*Nota.* Elaboración propia, a partir de `backend/validacion_motor_recomendacion.py`. Catálogo sintético construido para la prueba, no el catálogo real del gimnasio (ver limitación más abajo).

Este conteo confirma el propósito del script de validación de la sección 8.4: con un catálogo sin huecos, cualquier ausencia de ejercicios en una rutina generada debe explicarse por una restricción médica activa, nunca por falta de contenido en el catálogo, lo cual se verifica empíricamente a continuación. Se señala como limitación que este conteo se hizo sobre un catálogo sintético construido para la prueba, no sobre el catálogo real del gimnasio: al momento de esta validación, el sistema está desplegado (sección 7.2), pero el equipo del gimnasio aún no ha cargado su catálogo completo de ejercicios ni opera con él en el día a día, por lo que un conteo contra la base de datos desplegada no reflejaría todavía el uso real. Este conteo se repetirá sobre el catálogo real cuando el gimnasio opere con el sistema.

### 8.2. Preparación de los datos

#### 8.2.1. Limpieza de datos

El filtro de `estado` activo, aplicado tanto a ejercicios como a comidas antes de cualquier otro criterio, es la etapa de limpieza del motor: excluye del cálculo cualquier registro dado de baja (borrado lógico) por el equipo del gimnasio, de modo que un ejercicio o una comida desactivada nunca aparece en una rutina o plan nuevo aunque siga existiendo en la base de datos por motivos de historial.

#### 8.2.2. Transformación de variables

- **Rutinas**: la restricción médica del cliente (texto) se transforma en el conjunto de grupos musculares a excluir; el nivel del cliente se usa para filtrar ejercicios por su nivel apto.
- **Nutrición**: el peso, estatura, fecha de nacimiento y sexo del cliente se transforman en TMB (fórmula de Mifflin-St Jeor) y luego en GET (TMB × multiplicador de actividad); el objetivo del cliente transforma el GET en un presupuesto calórico ajustado (± 500/350 kcal) y en un reparto de macronutrientes por franja horaria; la restricción alimentaria del cliente (texto) se transforma en el conjunto de comidas a excluir del catálogo, del mismo modo que la restricción médica excluye ejercicios.

#### 8.2.3. División de datos de entrenamiento y evaluación (80/20)

No aplica: al no existir una fase de entrenamiento supervisado (sección 1.3), no hay un conjunto de datos que dividir entre entrenamiento y evaluación. La validación de la sección 8.4 se realiza, en cambio, sobre el universo completo de combinaciones relevantes de perfil de cliente, no sobre una muestra aleatoria.

### 8.3. Algoritmo de recomendación

#### 8.3.1. Elección de algoritmo

Se optó por heurísticas condicionales (reglas de negocio explícitas) en lugar de un modelo de aprendizaje automático, decisión justificada en la sección 1.3: el gimnasio no cuenta con un historial de datos de uso (rutinas evaluadas por resultado real del cliente) suficiente para entrenar y validar un modelo predictivo de forma responsable, y un motor de reglas explícitas es auditable e interpretable por el equipo del gimnasio, requisito relevante para un dominio con implicancia en la salud del cliente (exclusión por restricción médica).

#### 8.3.2. Entrenamiento del modelo

No aplica: al ser un motor basado en reglas y no en un modelo estadístico ajustado a datos, no existe una fase de entrenamiento. El comportamiento del motor —qué ejercicios o comidas elegir— está determinado por las condiciones definidas en su código, no por pesos aprendidos.

#### 8.3.3. Optimización de parámetros

No existe una búsqueda automática de hiperparámetros. Los parámetros del motor son constantes de negocio —multiplicadores de actividad física, proporciones de macronutrientes (proteína 1.8 g/kg, grasa 25%), ajuste calórico por objetivo, series y repeticiones por nivel— fijadas con base en literatura de nutrición y entrenamiento deportivo (sección 8.4.4) y ajustables manualmente por el equipo si la experiencia de uso lo requiere, no mediante un proceso de optimización automatizado.

### 8.4. Validación cuantitativa del motor de recomendación

Al no existir una tarea de clasificación o predicción supervisada, no se reportan métricas de machine learning como *accuracy* o AUC-ROC. En su lugar, se diseñó y ejecutó un script de validación propio que ejercita la lógica real del motor, sin ninguna modificación, sobre el catálogo representativo descrito en 8.1, y que puede reproducir cualquier persona con acceso al repositorio.

#### 8.4.1. Metodología de validación

El script genera una rutina para las **90 combinaciones** posibles de objetivo (5) × nivel (3) × restricción médica (6, incluyendo "ninguna"), y un plan nutricional para **150 perfiles** de cliente sintéticos que combinan objetivo (5) × nivel de actividad (5) × sexo (2) × tres complexiones corporales distintas, y mide:

1. **Tasa de ejercicios contraindicados**: proporción de rutinas generadas que incluyen al menos un ejercicio de un grupo muscular excluido por la restricción médica del perfil.
2. **Error porcentual absoluto medio (MAPE) calórico**: al tratarse de una diferencia porcentual entre las calorías objetivo (Mifflin-St Jeor) y las calorías reales del plan generado, la métrica aplicable es el *Mean Absolute Percentage Error* (MAPE). El umbral de aceptación para esta validación se fija en **MAPE ≤ 15%**, margen justificado por la mecánica de selección del motor: para cada franja horaria, el sistema elige, de un conjunto acotado de comidas activas filtradas por objetivo (8.1), la que tenga la caloría real más cercana al presupuesto calculado — nunca interpola ni ajusta porciones. Esto fija un piso de error que depende directamente de la granularidad del catálogo disponible por franja: cuantas menos comidas distintas existan para una franja y objetivo dados, mayor es la distancia mínima posible entre el presupuesto exacto y la opción más cercana disponible. El 15% se fija como el margen que, dado el tamaño actual del catálogo de prueba (8.1), separa un ajuste razonable de ese piso estructural de un error atribuible a un defecto del algoritmo de selección.
3. **Cobertura**: proporción de perfiles que reciben una rutina o plan sin huecos, distinguiendo si el hueco se debe a una restricción activa (comportamiento esperado) o a catálogo insuficiente (defecto real).

#### 8.4.2. Resultados obtenidos

**Tabla 18**

*Resultados de la validación cuantitativa del motor de recomendación*

| Métrica | Resultado |
|---|---|
| Tasa de ejercicios contraindicados (90 perfiles) | **0.0%** — ningún ejercicio de un grupo excluido fue recomendado en ninguna combinación |
| Huecos por catálogo insuficiente (grupo permitido sin ejercicios disponibles) | **0 instancias** — el catálogo de prueba (8.1) nunca fue la causa de una rutina incompleta |
| Huecos por restricción médica activa (grupo bloqueado intencionalmente) | 85 instancias día×grupo, concentradas en 70 de los 75 perfiles (de 90) que tienen al menos una restricción médica distinta de "ninguna" — comportamiento esperado, no un defecto. Los otros 5 perfiles restringidos (ver fila siguiente) no generan huecos porque su restricción no afecta ningún grupo incluido en su división de entrenamiento |
| Perfiles con rutina íntegra, sin ningún grupo bloqueado | **20 de 90** (22.2%): los 15 perfiles sin restricción médica, más 5 perfiles con restricción de hombro en nivel Principiante, cuya división de entrenamiento de 3 días no incluye el grupo Hombros |
| MAPE calórico (150 perfiles de nutrición) | **10.77%** entre las calorías objetivo y las calorías reales del plan seleccionado — dentro del umbral de aceptación definido (≤15%) |
| Cobertura del plan nutricional (franjas horarias sin opciones) | **100%** — las 150 combinaciones recibieron un plan completo en las 5 franjas horarias (ninguno de estos perfiles sintéticos tiene restricción alimentaria activa; el comportamiento cuando sí la hay, incluida la exclusión de la comida correspondiente y el aviso al entrenador si una franja se queda sin opciones, se cubre mediante pruebas automatizadas dedicadas — sección 6.1) |

*Nota.* Elaboración propia, a partir de `backend/validacion_motor_recomendacion.py`.

La métrica crítica para la seguridad del cliente —la tasa de ejercicios contraindicados— es 0% de forma consistente y reproducible, confirmando que el mecanismo de exclusión por restricción médica funciona correctamente en la totalidad de combinaciones evaluadas, no solo en casos de ejemplo aislados. El que solo 20 de 90 perfiles reciban una rutina "íntegra" no es una falla de cobertura: refleja que, cuando existe una restricción médica, el motor bloquea deliberadamente el grupo afectado en lugar de sustituirlo en silencio — el dato relevante de calidad es que ese bloqueo nunca proviene de catálogo insuficiente (0 instancias). El MAPE calórico de 10.77% refleja la granularidad natural del catálogo de comidas disponible para aproximarse al presupuesto calórico exacto de cada franja, se mantiene por debajo del umbral de aceptación (≤15%) definido en 8.4.1, y es una métrica que el equipo puede reducir en el futuro ampliando la variedad de comidas por franja horaria.

#### 8.4.3. Comparación de fórmulas de cálculo metabólico

Se comparó Mifflin-St Jeor (la fórmula implementada) contra Harris-Benedict (revisión de 1984) y Katch-McArdle, mediante un segundo script sobre tres perfiles representativos. La tabla reporta la **tasa metabólica basal (TMB)** estimada por cada fórmula, no el gasto energético total (GET): el GET se obtiene después, dentro del motor, multiplicando la TMB por el factor de actividad física; esa multiplicación afecta a las tres fórmulas por igual y no cambia cuál de ellas es más precisa como estimador basal:

**Tabla 19**

*Comparación de la tasa metabólica basal (TMB) estimada por tres fórmulas*

| Perfil | Mifflin-St Jeor (TMB) | Harris-Benedict (TMB) | Katch-McArdle (TMB)* |
|---|---|---|---|
| Mujer, 55 kg / 155 cm / 22 años | 1248 kcal | 1341 kcal | 1225 kcal |
| Hombre, 70 kg / 170 cm / 30 años | 1618 kcal | 1672 kcal | 1580 kcal |
| Hombre, 90 kg / 185 cm / 45 años | 1836 kcal | 1926 kcal | 1925 kcal |

*Nota.* Elaboración propia, a partir de `backend/comparacion_formulas_nutricion.py`. *Katch-McArdle calculado con un % de grasa corporal típico asumido (20% hombres, 28% mujeres), no el dato real del cliente — ver limitación abajo.

Diferencia absoluta promedio de TMB: Mifflin-St Jeor vs. Harris-Benedict = 79.2 kcal/día; Mifflin-St Jeor vs. Katch-McArdle = 49.7 kcal/día.

#### 8.4.4. Elección del modelo

Se eligió **Mifflin-St Jeor** por dos razones, una de precisión y una de factibilidad práctica:

1. **Precisión reportada en la literatura.** Mifflin et al. (1990) proponen la fórmula implementada en el sistema como una alternativa más precisa a la ecuación de Harris-Benedict, revisada por Roza y Shizgal (1984). Frankenfield, Roth-Yousey y Compher (2005), en una revisión sistemática publicada en el *Journal of the American Dietetic Association*, confirman que Mifflin-St Jeor es la fórmula que mejor predice la TMB medida en adultos con peso normal y con obesidad, superando a Harris-Benedict, que tiende a sobreestimar el metabolismo basal — diferencia que se confirma en la comparación anterior (Harris-Benedict es consistentemente mayor que Mifflin-St Jeor en los tres perfiles).
2. **Factibilidad de los datos requeridos.** Katch-McArdle, aunque potencialmente más precisa para personas con composición corporal atlética conocida, requiere el porcentaje de grasa corporal del cliente. GleyforGym no exige este dato como obligatorio en la ficha biométrica usada al generar el plan nutricional (solo se registra ocasionalmente en el módulo de Progreso); exigirlo añadiría fricción al flujo de registro de un cliente nuevo. Mifflin-St Jeor y Harris-Benedict solo requieren peso, estatura, edad y sexo, datos que la ficha biométrica del cliente siempre contiene.

Katch-McArdle queda documentada como una mejora futura condicionada a que el porcentaje de grasa corporal pase a ser un campo obligatorio de la ficha del cliente.

### 8.5. Despliegue e interpretación

#### 8.5.1. Integración de modelo en sistema

El motor de recomendación está integrado en producción a través de los endpoints `POST /ia/rutina/generar/{id_cliente}` y `POST /ia/nutricion/generar/{id_cliente}`, invocados directamente desde el panel administrativo (al generar una rutina o plan para un cliente) y no como un servicio externo o por lotes: la recomendación se calcula de forma síncrona en cada solicitud, con los tiempos de respuesta reportados en la sección 6.2.

#### 8.5.2. Validación de predicción en producción

Al no ser un modelo con una "predicción" en el sentido estadístico (sección 8.3.2), no se valida contra un resultado real observado después del hecho (como se haría con un modelo de clasificación). La validación aplicable una vez el gimnasio esté operando con el sistema será doble: (a) el tiempo de respuesta real de los endpoints en producción — el valor reportado en la sección 6.2 se midió en un entorno local de prueba, no contra el despliegue de Render con uso real —, y (b) el conteo de adopción: el panel administrativo ya está preparado para consolidar en tiempo real cuántas rutinas y planes nutricionales son generados por el motor frente a los creados manualmente por un entrenador, indicador que será representativo del uso real de la herramienta recién cuando el equipo del gimnasio comience a operar con el sistema. A esto se suma el indicador I8 del Plan de Tesis (rutinas aprobadas sin modificaciones): `estado_revision` distingue automáticamente, en el momento de aprobar, si la rutina o el plan se aprobó tal como se generó o si se editó antes de aprobarse, dato ya disponible en producción para calcularlo en cualquier momento (sección 8.5.4).

#### 8.5.3. Alcance de modelo y limitaciones

El cálculo de Katch-McArdle (sección 8.4.3) está fuera del alcance actual porque el sistema no exige el porcentaje de grasa corporal como dato obligatorio en la ficha del cliente.

El MAPE calórico de 10.77% obtenido en 8.4.2 tiene como límite inferior estructural la granularidad del catálogo de comidas por franja horaria (razón explicada en 8.4.1): el motor no interpola ni ajusta porciones, solo elige la comida más cercana al presupuesto entre las disponibles. Ampliar la variedad de comidas por franja y objetivo es, en consecuencia, la palanca directa para reducir este error en una futura iteración, antes que cualquier cambio en la lógica de selección.

#### 8.5.4. Reportes para toma de decisiones

El indicador de adopción descrito en 8.5.2 (rutinas y planes generados por el motor vs. creados manualmente), una vez que el gimnasio opere con el sistema, será en sí mismo un reporte para la toma de decisiones del equipo del gimnasio: permitirá evaluar si el motor está siendo efectivamente usado por los entrenadores o si, por el contrario, se sigue prefiriendo la creación manual.

El indicador I8 (rutinas aprobadas sin modificaciones) puede calcularse en cualquier momento sobre la base de datos de producción, sin necesidad de cambios en el sistema, con la siguiente consulta:

```sql
-- I8: % de rutinas aprobadas SIN modificaciones, sobre el total de rutinas ya revisadas
SELECT
  ROUND(
    100.0 * SUM(CASE WHEN estado_revision = 'aprobada' THEN 1 ELSE 0 END)
    / NULLIF(SUM(CASE WHEN estado_revision IN ('aprobada', 'aprobada_con_cambios', 'rechazada') THEN 1 ELSE 0 END), 0),
    2
  ) AS i8_porcentaje
FROM rutinas;
```

La misma consulta, sobre `planes_nutricionales`, da el indicador equivalente para los planes nutricionales generados por el motor.

---

## 9. Mantenimiento y mejora continua

### 9.1. Manual de usuario

Este manual describe el uso del sistema GLEYFORGYM desde el punto de vista de cada tipo de usuario: cómo ingresar, qué funciones tiene disponibles cada rol y cómo realizar las operaciones más frecuentes del día a día del gimnasio. El panel web se utiliza desde cualquier navegador actualizado (Google Chrome, Microsoft Edge o Mozilla Firefox), en computadora, tableta o teléfono, sin instalar ningún programa adicional.

#### 9.1.1. Acceso al sistema

**Inicio de sesión**

1. Ingresar a la dirección web del sistema y abrir la pantalla de inicio de sesión (Figura 11).
2. Escribir el correo electrónico y la contraseña registrados, y confirmar el ingreso.
3. Si los datos son correctos, el sistema abre automáticamente el panel que corresponde al rol del usuario (Figura 12); cada rol ve en su menú solo los módulos a los que tiene acceso.

Si el correo o la contraseña son incorrectos, el sistema muestra el mensaje «Credenciales incorrectas», sin indicar cuál de los dos datos falló. Como medida de seguridad, tras cinco intentos fallidos en un lapso de 15 minutos el sistema bloquea temporalmente nuevos intentos y muestra un aviso para volver a intentarlo en unos minutos.

**Recuperación y cambio de contraseña**

- Un usuario que olvidó su contraseña puede solicitar su recuperación desde la pantalla de inicio de sesión, indicando su correo registrado; el sistema le envía a ese correo un enlace para definir una contraseña nueva.
- Cualquier usuario puede cambiar su propia contraseña desde su perfil, indicando la contraseña actual y la nueva.
- El ADMIN es el único rol que puede restablecer directamente la contraseña de otro usuario, por ejemplo, cuando un cliente no tiene acceso a su correo.

**Registro de un nuevo socio**

Una persona puede crear su propia cuenta desde la página del gimnasio y, desde ese momento, iniciar sesión. Al registrarse, el sistema le envía un correo de verificación: confirmar el correo desde el enlace recibido es necesario para inscribirse como socio desde el sistema y, mientras no tenga perfil de socio, para comprar en la tienda en línea. Si el correo no llega, se recomienda revisar la carpeta de correo no deseado antes de solicitar un nuevo envío.

**Cierre de sesión**

Al terminar de usar el sistema, se recomienda cerrar la sesión desde el menú del panel, sobre todo en equipos compartidos, como la computadora de recepción. Cada operación registrada queda asociada al usuario que la realizó, por lo que no se deben compartir cuentas entre trabajadores.

#### 9.1.2. Funciones disponibles por rol

El comportamiento del sistema por rol, según las páginas del panel administrativo y sus rutas protegidas, es el siguiente:

**Visitante público (sin iniciar sesión)**
- Página de inicio: planes de membresía e información general del gimnasio.
- Tienda: catálogo de productos disponibles, solo consulta.
- Avisos: horarios, entrenadores, clases y comunicados vigentes.

**ADMIN** (acceso completo)
- Panel principal con indicadores: clientes activos, recaudación del mes, rutinas generadas por el motor de recomendación, asistencias del día y del mes.
- Administración: usuarios, clientes, membresías, asignación de membresías, pagos, asistencias, progreso físico.
- Contenido deportivo: ejercicios, comidas, rutinas y planes nutricionales, gestión de avisos.
- Comercio: categorías, productos, proveedores, compras, inventario, ventas.
- Configuración del sitio: datos de contacto, redes sociales, mapa y logo que se muestran en la página pública.
- Es el único rol habilitado para restablecer directamente la contraseña de otro usuario.

**ENTRENADOR**
- Panel con resumen de clientes asignados.
- Gestión deportiva: clientes, asistencias, progreso, ejercicios, comidas, rutinas y nutrición.
- Reportes del gimnasio, incluidos los avisos masivos por WhatsApp.
- Sin acceso a usuarios, membresías, pagos ni al módulo de Comercio.

**RECEPCIONISTA** (atención de mostrador)
- Panel de recepción con un resumen de las asistencias marcadas en el día.
- Clientes (alta, búsqueda y baja lógica), asistencias, asignación de membresía a un cliente ya registrado, registro y confirmación de pagos, y ventas de mostrador.
- Sin acceso a usuarios, a la definición de planes de membresía, al progreso físico, a ejercicios/comidas/rutinas/nutrición, a reportes, ni al resto del módulo de Comercio (categorías, productos, proveedores, compras, inventario) más allá de la búsqueda de un producto por código de barras al vender.

**CLIENTE** (acceso restringido a su propia información)
- Mi perfil: datos personales y deportivos, cambio de contraseña propio.
- Mi rutina, mi nutrición, mi progreso (consulta del historial de mediciones), mi membresía y mis pagos, con descarga de recibo en PDF.

Los módulos de Entrenadores (como entidad de negocio) y Auditoría cuentan con página propia en el panel administrativo, ambas restringidas al rol ADMIN: Entrenadores permite registrar, editar y dar de baja la ficha de cada entrenador (DNI, nombres, apellidos, teléfono, especialidad, estado), y Auditoría es una vista de solo lectura del historial de operaciones críticas del sistema (anulaciones, confirmaciones de pago, cambios de rol, etc.), con filtro por entidad.

La Tabla 20 resume, módulo por módulo, qué puede hacer cada rol:

**Tabla 20**

*Módulos del panel disponibles por rol*

| Módulo | ADMIN | ENTRENADOR | CLIENTE | RECEPCIONISTA |
|---|---|---|---|---|
| Usuarios y roles | Sí | — | — | — |
| Clientes | Sí | Sí | Solo su perfil | Sí |
| Planes de membresía | Sí | — | Consulta | — |
| Asignación de membresías | Sí | — | Solo la suya | Sí |
| Pagos y comprobantes | Sí | — | Solo los suyos | Sí |
| Asistencias | Sí | Sí | Registra la suya | Sí |
| Progreso físico | Sí | Sí | Solo el suyo | — |
| Ejercicios y comidas | Sí | Sí | — | — |
| Rutinas y planes nutricionales | Sí | Sí | Solo los suyos | — |
| Ventas | Sí | — | Compra en la tienda | Venta de mostrador |
| Categorías, productos, proveedores, compras e inventario | Sí | — | — | — |
| Avisos | Sí | — | Consulta | — |
| Reportes | Sí | Sí | — | — |
| Entrenadores y auditoría | Sí | — | — | — |
| Configuración del sitio | Sí | — | — | — |

*Nota.* Elaboración propia, a partir de los permisos por rol definidos en el sistema. "Solo su perfil", "solo los suyos" y expresiones similares indican que el cliente accede únicamente a su propia información.

#### 9.1.3. Procedimientos frecuentes del personal

A continuación se describen, paso a paso, las operaciones que el personal del gimnasio realiza con mayor frecuencia. Entre paréntesis se indican los roles que pueden realizar cada una. Las acciones que no se pueden deshacer con facilidad, como anular una venta o dar de baja un registro, solicitan una confirmación antes de ejecutarse.

**Registrar un cliente nuevo** (ADMIN, ENTRENADOR o RECEPCIONISTA)

1. Ingresar al módulo Clientes y elegir la opción de registrar un nuevo cliente.
2. Completar los datos personales (DNI, nombres, apellidos, teléfono y correo) y la ficha deportiva: objetivo, nivel, datos corporales, restricciones médicas y restricciones alimentarias, si las hubiera (Figura 13).
3. Guardar el registro. El sistema verifica que el DNI no esté registrado previamente; el cliente queda disponible para asignarle una membresía, registrar su asistencia y generar su rutina.

La ficha deportiva debe completarse con cuidado: el objetivo, el nivel, los datos corporales, las restricciones médicas y las restricciones alimentarias son los datos que utiliza el motor de recomendación para generar la rutina y el plan nutricional del cliente.

**Asignar una membresía y registrar su pago** (ADMIN o RECEPCIONISTA)

1. En el módulo de asignación de membresías, seleccionar al cliente y el plan de membresía contratado.
2. Indicar la fecha de inicio. El sistema calcula la fecha de fin según la duración del plan y conserva el precio vigente al momento de la asignación, de modo que un cambio posterior en el precio del plan no altera lo ya contratado.
3. Verificar que la transferencia por Yape o Plin haya llegado, o recibir el pago en efectivo, y registrar el pago con el monto recibido, que debe ser mayor que cero.
4. Si el cliente paga solo una parte, el sistema muestra el saldo pendiente de la membresía, que se completa con pagos posteriores.
5. Confirmar el pago. El pago queda registrado y su recibo en PDF puede descargarse desde el sistema; el cliente también puede descargarlo desde su panel.

**Registrar la asistencia de un cliente** (ADMIN, ENTRENADOR o RECEPCIONISTA)

1. Ingresar al módulo Asistencias.
2. Seleccionar al cliente en la lista desplegable, donde cada cliente aparece con su nombre, apellido y DNI.
3. Registrar la asistencia. Queda guardada con la fecha y hora del momento y se refleja en los indicadores de asistencias del panel principal.

**Generar la rutina y el plan nutricional de un cliente** (ADMIN o ENTRENADOR)

1. Abrir la ficha del cliente y comprobar que su objetivo, nivel, datos corporales, restricciones médicas y restricciones alimentarias estén actualizados.
2. Solicitar la generación de la rutina. El motor de recomendación arma la rutina por día de entrenamiento según el objetivo y el nivel del cliente, y excluye los grupos musculares incompatibles con las restricciones médicas registradas (Figura 14).
3. Revisar la rutina propuesta en la página Revisión de IA, donde se aprueba o se rechaza; el sistema registra qué usuario la revisó. Si hace falta ajustar sus ejercicios, la rutina puede modificarse desde el módulo Rutinas antes de aprobarla; en ese caso, el sistema la registra como «aprobada con cambios».
4. Solicitar la generación del plan nutricional. El motor calcula el requerimiento calórico diario con la fórmula de Mifflin-St Jeor y lo distribuye en comidas del catálogo, excluyendo las que no son compatibles con las restricciones alimentarias del cliente. Si alguna franja horaria se queda sin comidas disponibles tras ese filtro, el sistema muestra un aviso al entrenador, deja esa franja vacía y lo registra en el historial de auditoría, para que el entrenador la complete manualmente o amplíe el catálogo.
5. Desde ese momento, el cliente puede consultar su rutina y su plan nutricional desde su propio panel.

Los resultados del motor dependen de que los catálogos de ejercicios y comidas estén completos y actualizados: un ejercicio o una comida dados de baja dejan de considerarse en las rutinas y planes que se generen a partir de ese momento.

**Registrar el progreso físico** (ADMIN o ENTRENADOR)

1. Ingresar al módulo Progreso y seleccionar al cliente.
2. Registrar las mediciones del día: peso y medidas corporales (brazos, piernas, pecho y cintura).
3. Consultar el historial de mediciones para observar la evolución del cliente respecto de su objetivo. El cliente puede ver este historial desde su panel, en modo de solo consulta.

**Registrar una venta de mostrador** (ADMIN o RECEPCIONISTA)

1. Ingresar al módulo Ventas y elegir la opción de registrar una nueva venta.
2. Agregar los productos escaneando su código de barras con el lector, o buscándolos por nombre, e indicar la cantidad de cada uno.
3. El sistema verifica el stock disponible y no permite vender una cantidad mayor que la existente.
4. Confirmar la venta después de recibir el pago. El stock se descuenta automáticamente, queda registrado el movimiento de salida del inventario y se genera el comprobante de venta en formato ticket de 80 mm, con RUC, razón social y desglose de IGV.
5. Si una venta confirmada debe anularse, el sistema repone automáticamente el stock de los productos vendidos.

**Atender una compra solicitada desde la tienda en línea** (ADMIN o RECEPCIONISTA)

Cuando un cliente solicita una compra desde la tienda y paga con el código QR de Yape, la venta aparece en el módulo Ventas con estado pendiente. El personal verifica que la transferencia haya llegado y confirma la venta; recién en ese momento se descuenta el stock. Si el pago no llega, la venta se anula y el stock no se ve afectado.

**Registrar una compra a proveedor** (ADMIN)

1. Ingresar al módulo Compras, elegir la opción de registrar una nueva compra y seleccionar el proveedor.
2. Agregar los productos (por código de barras o por nombre), con su cantidad y costo. El sistema calcula el IGV de 18%.
3. La compra queda registrada como pendiente. Al recibir la mercadería, se confirma la compra y el stock de cada producto aumenta automáticamente; si el pedido no se concreta, la compra pendiente se anula.

**Controlar el inventario** (ADMIN)

El módulo Inventario muestra el stock actual de cada producto y permite registrar ajustes manuales (por ejemplo, por producto dañado o vencido) y conteos físicos de inventario. La diferencia entre lo contado físicamente y el stock del sistema permite medir la exactitud del inventario y detectar pérdidas.

**Publicar avisos** (ADMIN)

En el módulo Avisos se crean o editan los avisos que se muestran en la página pública del gimnasio (horarios, clases, comunicados), con una imagen opcional, y se dan de baja los que ya no están vigentes.

**Actualizar los datos de contacto y el logo del gimnasio** (ADMIN)

En el módulo Configuración se edita el teléfono, correo, dirección, enlaces de redes sociales, número de WhatsApp, mapa y logo que se muestran en la página de inicio y en las pantallas de inicio de sesión y registro. El cambio queda disponible de inmediato para cualquier visitante, sin necesidad de modificar el código ni volver a desplegar el sistema.

**Enviar avisos masivos por WhatsApp** (ADMIN o ENTRENADOR)

1. En el módulo Reportes, elegir el tipo de aviso: cumpleaños, bienvenida a socios nuevos, inactividad o feriado.
2. El sistema lista los clientes a quienes corresponde el aviso y prepara el mensaje para cada uno.
3. Abrir el enlace de cada cliente, que lleva el mensaje a la aplicación de WhatsApp del gimnasio, y enviarlo desde allí. El sistema no envía los mensajes por sí solo: el envío lo realiza el personal.

**Consultar reportes, exportar datos y revisar la auditoría** (ADMIN; los reportes también están disponibles para el ENTRENADOR)

- El panel principal muestra gráficos de ingresos, asistencias, membresías por estado y productos más vendidos.
- El reporte de clientes con saldo pendiente permite hacer seguimiento a las membresías pagadas en partes.
- El reporte general del negocio y el reporte de apoyo a las fichas de campo del postest se exportan a Excel.
- Los listados de Clientes, Pagos y Asistencias, así como los reportes, pueden exportarse a CSV para trabajarlos en una hoja de cálculo.
- La vista de Auditoría, exclusiva del ADMIN, permite consultar, filtrando por entidad, quién realizó cada operación crítica y cuándo.

#### 9.1.4. Uso del sistema por el cliente

El cliente accede únicamente a su propia información desde su panel (Figura 12c), donde puede:

- Consultar su rutina, organizada por día de entrenamiento, con las series, repeticiones y descanso de cada ejercicio.
- Consultar su plan nutricional, con su requerimiento calórico diario y las comidas sugeridas.
- Consultar el historial de sus mediciones de progreso, registradas por su entrenador, y revisar su evolución.
- Registrar su asistencia al gimnasio.
- Revisar el estado de su membresía, su fecha de vencimiento y su saldo pendiente, si lo hubiera.
- Consultar sus pagos y descargar el recibo de cada uno en PDF.
- Solicitar una compra en la tienda en línea y pagarla con el código QR de Yape; la compra queda pendiente hasta que el personal del gimnasio confirma el pago.
- Actualizar sus datos personales y cambiar su contraseña.

#### 9.1.5. Problemas frecuentes y recomendaciones de uso

La Tabla 21 reúne las situaciones más comunes durante el uso del sistema, su causa y la acción recomendada:

**Tabla 21**

*Problemas frecuentes y solución*

| Situación | Causa probable | Qué hacer |
|---|---|---|
| No se puede iniciar sesión | Correo o contraseña incorrectos | Revisar los datos ingresados o usar la recuperación de contraseña |
| El sistema muestra «Demasiados intentos fallidos» | Cinco intentos fallidos en 15 minutos | Esperar unos minutos y volver a intentarlo con los datos correctos |
| No llega el correo de verificación o de recuperación | Correo mal escrito o filtrado como no deseado | Revisar la carpeta de correo no deseado; si persiste, solicitar al ADMIN que verifique el correo registrado o restablezca la contraseña |
| La primera carga del sistema tarda varios segundos | Reactivación del servidor tras un período sin uso (sección 7.2) | Esperar a que cargue; las operaciones siguientes responden con normalidad |
| No se puede registrar una venta | La cantidad supera el stock disponible | Revisar el inventario o confirmar la compra pendiente del producto |
| No se puede registrar un pago | El monto ingresado es cero o negativo | Ingresar un monto mayor que cero |
| La rutina generada no incluye ejercicios de un grupo muscular | Restricción médica registrada o catálogo incompleto | Revisar las restricciones del cliente y el catálogo de ejercicios activos |
| El plan nutricional deja una franja horaria vacía | Restricción alimentaria registrada o catálogo de comidas incompleto para esa franja | Revisar las restricciones del cliente y el catálogo de comidas activas, o completar esa franja manualmente |
| Un usuario no ve un módulo en su menú | Su rol no tiene permiso para ese módulo | Solicitar al ADMIN el cambio de rol, si corresponde a sus funciones |

*Nota.* Elaboración propia.

Como recomendaciones generales de uso: confirmar un pago solo después de verificar la transferencia en la aplicación de Yape o Plin; mantener actualizada la ficha deportiva de cada cliente y los catálogos de ejercicios, comidas y productos; dar de baja los registros en lugar de crear duplicados; y cerrar la sesión al terminar, especialmente en equipos compartidos.

### 9.2. Manual de instalación y mantenimiento

**Instalación local (resumen):**

1. Crear la base de datos PostgreSQL (`CREATE DATABASE gleyforgym;`).
2. Backend: crear entorno virtual (`python -m venv venv`), activarlo, instalar dependencias (`pip install -r requirements.txt`), configurar `backend/.env` con, como mínimo, `DATABASE_URL` y `SECRET_KEY` (único par obligatorio para levantar el backend), más las variables opcionales que habilitan una función específica si se definen: `CLOUDINARY_URL` (imágenes de ejercicios, productos, avisos y el logo del gimnasio), `BREVO_API_KEY`/`BREVO_SENDER_EMAIL`/`BREVO_SENDER_NAME` (envío real de correo), `ANTHROPIC_API_KEY`/`CLAUDE_MODEL_IA` (integración híbrida con Claude), `RUC_EMPRESA`/`RAZON_SOCIAL` (datos del gimnasio en el comprobante ticket 80mm, con valor por defecto si se omiten) y `ALGORITHM`/`ACCESS_TOKEN_EXPIRE_MINUTES`/`CORS_ORIGINS`/`FRONTEND_URL` (todas con un valor por defecto razonable); inicializar las tablas (`python create_db.py`) y levantar el servidor (`uvicorn app.main:app --reload`), disponible en `http://127.0.0.1:8000` con documentación interactiva en `/docs`.
3. Frontend: instalar dependencias (`npm install`) y levantar el servidor de desarrollo (`npm run dev`), disponible en `http://localhost:5173`.
4. Verificar: backend y frontend responden, y el usuario administrador sembrado por `create_db.py` permite iniciar sesión.

El detalle completo de la instalación, la solución de problemas comunes, el procedimiento para agregar un nuevo endpoint, pantalla o tabla, y la guía de despliegue en producción se encuentran en la documentación técnica del repositorio del proyecto (ver Anexos).

### 9.3. Escalabilidad y seguridad a largo plazo

La arquitectura actual cubre las necesidades del gimnasio en su escala presente. Las principales líneas de mejora para su escalabilidad y seguridad a largo plazo son las siguientes:

- **Infraestructura de despliegue**: migrar el backend y la base de datos a un servidor privado virtual (VPS), lo que eliminaría el *cold start* del plan gratuito de Render (sección 7.2) y la expiración de la base de datos gratuita a los 90 días. Esa migración permitiría además ejecutar varios procesos del servidor en paralelo, distribuir el limitador de intentos de inicio de sesión mediante Redis en lugar de la memoria del proceso, y gestionar copias de seguridad propias de la base de datos.
- **Facturación electrónica**: la emisión de comprobantes electrónicos ante SUNAT (boleta de venta y nota de crédito, con firma digital y código QR) se integró directamente contra los servicios web de SUNAT y se probó en su ambiente de pruebas; queda pendiente únicamente su activación en el ambiente de producción.
- **Pagos en línea**: los pagos se confirman manualmente por el personal tras verificar la transferencia por Yape o Plin, o el pago en efectivo. La integración de una pasarela de pago en línea queda como una mejora futura, sujeta a que el gimnasio habilite una cuenta de comercio con el proveedor.
