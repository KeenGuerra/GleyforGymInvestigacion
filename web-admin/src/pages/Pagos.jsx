import React, { useCallback, useEffect, useState } from "react";
import api from "../api/api";
import { exportarCsv } from "../utils/exportarCsv";
import { descargarBlob } from "../utils/descargarArchivo";
import { MSG_CLIENTE_NO_ENCONTRADO } from "../api/constants";
import { formatearFecha as formatearFechaBase, obtenerFechaLocalISO } from "../utils/formatearFecha";
import { useConfirmacion } from "../hooks/useConfirmacion";
import ConfirmModal from "../components/ConfirmModal";

const PAGOS_POR_PAGINA = 20;

function Pagos() {
  const { pregunta, confirmarAccion, responderConfirmacion } = useConfirmacion();
  const [pagos, setPagos] = useState([]);
  const [clientes, setClientes] = useState([]);
  const [asignaciones, setAsignaciones] = useState([]);
  const [busqueda, setBusqueda] = useState("");
  const [editandoId, setEditandoId] = useState(null);
  const [error, setError] = useState("");
  const [pagina, setPagina] = useState(0);
  const [haySiguiente, setHaySiguiente] = useState(false);
  const [confirmandoId, setConfirmandoId] = useState(null);
  const [comprobantesPorPago, setComprobantesPorPago] = useState({});

  const hoy = obtenerFechaLocalISO();

  const formInicial = {
    id_cliente: "",
    id_cliente_membresia: "",
    monto: "",
    metodo_pago: "",
    fecha_pago: hoy,
    estado: "PAGADO",
    observacion: "",
  };

  const [form, setForm] = useState(formInicial);

  // Solo los pagos PAGADO, o anulados despues de haberlo estado, pueden
  // tener un comprobante declarado (ver
  // app/facturacion_electronica/servicio.py). Un 404 es normal (SUNAT no
  // configurado todavía, o pago aún no declarado) y no se trata como error.
  const cargarComprobantes = async (listaPagos) => {
    const relevantes = listaPagos.filter((p) => ["PAGADO", "ANULADO"].includes(p.estado));
    const resultados = await Promise.all(
      relevantes.map((p) =>
        api.get(`/pagos/${p.id_pago}/comprobante-electronico`)
          .then((res) => [p.id_pago, res.data])
          .catch(() => [p.id_pago, null])
      )
    );
    setComprobantesPorPago(Object.fromEntries(resultados));
  };

  const cargarDatos = useCallback(async (paginaActual = pagina) => {
    try {
      setError("");

      const [resPagos, resClientes, resAsignaciones] = await Promise.all([
        api.get("/pagos/", {
          params: { skip: paginaActual * PAGOS_POR_PAGINA, limit: PAGOS_POR_PAGINA },
        }),
        api.get("/clientes/"),
        api.get("/cliente-membresias/"),
      ]);

      setPagos(resPagos.data);
      setHaySiguiente(resPagos.data.length === PAGOS_POR_PAGINA);
      setClientes(resClientes.data.filter((c) => c.estado === "ACTIVO"));
      setAsignaciones(resAsignaciones.data);
      cargarComprobantes(resPagos.data);
    } catch (error) {
      console.error(error);
      setError("Error al cargar los datos de pagos");
    }
  }, [pagina]);

  useEffect(() => {
    cargarDatos(pagina);
  }, [pagina, cargarDatos]);

  const formatearFecha = (fecha) => {
    if (!fecha) return "-";
    return formatearFechaBase(fecha);
  };

  const obtenerNombreCliente = (id_cliente) => {
    const cliente = clientes.find((c) => c.id_cliente === id_cliente);
    if (!cliente) return MSG_CLIENTE_NO_ENCONTRADO;
    return `${cliente.nombres || ""} ${cliente.apellidos || ""}`.trim();
  };

  const badgeColor = (estado) => {
    if (estado === "PAGADO") return "badge badge-success";
    if (estado === "PENDIENTE") return "badge badge-warning";
    if (estado === "ANULADO") return "badge badge-danger";
    return "badge";
  };

  // Comprobante electrónico (Boleta SUNAT, ver app/facturacion_electronica):
  // "—" significa que todavía no hay ninguno declarado para este pago
  // (normal mientras SUNAT no esté configurado, o para pagos PENDIENTE/
  // ANULADO, que nunca llegan a declararse).
  const badgeComprobante = (comprobante) => {
    if (!comprobante) return <span className="badge">—</span>;
    // El registro mas reciente puede ser la Boleta o, si el pago se anulo
    // despues de tener una Boleta aceptada, la Nota de Credito que la anula
    // (ver app/facturacion_electronica/servicio.py, anular_comprobante()).
    if (comprobante.tipo_documento === "NOTA_CREDITO") {
      if (comprobante.estado === "ACEPTADO") return <span className="badge badge-danger">Anulado (N. Crédito)</span>;
      if (comprobante.estado === "RECHAZADO") return <span className="badge badge-danger">N. Crédito rechazada</span>;
      return <span className="badge badge-warning">N. Crédito pendiente</span>;
    }
    if (comprobante.estado === "ACEPTADO") return <span className="badge badge-success">Aceptado</span>;
    if (comprobante.estado === "RECHAZADO") return <span className="badge badge-danger">Rechazado</span>;
    return <span className="badge badge-warning">Pendiente</span>;
  };

  const asignacionesCliente = asignaciones.filter(
    (a) => a.id_cliente === Number(form.id_cliente) && a.estado === "ACTIVA"
  );

  const validarFormulario = () => {
    if (!form.id_cliente) return "Seleccione un cliente";
    if (!form.id_cliente_membresia) return "Seleccione la membresía asociada a este pago";
    if (!form.monto || Number(form.monto) <= 0)
      return "El monto debe ser mayor a 0";
    if (!form.metodo_pago) return "Seleccione un método de pago";
    if (!form.fecha_pago) return "Seleccione la fecha de pago";
    return "";
  };

  const limpiarFormulario = () => {
    setForm(formInicial);
    setEditandoId(null);
    setError("");
  };

  const guardarPago = async (e) => {
    e.preventDefault();
    setError("");

    const mensajeError = validarFormulario();

    if (mensajeError) {
      setError(mensajeError);
      return;
    }

    const data = {
      id_cliente: Number(form.id_cliente),
      id_cliente_membresia: form.id_cliente_membresia
        ? Number(form.id_cliente_membresia)
        : null,
      monto: Number(form.monto),
      metodo_pago: form.metodo_pago,
      fecha_pago: form.fecha_pago,
      estado: form.estado,
      observacion: form.observacion || null,
    };

    try {
      if (editandoId) {
        await api.put(`/pagos/${editandoId}`, {
          id_cliente_membresia: data.id_cliente_membresia,
          monto: data.monto,
          metodo_pago: data.metodo_pago,
          fecha_pago: data.fecha_pago,
          estado: data.estado,
          observacion: data.observacion,
        });
      } else {
        await api.post("/pagos/", data);
      }

      limpiarFormulario();
      cargarDatos();
    } catch (error) {
      console.error(error);
      setError(error.response?.data?.detail || "Error al guardar el pago");
    }
  };

  const editarPago = (pago) => {
    setEditandoId(pago.id_pago);

    setForm({
      id_cliente: pago.id_cliente || "",
      id_cliente_membresia: pago.id_cliente_membresia || "",
      monto: pago.monto || "",
      metodo_pago: pago.metodo_pago || "",
      fecha_pago: pago.fecha_pago || hoy,
      estado: pago.estado || "PAGADO",
      observacion: pago.observacion || "",
    });

    globalThis.scrollTo({ top: 0, behavior: "smooth" });
  };

  const anularPago = async (id_pago) => {
    if (!(await confirmarAccion("¿Seguro que deseas anular este pago?"))) return;

    try {
      await api.delete(`/pagos/${id_pago}`);
      cargarDatos();
    } catch (error) {
      console.error(error);
      setError("Error al anular el pago");
    }
  };

  const confirmarPago = async (id_pago) => {
    try {
      setConfirmandoId(id_pago);
      setError("");
      await api.post(`/pagos/${id_pago}/confirmar`);
      await cargarDatos();
    } catch (error) {
      console.error(error);
      setError(error.response?.data?.detail || "No se pudo confirmar el pago");
    } finally {
      setConfirmandoId(null);
    }
  };

  const descargarRecibo = async (id_pago) => {
    try {
      const res = await api.get(`/pagos/${id_pago}/recibo`, { responseType: "blob" });
      descargarBlob(res.data, `recibo-pago-${id_pago}.pdf`);
    } catch (error) {
      console.error(error);
      setError("No se pudo descargar el recibo");
    }
  };

  const descargarNotaCredito = async (id_pago) => {
    try {
      const res = await api.get(`/pagos/${id_pago}/nota-credito`, { responseType: "blob" });
      descargarBlob(res.data, `nota-credito-pago-${id_pago}.pdf`);
    } catch (error) {
      console.error(error);
      setError("No se pudo descargar la nota de crédito");
    }
  };

  const pagosFiltrados = pagos.filter((pago) => {
    const texto = busqueda.toLowerCase();
    return (
      obtenerNombreCliente(pago.id_cliente).toLowerCase().includes(texto) ||
      String(pago.metodo_pago || "").toLowerCase().includes(texto) ||
      String(pago.estado || "").toLowerCase().includes(texto)
    );
  });

  const total = pagosFiltrados
    .filter((p) => p.estado !== "ANULADO")
    .reduce((t, p) => t + Number(p.monto || 0), 0);

  return (
    <div className="page-container">
      <section className="page-header-pro">
        <div>
          <span className="badge">PAGOS</span>
          <h1>Gestión de pagos</h1>
          <p>Registra y controla los pagos del gimnasio.</p>
        </div>

        <button
          className="btn-secondary"
          onClick={() =>
            exportarCsv(
              "pagos.csv",
              [
                { etiqueta: "ID", valor: "id_pago" },
                { etiqueta: "Cliente", valor: "id_cliente" },
                { etiqueta: "Monto", valor: "monto" },
                { etiqueta: "Método", valor: "metodo_pago" },
                { etiqueta: "Fecha", valor: "fecha_pago" },
                { etiqueta: "Estado", valor: "estado" },
              ],
              pagosFiltrados
            )
          }
        >
          Exportar CSV
        </button>
      </section>

      <div className="stats-grid">
        <div className="stat-card">
          <span>Total pagos</span>
          <h2>{pagos.length}</h2>
        </div>

        <div className="stat-card highlight">
          <span>Ingresos</span>
          <h2>S/ {total.toFixed(2)}</h2>
        </div>

        <div className="stat-card">
          <span>Filtrados</span>
          <h2>{pagosFiltrados.length}</h2>
        </div>
      </div>

      <form onSubmit={guardarPago} className="form-card">
        <div className="card-header">
          <h2>{editandoId ? "Editar pago" : "Nuevo pago"}</h2>
        </div>

        {error && <p className="error-message">{error}</p>}

        <div className="form-grid">
          <div className="form-field">
            <label htmlFor="id_cliente">Cliente</label>
            <select
              id="id_cliente"
              value={form.id_cliente}
              onChange={(e) =>
                setForm({
                  ...form,
                  id_cliente: e.target.value,
                  id_cliente_membresia: "",
                })
              }
            >
              <option value="">Seleccione cliente</option>
              {clientes.map((c) => (
                <option key={c.id_cliente} value={c.id_cliente}>
                  {c.nombres} {c.apellidos}
                </option>
              ))}
            </select>
          </div>

          <div className="form-field">
            <label htmlFor="id_cliente_membresia">Membresía</label>
            <select
              id="id_cliente_membresia"
              value={form.id_cliente_membresia}
              onChange={(e) => {
                const idSeleccionada = e.target.value;
                const asignacion = asignacionesCliente.find(
                  (a) => String(a.id_cliente_membresia) === idSeleccionada
                );
                const saldo = asignacion?.saldo_pendiente || 0;
                setForm({
                  ...form,
                  id_cliente_membresia: idSeleccionada,
                  monto: !form.monto && saldo > 0 ? String(saldo) : form.monto,
                });
              }}
            >
              <option value="">Seleccione membresía</option>
              {asignacionesCliente.map((a) => (
                <option key={a.id_cliente_membresia} value={a.id_cliente_membresia}>
                  {a.nombre_membresia || `Membresía #${a.id_cliente_membresia}`} ({a.estado}, vence {formatearFecha(a.fecha_fin)}) —{" "}
                  {(a.saldo_pendiente || 0) === 0 ? "pagado completo" : `falta S/ ${a.saldo_pendiente.toFixed(2)}`}
                </option>
              ))}
            </select>
          </div>

          <div className="form-field">
            <label htmlFor="monto">Monto (S/)</label>
            <input
              id="monto"
              type="number"
              placeholder="Monto"
              value={form.monto}
              onChange={(e) => setForm({ ...form, monto: e.target.value })}
            />
          </div>

          <div className="form-field">
            <label htmlFor="metodo_pago">Método de pago</label>
            <select
              id="metodo_pago"
              value={form.metodo_pago}
              onChange={(e) =>
                setForm({ ...form, metodo_pago: e.target.value })
              }
            >
              <option value="">Seleccione método</option>
              <option>YAPE</option>
              <option>PLIN</option>
              <option>EFECTIVO</option>
            </select>
          </div>

          <div className="form-field">
            <label htmlFor="fecha_pago">Fecha de pago</label>
            <input
              id="fecha_pago"
              type="date"
              value={form.fecha_pago}
              onChange={(e) =>
                setForm({ ...form, fecha_pago: e.target.value })
              }
            />
          </div>
        </div>

        <div className="form-actions">
          <button type="submit" className="btn-primary">
            {editandoId ? "Actualizar" : "Guardar"}
          </button>
        </div>
      </form>

      <section className="table-card">
        <div className="table-header">
          <h2>Lista de pagos</h2>

          <input
            className="search-input"
            placeholder="Buscar..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
          />
        </div>

        <table className="table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Cliente</th>
              <th>Monto</th>
              <th>Método</th>
              <th>Fecha</th>
              <th>Estado</th>
              <th>Comprobante electrónico</th>
              <th></th>
            </tr>
          </thead>

          <tbody>
            {pagosFiltrados.map((p) => (
              <tr key={p.id_pago}>
                <td>#{p.id_pago}</td>
                <td>{obtenerNombreCliente(p.id_cliente)}</td>
                <td>S/ {Number(p.monto).toFixed(2)}</td>
                <td>{p.metodo_pago}</td>
                <td>{formatearFecha(p.fecha_pago)}</td>
                <td>
                  <span className={badgeColor(p.estado)}>{p.estado}</span>
                  {p.origen === "AUTOSERVICIO" && p.estado === "PENDIENTE" && (
                    <span className="badge" title="El cliente paga por su cuenta escaneando el QR de Yape — confirma aquí cuando veas que la transferencia llegó.">
                      En línea
                    </span>
                  )}
                </td>
                <td title={comprobantesPorPago[p.id_pago]?.mensaje_sunat || ""}>
                  {badgeComprobante(comprobantesPorPago[p.id_pago])}
                </td>
                <td className="table-actions">
                  <button className="btn-secondary" onClick={() => editarPago(p)}>Editar</button>
                  {p.estado === "PENDIENTE" && (
                    <button
                      className="btn-primary"
                      disabled={confirmandoId === p.id_pago}
                      onClick={() => confirmarPago(p.id_pago)}
                      title="Confirma este pago después de verificar en tu Yape que la transferencia llegó."
                    >
                      {confirmandoId === p.id_pago ? "Confirmando..." : "Confirmar pago"}
                    </button>
                  )}
                  <button className="btn-secondary" onClick={() => descargarRecibo(p.id_pago)}>Recibo</button>
                  {comprobantesPorPago[p.id_pago]?.tipo_documento === "NOTA_CREDITO" &&
                    comprobantesPorPago[p.id_pago]?.estado === "ACEPTADO" && (
                      <button className="btn-secondary" onClick={() => descargarNotaCredito(p.id_pago)}>
                        Nota de crédito
                      </button>
                    )}
                  <button
                    className="btn-danger"
                    onClick={() => anularPago(p.id_pago)}
                  >
                    Anular
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="card-actions">
          <button
            className="btn-secondary"
            disabled={pagina === 0}
            onClick={() => setPagina((p) => Math.max(0, p - 1))}
          >
            Anterior
          </button>
          <span>Página {pagina + 1}</span>
          <button
            className="btn-secondary"
            disabled={!haySiguiente}
            onClick={() => setPagina((p) => p + 1)}
          >
            Siguiente
          </button>
        </div>
      </section>

      <ConfirmModal pregunta={pregunta} onResponder={responderConfirmacion} />
    </div>
  );
}

export default Pagos;