import React, { useState } from "react";
import api from "../api/api";
import { exportarCsv } from "../utils/exportarCsv";
import { descargarBlob } from "../utils/descargarArchivo";
import { formatearFecha } from "../utils/formatearFecha";
import { useConfirmacion } from "../hooks/useConfirmacion";
import ConfirmModal from "../components/ConfirmModal";

function primerDiaDelMes() {
  const hoy = new Date();
  return new Date(hoy.getFullYear(), hoy.getMonth(), 1).toISOString().slice(0, 10);
}

function Reportes() {
  const { pregunta, confirmarAccion, responderConfirmacion } = useConfirmacion();
  // Agrupa las ~13 secciones de este reporte en pestañas para que no sea
  // una sola pagina larguisima con todo mezclado. Los paneles inactivos se
  // ocultan con CSS (no se dejan de montar) para no perder lo ya consultado
  // en otra pestaña al volver.
  const [tabActivo, setTabActivo] = useState("finanzas");
  const panelClass = (id) => `tab-panel${tabActivo === id ? "" : " tab-panel-oculto"}`;
  const [desde, setDesde] = useState(primerDiaDelMes());
  const [hasta, setHasta] = useState(new Date().toISOString().slice(0, 10));
  const [resumenGeneral, setResumenGeneral] = useState(null);
  const [ingresos, setIngresos] = useState(null);
  const [compras, setCompras] = useState(null);
  const [asistencias, setAsistencias] = useState(null);
  const [productosMasVendidos, setProductosMasVendidos] = useState(null);
  const [ventasPorMetodo, setVentasPorMetodo] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [exportandoTesis, setExportandoTesis] = useState("");
  const [descargandoExcel, setDescargandoExcel] = useState(false);
  const [descargandoPostest, setDescargandoPostest] = useState(false);

  const [diasVencimiento, setDiasVencimiento] = useState(7);
  const [membresiasPorVencer, setMembresiasPorVencer] = useState(null);
  const [cargandoVencimiento, setCargandoVencimiento] = useState(false);
  const [mensajes, setMensajes] = useState({});

  const [saldosPendientes, setSaldosPendientes] = useState(null);
  const [cargandoSaldos, setCargandoSaldos] = useState(false);
  const [mensajesSaldo, setMensajesSaldo] = useState({});

  // { TIPO: [id_cliente, ...] } -- a quién ya se le mandó cada tipo de aviso
  // HOY, para no repetirle el mismo mensaje dos veces (ver backend
  // /reportes/whatsapp/enviados-hoy).
  const [enviadosHoy, setEnviadosHoy] = useState({});

  const [cumpleanosHoy, setCumpleanosHoy] = useState(null);
  const [cargandoCumpleanos, setCargandoCumpleanos] = useState(false);
  const [mensajesCumpleanos, setMensajesCumpleanos] = useState({});

  const [diasSocios, setDiasSocios] = useState(7);
  const [sociosNuevos, setSociosNuevos] = useState(null);
  const [cargandoSocios, setCargandoSocios] = useState(false);
  const [mensajesBienvenida, setMensajesBienvenida] = useState({});

  const [diasInactividad, setDiasInactividad] = useState(15);
  const [clientesInactivos, setClientesInactivos] = useState(null);
  const [cargandoInactivos, setCargandoInactivos] = useState(false);
  const [mensajesInactivos, setMensajesInactivos] = useState({});

  const [clientesParaFeriado, setClientesParaFeriado] = useState(null);
  const [cargandoFeriado, setCargandoFeriado] = useState(false);
  const [mensajeFeriado, setMensajeFeriado] = useState(
    "¡Hola! 👋\n\nTe avisamos que por feriado el gimnasio tendrá un horario especial. " +
    "Cualquier consulta, escríbenos.\n\n*GLEYFORGYM* 🏋️"
  );

  const [comprobantesPendientes, setComprobantesPendientes] = useState(null);
  const [cargandoComprobantes, setCargandoComprobantes] = useState(false);
  const [reintentandoId, setReintentandoId] = useState(null);

  const [corteTiempos, setCorteTiempos] = useState(() => {
    const fecha = new Date();
    fecha.setDate(fecha.getDate() - 30);
    return fecha.toISOString().slice(0, 10);
  });
  const [limpiandoTiempos, setLimpiandoTiempos] = useState(false);
  const [resultadoLimpieza, setResultadoLimpieza] = useState("");

  const generarReporte = async (rangoOverride) => {
    const rangoDesde = rangoOverride?.desde ?? desde;
    const rangoHasta = rangoOverride?.hasta ?? hasta;

    if (!rangoDesde || !rangoHasta) {
      setError("Selecciona una fecha de inicio y de fin");
      return;
    }
    if (rangoDesde > rangoHasta) {
      setError("La fecha de inicio no puede ser posterior a la fecha de fin");
      return;
    }

    try {
      setCargando(true);
      setError("");

      const [resResumen, resIngresos, resCompras, resAsistencias, resProductos, resMetodoPago] = await Promise.all([
        api.get("/reportes/resumen-general", { params: { desde: rangoDesde, hasta: rangoHasta } }),
        api.get("/reportes/ingresos", { params: { desde: rangoDesde, hasta: rangoHasta } }),
        api.get("/reportes/compras", { params: { desde: rangoDesde, hasta: rangoHasta } }),
        api.get("/reportes/asistencias", { params: { desde: rangoDesde, hasta: rangoHasta } }),
        api.get("/reportes/productos-mas-vendidos", { params: { desde: rangoDesde, hasta: rangoHasta } }),
        api.get("/reportes/ventas-por-metodo-pago", { params: { desde: rangoDesde, hasta: rangoHasta } }),
      ]);

      setResumenGeneral(resResumen.data);
      setIngresos(resIngresos.data);
      setCompras(resCompras.data);
      setAsistencias(resAsistencias.data);
      setProductosMasVendidos(resProductos.data);
      setVentasPorMetodo(resMetodoPago.data);
    } catch (error) {
      console.error(error);
      setError("No se pudo generar el reporte");
    } finally {
      setCargando(false);
    }
  };

  const aLlaveFecha = (fecha) => fecha.toISOString().slice(0, 10);

  const aplicarAtajo = (tipo) => {
    const hoy = new Date();
    let inicio;
    if (tipo === "hoy") {
      inicio = hoy;
    } else if (tipo === "semana") {
      // Lunes de esta semana (si hoy es domingo, retrocede 6 días).
      const diaSemana = hoy.getDay();
      const diasDesdeLunes = diaSemana === 0 ? 6 : diaSemana - 1;
      inicio = new Date(hoy);
      inicio.setDate(hoy.getDate() - diasDesdeLunes);
    } else {
      inicio = new Date(hoy.getFullYear(), hoy.getMonth(), 1);
    }

    const nuevoRango = { desde: aLlaveFecha(inicio), hasta: aLlaveFecha(hoy) };
    setDesde(nuevoRango.desde);
    setHasta(nuevoRango.hasta);
    generarReporte(nuevoRango);
  };

  const exportarIngresos = () => {
    exportarCsv(
      `ingresos-${desde}-a-${hasta}.csv`,
      [
        { etiqueta: "Fecha", valor: "fecha" },
        { etiqueta: "Monto (S/)", valor: "monto" },
      ],
      ingresos?.por_dia || []
    );
  };

  const exportarCompras = () => {
    exportarCsv(
      `compras-${desde}-a-${hasta}.csv`,
      [
        { etiqueta: "Fecha", valor: "fecha" },
        { etiqueta: "Monto (S/)", valor: "monto" },
      ],
      compras?.por_dia || []
    );
  };

  const exportarResumenGeneral = () => {
    if (!resumenGeneral?.ingresos) return;
    exportarCsv(
      `resumen-general-${desde}-a-${hasta}.csv`,
      [
        { etiqueta: "Concepto", valor: "concepto" },
        { etiqueta: "Valor", valor: "valor" },
      ],
      [
        { concepto: "Ingresos por membresías (S/)", valor: resumenGeneral.ingresos.pagos_membresia },
        { concepto: "Ingresos por ventas de productos (S/)", valor: resumenGeneral.ingresos.ventas_productos },
        { concepto: "Ingresos totales (S/)", valor: resumenGeneral.ingresos.total },
        { concepto: "Egresos por compras a proveedores (S/)", valor: resumenGeneral.egresos.compras_proveedores },
        { concepto: "Utilidad neta (S/)", valor: resumenGeneral.utilidad_neta },
        { concepto: "Asistencias en el período", valor: resumenGeneral.asistencias_periodo },
        { concepto: "Clientes nuevos en el período", valor: resumenGeneral.clientes_nuevos_periodo },
        { concepto: "Membresías vencidas en el período", valor: resumenGeneral.membresias_vencidas_periodo },
        { concepto: "Productos con stock bajo (hoy)", valor: resumenGeneral.productos_stock_bajo },
      ]
    );
  };

  const descargarReporteCompletoExcel = async () => {
    if (!desde || !hasta) {
      setError("Selecciona una fecha de inicio y de fin");
      return;
    }
    try {
      setDescargandoExcel(true);
      setError("");
      const res = await api.get("/reportes/general-completo/excel", {
        params: { desde, hasta },
        responseType: "blob",
      });
      descargarBlob(res.data, `reporte-general-${desde}-a-${hasta}.xlsx`);
    } catch (err) {
      console.error(err);
      setError("No se pudo descargar el reporte general completo");
    } finally {
      setDescargandoExcel(false);
    }
  };

  const descargarFichasPostestExcel = async () => {
    if (!desde || !hasta) {
      setError("Selecciona una fecha de inicio y de fin");
      return;
    }
    try {
      setDescargandoPostest(true);
      setError("");
      const res = await api.get("/reportes/postest/excel", {
        params: { desde, hasta },
        responseType: "blob",
      });
      descargarBlob(res.data, `fichas-postest-${desde}-a-${hasta}.xlsx`);
    } catch (err) {
      console.error(err);
      setError("No se pudo descargar las fichas del postest");
    } finally {
      setDescargandoPostest(false);
    }
  };

  const exportarAsistencias = () => {
    exportarCsv(
      `asistencias-${desde}-a-${hasta}.csv`,
      [
        { etiqueta: "Fecha", valor: "fecha" },
        { etiqueta: "Cantidad", valor: "cantidad" },
      ],
      asistencias?.por_dia || []
    );
  };

  const exportarF07Kcal = async () => {
    try {
      setExportandoTesis("F-07");
      setError("");
      const res = await api.get("/reportes/ia/kcal");
      exportarCsv(
        "F-07-kcal-plan-vs-objetivo.csv",
        [
          { etiqueta: "Código cliente", valor: "codigo_cliente" },
          { etiqueta: "Kcal plan", valor: "kcal_plan" },
          { etiqueta: "Kcal objetivo", valor: "kcal_objetivo" },
          { etiqueta: "Desviación %", valor: "desviacion_pct" },
        ],
        res.data
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-07");
    } finally {
      setExportandoTesis("");
    }
  };

  const exportarF08Decisiones = async () => {
    try {
      setExportandoTesis("F-08");
      setError("");
      const res = await api.get("/reportes/ia/decisiones");
      exportarCsv(
        "F-08-decisiones-revision.csv",
        [
          { etiqueta: "Código cliente", valor: "codigo_cliente" },
          { etiqueta: "Código rutina", valor: "codigo_rutina" },
          { etiqueta: "Decisión", valor: "decision" },
          { etiqueta: "Cambios realizados", valor: "cambios_realizados" },
          { etiqueta: "Fecha", valor: "fecha" },
        ],
        res.data
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-08");
    } finally {
      setExportandoTesis("");
    }
  };

  const exportarF09Restricciones = async () => {
    try {
      setExportandoTesis("F-09");
      setError("");
      const res = await api.get("/reportes/ia/restricciones");
      exportarCsv(
        "F-09-verificacion-restricciones.csv",
        [
          { etiqueta: "Código cliente", valor: "codigo_cliente" },
          { etiqueta: "Tipo", valor: "tipo" },
          { etiqueta: "Objetivo", valor: "objetivo" },
          { etiqueta: "Restricciones registradas", valor: "restricciones_registradas" },
          { etiqueta: "¿Viola restricción?", valor: (fila) => (fila.viola_restriccion ? "Sí" : "No") },
        ],
        res.data
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-09");
    } finally {
      setExportandoTesis("");
    }
  };

  const exportarF04Tiempos = async () => {
    try {
      setExportandoTesis("F-04");
      setError("");
      const res = await api.get("/reportes/sistema/tiempos-respuesta", { params: { desde, hasta } });
      exportarCsv(
        `F-04-tiempos-respuesta-${desde}-a-${hasta}.csv`,
        [
          { etiqueta: "Módulo", valor: "modulo" },
          { etiqueta: "Tiempo promedio (ms)", valor: "tiempo_promedio_ms" },
          { etiqueta: "N° de operaciones", valor: "n_operaciones" },
        ],
        res.data
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-04");
    } finally {
      setExportandoTesis("");
    }
  };

  const limpiarTiemposRespuesta = async () => {
    if (!corteTiempos) {
      setError("Selecciona una fecha de corte");
      return;
    }
    const confirmado = await confirmarAccion(
      `Esto elimina para siempre los registros de tiempo de respuesta (F-04) anteriores al ${corteTiempos}. No se puede deshacer. ¿Continuar?`
    );
    if (!confirmado) {
      return;
    }

    try {
      setLimpiandoTiempos(true);
      setError("");
      setResultadoLimpieza("");
      const res = await api.delete("/reportes/sistema/tiempos-respuesta", {
        params: { antes_de: corteTiempos },
      });
      setResultadoLimpieza(`Se eliminaron ${res.data.eliminados} registros.`);
    } catch (err) {
      console.error(err);
      setError("No se pudo limpiar los registros de tiempo de respuesta");
    } finally {
      setLimpiandoTiempos(false);
    }
  };

  const cargarComprobantesPendientes = async () => {
    try {
      setCargandoComprobantes(true);
      setError("");
      const res = await api.get("/facturacion-electronica/pendientes");
      setComprobantesPendientes(res.data);
    } catch (err) {
      console.error(err);
      setError("No se pudieron cargar los comprobantes electrónicos pendientes");
    } finally {
      setCargandoComprobantes(false);
    }
  };

  const reintentarComprobante = async (idComprobante) => {
    try {
      setReintentandoId(idComprobante);
      setError("");
      await api.post(`/facturacion-electronica/reintentar/${idComprobante}`);
      await cargarComprobantesPendientes();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "No se pudo reintentar el comprobante");
    } finally {
      setReintentandoId(null);
    }
  };

  const exportarF05Registros = async () => {
    try {
      setExportandoTesis("F-05");
      setError("");
      const res = await api.get("/reportes/sistema/registros-recientes", { params: { desde, hasta } });
      exportarCsv(
        `F-05-registros-recientes-${desde}-a-${hasta}.csv`,
        [
          { etiqueta: "Entidad", valor: "entidad" },
          { etiqueta: "ID", valor: "id_entidad" },
          { etiqueta: "Acción", valor: "accion" },
          { etiqueta: "Detalle", valor: "detalle" },
          { etiqueta: "Fecha", valor: "fecha" },
        ],
        res.data
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-05");
    } finally {
      setExportandoTesis("");
    }
  };

  const exportarF12Duplicidad = async () => {
    try {
      setExportandoTesis("F-12");
      setError("");
      const res = await api.get("/reportes/sistema/duplicidad", { params: { desde, hasta } });
      exportarCsv(
        `F-12-duplicidad-${desde}-a-${hasta}.csv`,
        [
          { etiqueta: "Tipo de hallazgo", valor: "tipo_hallazgo" },
          { etiqueta: "Entidad", valor: "entidad" },
          { etiqueta: "ID", valor: "id_entidad" },
          { etiqueta: "Detalle", valor: "detalle" },
        ],
        res.data
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-12");
    } finally {
      setExportandoTesis("");
    }
  };

  const exportarF15Progreso = async () => {
    try {
      setExportandoTesis("F-15");
      setError("");
      const res = await api.get("/reportes/progreso-fisico", { params: { desde, hasta } });
      exportarCsv(
        `F-15-seguimiento-progreso-${desde}-a-${hasta}.csv`,
        [
          { etiqueta: "Código cliente", valor: "codigo_cliente" },
          { etiqueta: "¿Tiene seguimiento?", valor: (fila) => (fila.tiene_seguimiento ? "Sí" : "No") },
        ],
        res.data.detalle || []
      );
    } catch (err) {
      console.error(err);
      setError("No se pudo exportar F-15");
    } finally {
      setExportandoTesis("");
    }
  };

  const exportarProductosMasVendidos = () => {
    exportarCsv(
      `productos-mas-vendidos-${desde}-a-${hasta}.csv`,
      [
        { etiqueta: "Producto", valor: "producto" },
        { etiqueta: "Cantidad vendida", valor: "cantidad_vendida" },
        { etiqueta: "Ingresos (S/)", valor: "ingresos" },
      ],
      productosMasVendidos || []
    );
  };

  const exportarVentasPorMetodo = () => {
    exportarCsv(
      `ventas-por-metodo-pago-${desde}-a-${hasta}.csv`,
      [
        { etiqueta: "Método de pago", valor: "metodo_pago" },
        { etiqueta: "Monto (S/)", valor: "monto" },
        { etiqueta: "Cantidad de ventas", valor: "cantidad" },
      ],
      ventasPorMetodo?.por_metodo || []
    );
  };

  const consultarMembresiasPorVencer = async () => {
    try {
      setCargandoVencimiento(true);
      setError("");
      const res = await api.get("/reportes/membresias-por-vencer", { params: { dias: diasVencimiento } });
      setMembresiasPorVencer(res.data);

      const mensajesIniciales = {};
      res.data.forEach((fila) => {
        mensajesIniciales[fila.id_cliente_membresia] = mensajePredeterminado(fila);
      });
      setMensajes(mensajesIniciales);
      await cargarEnviadosHoy("VENCIMIENTO");
    } catch (err) {
      console.error(err);
      setError("No se pudo consultar las membresías por vencer");
    } finally {
      setCargandoVencimiento(false);
    }
  };

  const mensajePredeterminado = (fila) => {
    const primerNombre = (fila.nombre_cliente || "").split(" ")[0] || "";
    // *texto* = negrita en WhatsApp. La fecha se muestra en formato largo
    // ("14 de noviembre de 2026") en vez del ISO crudo ("2026-11-14"), que
    // se ve mejor en un chat. formatearFecha ya corrige el salto de día en
    // husos horarios negativos (ver web-admin/src/utils/formatearFecha.js).
    const fechaLegible = formatearFecha(fila.fecha_fin, {
      day: "numeric",
      month: "long",
      year: "numeric",
    });
    return (
      `¡Hola ${primerNombre}! 👋\n\n` +
      `Tu membresía *${fila.nombre_membresia || ""}* vence el *${fechaLegible}* 📅\n\n` +
      "Renueva a tiempo y sigue entrenando sin interrupciones 💪\n\n" +
      "*GLEYFORGYM* 🏋️"
    );
  };

  // Un envío "masivo" acá sigue siendo un link wa.me por persona (WhatsApp no
  // deja mandar de verdad en masa sin su API de pago) -- lo único que evita
  // repetirle el mismo aviso dos veces a la misma persona el mismo día es
  // que el backend recuerda a quién ya se le marcó "enviado" hoy.
  const cargarEnviadosHoy = async (tipo) => {
    try {
      const res = await api.get("/reportes/whatsapp/enviados-hoy", { params: { tipo } });
      setEnviadosHoy((prev) => ({ ...prev, [tipo]: res.data }));
    } catch (err) {
      console.error(err);
    }
  };

  const yaEnviadoHoy = (tipo, idCliente) => (enviadosHoy[tipo] || []).includes(idCliente);

  const registrarEnvio = async (tipo, idCliente) => {
    try {
      await api.post("/reportes/whatsapp/registrar-envio", { id_cliente: idCliente, tipo });
      setEnviadosHoy((prev) => ({ ...prev, [tipo]: [...(prev[tipo] || []), idCliente] }));
    } catch (err) {
      console.error(err);
    }
  };

  const enviarWhatsApp = (fila, mensaje, tipo) => {
    const telefono = (fila.telefono_cliente || "").trim();
    if (!(telefono.length === 9 && /^\d+$/.test(telefono))) {
      setError(`${fila.nombre_cliente || "Este cliente"} no tiene un teléfono válido de 9 dígitos registrado.`);
      return;
    }
    const url = `https://wa.me/51${telefono}?text=${encodeURIComponent(mensaje)}`;
    globalThis.open(url, "_blank");
    if (tipo) registrarEnvio(tipo, fila.id_cliente);
  };

  const enviarRecordatorioWhatsApp = (fila) => {
    enviarWhatsApp(fila, mensajes[fila.id_cliente_membresia] ?? mensajePredeterminado(fila), "VENCIMIENTO");
  };

  const consultarSaldosPendientes = async () => {
    try {
      setCargandoSaldos(true);
      setError("");
      const res = await api.get("/reportes/saldos-pendientes");
      setSaldosPendientes(res.data);

      const mensajesIniciales = {};
      res.data.forEach((fila) => {
        mensajesIniciales[fila.id_cliente_membresia] = mensajePredeterminadoSaldo(fila);
      });
      setMensajesSaldo(mensajesIniciales);
      await cargarEnviadosHoy("SALDO_PENDIENTE");
    } catch (err) {
      console.error(err);
      setError("No se pudo consultar los saldos pendientes");
    } finally {
      setCargandoSaldos(false);
    }
  };

  const mensajePredeterminadoSaldo = (fila) => {
    const primerNombre = (fila.nombre_cliente || "").split(" ")[0] || "";
    return (
      `¡Hola ${primerNombre}! 👋\n\n` +
      `Tienes un saldo pendiente de *S/ ${Number(fila.saldo_pendiente).toFixed(2)}* por tu membresía *${fila.nombre_membresia || ""}* 💳\n\n` +
      "Puedes completar el pago cuando pases por el gimnasio.\n\n" +
      "*GLEYFORGYM* 🏋️"
    );
  };

  const enviarRecordatorioSaldoWhatsApp = (fila) => {
    enviarWhatsApp(fila, mensajesSaldo[fila.id_cliente_membresia] ?? mensajePredeterminadoSaldo(fila), "SALDO_PENDIENTE");
  };

  const exportarSaldosPendientes = () => {
    exportarCsv(
      "clientes-saldo-pendiente.csv",
      [
        { etiqueta: "Cliente", valor: "nombre_cliente" },
        { etiqueta: "Teléfono", valor: "telefono_cliente" },
        { etiqueta: "Membresía", valor: "nombre_membresia" },
        { etiqueta: "Pagado (S/)", valor: "monto_pagado" },
        { etiqueta: "Saldo pendiente (S/)", valor: "saldo_pendiente" },
      ],
      saldosPendientes || []
    );
  };

  const mensajePredeterminadoCumpleanos = (fila) => {
    const primerNombre = (fila.nombre_cliente || "").split(" ")[0] || "";
    return (
      `¡Feliz cumpleaños, ${primerNombre}! 🎉🎂\n\n` +
      "Todo el equipo de GLEYFORGYM te desea un gran día. ¡Sigue entrenando con toda la energía! 💪\n\n" +
      "*GLEYFORGYM* 🏋️"
    );
  };

  const consultarCumpleanosHoy = async () => {
    try {
      setCargandoCumpleanos(true);
      setError("");
      const res = await api.get("/reportes/cumpleanos-hoy");
      setCumpleanosHoy(res.data);

      const mensajesIniciales = {};
      res.data.forEach((fila) => {
        mensajesIniciales[fila.id_cliente] = mensajePredeterminadoCumpleanos(fila);
      });
      setMensajesCumpleanos(mensajesIniciales);
      await cargarEnviadosHoy("CUMPLEANOS");
    } catch (err) {
      console.error(err);
      setError("No se pudo consultar los cumpleaños de hoy");
    } finally {
      setCargandoCumpleanos(false);
    }
  };

  const enviarCumpleanosWhatsApp = (fila) => {
    enviarWhatsApp(fila, mensajesCumpleanos[fila.id_cliente] ?? mensajePredeterminadoCumpleanos(fila), "CUMPLEANOS");
  };

  const mensajePredeterminadoBienvenida = (fila) => {
    const primerNombre = (fila.nombre_cliente || "").split(" ")[0] || "";
    return (
      `¡Bienvenido a GLEYFORGYM, ${primerNombre}! 💪\n\n` +
      "Nos alegra tenerte en el equipo. Cualquier duda sobre tu plan, rutina o la app, el staff te ayuda con gusto.\n\n" +
      "*GLEYFORGYM* 🏋️"
    );
  };

  const consultarSociosNuevos = async () => {
    try {
      setCargandoSocios(true);
      setError("");
      const res = await api.get("/reportes/socios-nuevos", { params: { dias: diasSocios } });
      setSociosNuevos(res.data);

      const mensajesIniciales = {};
      res.data.forEach((fila) => {
        mensajesIniciales[fila.id_cliente] = mensajePredeterminadoBienvenida(fila);
      });
      setMensajesBienvenida(mensajesIniciales);
      await cargarEnviadosHoy("BIENVENIDA");
    } catch (err) {
      console.error(err);
      setError("No se pudo consultar los socios nuevos");
    } finally {
      setCargandoSocios(false);
    }
  };

  const enviarBienvenidaWhatsApp = (fila) => {
    enviarWhatsApp(fila, mensajesBienvenida[fila.id_cliente] ?? mensajePredeterminadoBienvenida(fila), "BIENVENIDA");
  };

  const mensajePredeterminadoInactivo = (fila) => {
    const primerNombre = (fila.nombre_cliente || "").split(" ")[0] || "";
    return (
      `¡Te extrañamos, ${primerNombre}! 👋\n\n` +
      "Hace rato no te vemos por el gimnasio. ¿Todo bien? Te esperamos para seguir entrenando 💪\n\n" +
      "*GLEYFORGYM* 🏋️"
    );
  };

  const consultarClientesInactivos = async () => {
    try {
      setCargandoInactivos(true);
      setError("");
      const res = await api.get("/reportes/clientes-inactivos", { params: { dias: diasInactividad } });
      setClientesInactivos(res.data);

      const mensajesIniciales = {};
      res.data.forEach((fila) => {
        mensajesIniciales[fila.id_cliente] = mensajePredeterminadoInactivo(fila);
      });
      setMensajesInactivos(mensajesIniciales);
      await cargarEnviadosHoy("INACTIVIDAD");
    } catch (err) {
      console.error(err);
      setError("No se pudo consultar los clientes inactivos");
    } finally {
      setCargandoInactivos(false);
    }
  };

  const enviarInactivoWhatsApp = (fila) => {
    enviarWhatsApp(fila, mensajesInactivos[fila.id_cliente] ?? mensajePredeterminadoInactivo(fila), "INACTIVIDAD");
  };

  const consultarClientesParaFeriado = async () => {
    try {
      setCargandoFeriado(true);
      setError("");
      const res = await api.get("/clientes/", { params: { estado: "ACTIVO" } });
      const normalizados = res.data.map((c) => ({
        id_cliente: c.id_cliente,
        nombre_cliente: `${c.nombres || ""} ${c.apellidos || ""}`.trim(),
        telefono_cliente: c.telefono,
      }));
      setClientesParaFeriado(normalizados);
      await cargarEnviadosHoy("FERIADO");
    } catch (err) {
      console.error(err);
      setError("No se pudo cargar la lista de clientes activos");
    } finally {
      setCargandoFeriado(false);
    }
  };

  const enviarFeriadoWhatsApp = (fila) => {
    enviarWhatsApp(fila, mensajeFeriado, "FERIADO");
  };

  return (
    <div className="page-container">
      <section className="page-header-pro">
        <div>
          <span className="badge">REPORTES</span>
          <h1>Reportes operativos</h1>
          <p>Ingresos y asistencia consolidados por rango de fechas.</p>
        </div>
      </section>

      <section className="form-card">
        <div className="card-header">
          <h2>Seleccionar rango</h2>
        </div>

        {error && <p className="error-message">{error}</p>}

        <div className="form-grid">
          <div className="form-field">
            <label htmlFor="reporte_desde">Desde</label>
            <input
              id="reporte_desde"
              type="date"
              value={desde}
              onChange={(e) => setDesde(e.target.value)}
            />
          </div>

          <div className="form-field">
            <label htmlFor="reporte_hasta">Hasta</label>
            <input
              id="reporte_hasta"
              type="date"
              value={hasta}
              onChange={(e) => setHasta(e.target.value)}
            />
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargando} onClick={() => generarReporte()}>
            {cargando ? "Generando..." : "Generar reporte"}
          </button>
          <button className="btn-secondary" disabled={cargando} onClick={() => aplicarAtajo("hoy")}>
            Hoy
          </button>
          <button className="btn-secondary" disabled={cargando} onClick={() => aplicarAtajo("semana")}>
            Esta semana
          </button>
          <button className="btn-secondary" disabled={cargando} onClick={() => aplicarAtajo("mes")}>
            Este mes
          </button>
        </div>
      </section>

      <nav className="tabs-nav">
        <button type="button" className={tabActivo === "finanzas" ? "active" : ""} onClick={() => setTabActivo("finanzas")}>
          Resumen y finanzas
        </button>
        <button type="button" className={tabActivo === "whatsapp" ? "active" : ""} onClick={() => setTabActivo("whatsapp")}>
          Mensajería WhatsApp
        </button>
        <button type="button" className={tabActivo === "tesis" ? "active" : ""} onClick={() => setTabActivo("tesis")}>
          Exportaciones de tesis
        </button>
        <button type="button" className={tabActivo === "mantenimiento" ? "active" : ""} onClick={() => setTabActivo("mantenimiento")}>
          Mantenimiento
        </button>
        <button
          type="button"
          className={tabActivo === "facturacion" ? "active" : ""}
          onClick={() => { setTabActivo("facturacion"); cargarComprobantesPendientes(); }}
        >
          Facturación electrónica
        </button>
      </nav>

      <div className={panelClass("finanzas")}>

      {resumenGeneral && resumenGeneral.ingresos && (
        <section className="table-card">
          <div className="table-header">
            <h2>Resumen general del período</h2>
            <div className="header-actions">
              <button className="btn-secondary" onClick={exportarResumenGeneral}>
                Exportar CSV
              </button>
              <button className="btn-primary" disabled={descargandoExcel} onClick={descargarReporteCompletoExcel}>
                {descargandoExcel ? "Generando..." : "Descargar reporte completo (Excel)"}
              </button>
              <button className="btn-primary" disabled={descargandoPostest} onClick={descargarFichasPostestExcel}>
                {descargandoPostest ? "Generando..." : "Descargar fichas del postest (Excel)"}
              </button>
            </div>
          </div>

          <div className="stats-grid">
            <div className="stat-card highlight">
              <span>Ingresos totales</span>
              <strong>S/ {Number(resumenGeneral.ingresos.total).toFixed(2)}</strong>
            </div>
            <div className="stat-card">
              <span>Egresos (compras)</span>
              <strong>S/ {Number(resumenGeneral.egresos.compras_proveedores).toFixed(2)}</strong>
            </div>
            <div className="stat-card">
              <span>Utilidad neta</span>
              <strong className={resumenGeneral.utilidad_neta < 0 ? "stat-danger" : undefined}>
                S/ {Number(resumenGeneral.utilidad_neta).toFixed(2)}
              </strong>
            </div>
            <div className="stat-card">
              <span>Asistencias</span>
              <strong>{resumenGeneral.asistencias_periodo}</strong>
            </div>
            <div className="stat-card">
              <span>Clientes nuevos</span>
              <strong>{resumenGeneral.clientes_nuevos_periodo}</strong>
            </div>
            <div className="stat-card">
              <span>Membresías vencidas</span>
              <strong>{resumenGeneral.membresias_vencidas_periodo}</strong>
            </div>
            <div className="stat-card">
              <span>Stock bajo (hoy)</span>
              <strong className={resumenGeneral.productos_stock_bajo > 0 ? "stat-warning" : undefined}>
                {resumenGeneral.productos_stock_bajo}
              </strong>
            </div>
          </div>

          <p className="item-description">
            Ingresos: S/ {Number(resumenGeneral.ingresos.pagos_membresia).toFixed(2)} por membresías
            {" "}+ S/ {Number(resumenGeneral.ingresos.ventas_productos).toFixed(2)} por ventas de productos.
            El stock bajo es una foto de hoy, no depende del rango de fechas elegido.
          </p>
        </section>
      )}

      {compras && Array.isArray(compras.por_dia) && (
        <section className="table-card">
          <div className="table-header">
            <h2>Compras / Gastos a proveedores</h2>
            <button className="btn-secondary" onClick={exportarCompras}>
              Exportar CSV
            </button>
          </div>

          <p>
            Total del período: <strong>S/ {Number(compras.total).toFixed(2)}</strong>
          </p>

          {compras.por_dia.length === 0 ? (
            <p className="empty-message">No hay compras confirmadas en este rango.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Monto</th>
                </tr>
              </thead>
              <tbody>
                {compras.por_dia.map((fila) => (
                  <tr key={fila.fecha}>
                    <td>{fila.fecha}</td>
                    <td>S/ {Number(fila.monto).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {(compras.por_proveedor || []).length > 0 && (
            <>
              <h3 className="detail-heading">Por proveedor</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Proveedor</th>
                    <th>Monto</th>
                    <th>N° de compras</th>
                  </tr>
                </thead>
                <tbody>
                  {compras.por_proveedor.map((fila) => (
                    <tr key={fila.proveedor}>
                      <td>{fila.proveedor}</td>
                      <td>S/ {Number(fila.monto).toFixed(2)}</td>
                      <td>{fila.cantidad}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </section>
      )}

      <div className="reportes-grid">

      {ingresos && (
        <section className="table-card">
          <div className="table-header">
            <h2>Ingresos por día</h2>
            <button className="btn-secondary" onClick={exportarIngresos}>
              Exportar CSV
            </button>
          </div>

          <p>
            Total de membresías del período: <strong>S/ {Number(ingresos.total).toFixed(2)}</strong>
          </p>

          {ingresos.por_dia.length === 0 ? (
            <p className="empty-message">No hay ingresos registrados en este rango.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Monto</th>
                </tr>
              </thead>
              <tbody>
                {ingresos.por_dia.map((fila) => (
                  <tr key={fila.fecha}>
                    <td>{fila.fecha}</td>
                    <td>S/ {Number(fila.monto).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}

      {asistencias && (
        <section className="table-card">
          <div className="table-header">
            <h2>Asistencias por día</h2>
            <button className="btn-secondary" onClick={exportarAsistencias}>
              Exportar CSV
            </button>
          </div>

          <p>
            Total del período: <strong>{asistencias.total}</strong>
          </p>

          {asistencias.por_dia.length === 0 ? (
            <p className="empty-message">No hay asistencias registradas en este rango.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Cantidad</th>
                </tr>
              </thead>
              <tbody>
                {asistencias.por_dia.map((fila) => (
                  <tr key={fila.fecha}>
                    <td>{fila.fecha}</td>
                    <td>{fila.cantidad}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}

      {productosMasVendidos && (
        <section className="table-card">
          <div className="table-header">
            <h2>Productos más vendidos</h2>
            <button className="btn-secondary" onClick={exportarProductosMasVendidos}>
              Exportar CSV
            </button>
          </div>

          {productosMasVendidos.length === 0 ? (
            <p className="empty-message">No hay ventas de productos registradas en este rango.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Producto</th>
                  <th>Cantidad vendida</th>
                  <th>Ingresos</th>
                </tr>
              </thead>
              <tbody>
                {productosMasVendidos.map((fila) => (
                  <tr key={fila.producto}>
                    <td>{fila.producto}</td>
                    <td>{fila.cantidad_vendida}</td>
                    <td>S/ {Number(fila.ingresos).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}

      {ventasPorMetodo && (
        <section className="table-card">
          <div className="table-header">
            <h2>Ventas por método de pago</h2>
            <button className="btn-secondary" onClick={exportarVentasPorMetodo}>
              Exportar CSV
            </button>
          </div>

          <p>
            Total del período: <strong>S/ {Number(ventasPorMetodo.total || 0).toFixed(2)}</strong>
          </p>

          {(ventasPorMetodo.por_metodo || []).length === 0 ? (
            <p className="empty-message">No hay ventas de productos registradas en este rango.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Método de pago</th>
                  <th>Monto</th>
                  <th>N° de ventas</th>
                </tr>
              </thead>
              <tbody>
                {(ventasPorMetodo.por_metodo || []).map((fila) => (
                  <tr key={fila.metodo_pago}>
                    <td>{fila.metodo_pago}</td>
                    <td>S/ {Number(fila.monto).toFixed(2)}</td>
                    <td>{fila.cantidad}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}

      </div>

      </div>

      <div className={panelClass("whatsapp")}>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Membresías por vencer</h2>
            <p>Consulta a quién le vence pronto la membresía y envíale un recordatorio por WhatsApp.</p>
          </div>
        </div>

        <div className="form-grid">
          <div className="form-field">
            <label htmlFor="dias_vencimiento">Días hacia adelante</label>
            <input
              id="dias_vencimiento"
              type="number"
              min="1"
              value={diasVencimiento}
              onChange={(e) => setDiasVencimiento(Number(e.target.value))}
            />
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargandoVencimiento} onClick={consultarMembresiasPorVencer}>
            {cargandoVencimiento ? "Consultando..." : "Consultar"}
          </button>
        </div>

        {membresiasPorVencer && (
          membresiasPorVencer.length === 0 ? (
            <p className="empty-message">No hay membresías por vencer en ese rango de días.</p>
          ) : (
            <div className="whatsapp-cards">
              {membresiasPorVencer.map((fila) => (
                <article className="card item-card" key={fila.id_cliente_membresia}>
                  <div className="item-card-top">
                    <span className="badge badge-warning">{fila.dias_restantes} día(s)</span>
                    {yaEnviadoHoy("VENCIMIENTO", fila.id_cliente) && (
                      <span className="badge badge-success">✓ Enviado hoy</span>
                    )}
                  </div>
                  <h3>{fila.nombre_cliente || `Cliente #${fila.id_cliente}`}</h3>
                  <p className="item-description">
                    {fila.nombre_membresia || "Membresía"} — vence el {fila.fecha_fin}
                  </p>
                  <p className="item-description">Teléfono: {fila.telefono_cliente || "no registrado"}</p>
                  <div className="form-field">
                    <label htmlFor={`mensaje-${fila.id_cliente_membresia}`}>Mensaje</label>
                    <textarea
                      id={`mensaje-${fila.id_cliente_membresia}`}
                      rows={3}
                      value={mensajes[fila.id_cliente_membresia] ?? mensajePredeterminado(fila)}
                      onChange={(e) =>
                        setMensajes({ ...mensajes, [fila.id_cliente_membresia]: e.target.value })
                      }
                    />
                  </div>
                  <div className="item-actions">
                    <button className="btn-primary" onClick={() => enviarRecordatorioWhatsApp(fila)}>
                      {yaEnviadoHoy("VENCIMIENTO", fila.id_cliente) ? "Reenviar por WhatsApp" : "Enviar recordatorio por WhatsApp"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )
        )}
      </section>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Clientes con saldo pendiente</h2>
            <p>
              Membresías asignadas por el staff donde el cliente pagó solo una parte.
              Revisa quién debe y envíale un recordatorio por WhatsApp.
            </p>
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargandoSaldos} onClick={consultarSaldosPendientes}>
            {cargandoSaldos ? "Consultando..." : "Consultar saldos pendientes"}
          </button>
          {saldosPendientes && saldosPendientes.length > 0 && (
            <button className="btn-secondary" onClick={exportarSaldosPendientes}>
              Exportar CSV
            </button>
          )}
        </div>

        {saldosPendientes && (
          saldosPendientes.length === 0 ? (
            <p className="empty-message">No hay clientes con saldo pendiente.</p>
          ) : (
            <>
              <p>
                Total adeudado:{" "}
                <strong>
                  S/ {saldosPendientes.reduce((t, f) => t + Number(f.saldo_pendiente), 0).toFixed(2)}
                </strong>
              </p>
              <div className="whatsapp-cards">
                {saldosPendientes.map((fila) => (
                  <article className="card item-card" key={fila.id_cliente_membresia}>
                    <div className="item-card-top">
                      <span className="badge badge-warning">
                        Falta S/ {Number(fila.saldo_pendiente).toFixed(2)}
                      </span>
                      {yaEnviadoHoy("SALDO_PENDIENTE", fila.id_cliente) && (
                        <span className="badge badge-success">✓ Enviado hoy</span>
                      )}
                    </div>
                    <h3>{fila.nombre_cliente || `Cliente #${fila.id_cliente}`}</h3>
                    <p className="item-description">
                      {fila.nombre_membresia || "Membresía"} — pagó S/ {Number(fila.monto_pagado).toFixed(2)}{" "}
                      de S/ {Number(fila.precio_asignado || 0).toFixed(2)}
                    </p>
                    <p className="item-description">Teléfono: {fila.telefono_cliente || "no registrado"}</p>
                    <div className="form-field">
                      <label htmlFor={`mensaje-saldo-${fila.id_cliente_membresia}`}>Mensaje</label>
                      <textarea
                        id={`mensaje-saldo-${fila.id_cliente_membresia}`}
                        rows={3}
                        value={mensajesSaldo[fila.id_cliente_membresia] ?? mensajePredeterminadoSaldo(fila)}
                        onChange={(e) =>
                          setMensajesSaldo({ ...mensajesSaldo, [fila.id_cliente_membresia]: e.target.value })
                        }
                      />
                    </div>
                    <div className="item-actions">
                      <button className="btn-primary" onClick={() => enviarRecordatorioSaldoWhatsApp(fila)}>
                        {yaEnviadoHoy("SALDO_PENDIENTE", fila.id_cliente) ? "Reenviar por WhatsApp" : "Enviar recordatorio por WhatsApp"}
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            </>
          )
        )}
      </section>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Cumpleaños de hoy</h2>
            <p>Clientes que cumplen años hoy -- salúdalos por WhatsApp.</p>
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargandoCumpleanos} onClick={consultarCumpleanosHoy}>
            {cargandoCumpleanos ? "Consultando..." : "Consultar cumpleaños"}
          </button>
        </div>

        {cumpleanosHoy && (
          cumpleanosHoy.length === 0 ? (
            <p className="empty-message">Nadie cumple años hoy.</p>
          ) : (
            <div className="whatsapp-cards">
              {cumpleanosHoy.map((fila) => (
                <article className="card item-card" key={fila.id_cliente}>
                  <div className="item-card-top">
                    <span className="badge">🎂 Hoy</span>
                    {yaEnviadoHoy("CUMPLEANOS", fila.id_cliente) && (
                      <span className="badge badge-success">✓ Enviado hoy</span>
                    )}
                  </div>
                  <h3>{fila.nombre_cliente}</h3>
                  <p className="item-description">Teléfono: {fila.telefono_cliente || "no registrado"}</p>
                  <div className="form-field">
                    <label htmlFor={`mensaje-cumple-${fila.id_cliente}`}>Mensaje</label>
                    <textarea
                      id={`mensaje-cumple-${fila.id_cliente}`}
                      rows={3}
                      value={mensajesCumpleanos[fila.id_cliente] ?? mensajePredeterminadoCumpleanos(fila)}
                      onChange={(e) =>
                        setMensajesCumpleanos({ ...mensajesCumpleanos, [fila.id_cliente]: e.target.value })
                      }
                    />
                  </div>
                  <div className="item-actions">
                    <button className="btn-primary" onClick={() => enviarCumpleanosWhatsApp(fila)}>
                      {yaEnviadoHoy("CUMPLEANOS", fila.id_cliente) ? "Reenviar por WhatsApp" : "Enviar saludo por WhatsApp"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )
        )}
      </section>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Bienvenida a socios nuevos</h2>
            <p>Clientes registrados en los últimos días -- dales la bienvenida por WhatsApp.</p>
          </div>
        </div>

        <div className="form-grid">
          <div className="form-field">
            <label htmlFor="dias_socios">Días hacia atrás</label>
            <input
              id="dias_socios"
              type="number"
              min="1"
              value={diasSocios}
              onChange={(e) => setDiasSocios(Number(e.target.value))}
            />
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargandoSocios} onClick={consultarSociosNuevos}>
            {cargandoSocios ? "Consultando..." : "Consultar socios nuevos"}
          </button>
        </div>

        {sociosNuevos && (
          sociosNuevos.length === 0 ? (
            <p className="empty-message">No hay socios nuevos en ese rango de días.</p>
          ) : (
            <div className="whatsapp-cards">
              {sociosNuevos.map((fila) => (
                <article className="card item-card" key={fila.id_cliente}>
                  <div className="item-card-top">
                    <span className="badge">Nuevo socio</span>
                    {yaEnviadoHoy("BIENVENIDA", fila.id_cliente) && (
                      <span className="badge badge-success">✓ Enviado hoy</span>
                    )}
                  </div>
                  <h3>{fila.nombre_cliente}</h3>
                  <p className="item-description">Teléfono: {fila.telefono_cliente || "no registrado"}</p>
                  <div className="form-field">
                    <label htmlFor={`mensaje-bienvenida-${fila.id_cliente}`}>Mensaje</label>
                    <textarea
                      id={`mensaje-bienvenida-${fila.id_cliente}`}
                      rows={3}
                      value={mensajesBienvenida[fila.id_cliente] ?? mensajePredeterminadoBienvenida(fila)}
                      onChange={(e) =>
                        setMensajesBienvenida({ ...mensajesBienvenida, [fila.id_cliente]: e.target.value })
                      }
                    />
                  </div>
                  <div className="item-actions">
                    <button className="btn-primary" onClick={() => enviarBienvenidaWhatsApp(fila)}>
                      {yaEnviadoHoy("BIENVENIDA", fila.id_cliente) ? "Reenviar por WhatsApp" : "Enviar bienvenida por WhatsApp"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )
        )}
      </section>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Clientes inactivos</h2>
            <p>Clientes activos que no asisten hace un tiempo -- recupéralos con un mensaje.</p>
          </div>
        </div>

        <div className="form-grid">
          <div className="form-field">
            <label htmlFor="dias_inactividad">Días sin asistir</label>
            <input
              id="dias_inactividad"
              type="number"
              min="1"
              value={diasInactividad}
              onChange={(e) => setDiasInactividad(Number(e.target.value))}
            />
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargandoInactivos} onClick={consultarClientesInactivos}>
            {cargandoInactivos ? "Consultando..." : "Consultar inactivos"}
          </button>
        </div>

        {clientesInactivos && (
          clientesInactivos.length === 0 ? (
            <p className="empty-message">No hay clientes inactivos en ese rango de días.</p>
          ) : (
            <div className="whatsapp-cards">
              {clientesInactivos.map((fila) => (
                <article className="card item-card" key={fila.id_cliente}>
                  <div className="item-card-top">
                    <span className="badge badge-warning">
                      {fila.ultima_asistencia ? `Última vez: ${fila.ultima_asistencia}` : "Nunca asistió"}
                    </span>
                    {yaEnviadoHoy("INACTIVIDAD", fila.id_cliente) && (
                      <span className="badge badge-success">✓ Enviado hoy</span>
                    )}
                  </div>
                  <h3>{fila.nombre_cliente}</h3>
                  <p className="item-description">Teléfono: {fila.telefono_cliente || "no registrado"}</p>
                  <div className="form-field">
                    <label htmlFor={`mensaje-inactivo-${fila.id_cliente}`}>Mensaje</label>
                    <textarea
                      id={`mensaje-inactivo-${fila.id_cliente}`}
                      rows={3}
                      value={mensajesInactivos[fila.id_cliente] ?? mensajePredeterminadoInactivo(fila)}
                      onChange={(e) =>
                        setMensajesInactivos({ ...mensajesInactivos, [fila.id_cliente]: e.target.value })
                      }
                    />
                  </div>
                  <div className="item-actions">
                    <button className="btn-primary" onClick={() => enviarInactivoWhatsApp(fila)}>
                      {yaEnviadoHoy("INACTIVIDAD", fila.id_cliente) ? "Reenviar por WhatsApp" : "Enviar mensaje por WhatsApp"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )
        )}
      </section>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Feriados y comunicados (a todos los clientes activos)</h2>
            <p>
              Escribe un mensaje y envíaselo uno por uno a todos los clientes activos --
              los que ya se marcan "Enviado hoy" no se te van a pasar dos veces.
            </p>
          </div>
        </div>

        <div className="form-field field-large">
          <label htmlFor="mensaje_feriado">Mensaje para todos</label>
          <textarea
            id="mensaje_feriado"
            rows={3}
            value={mensajeFeriado}
            onChange={(e) => setMensajeFeriado(e.target.value)}
          />
        </div>

        <div className="form-actions">
          <button className="btn-primary" disabled={cargandoFeriado} onClick={consultarClientesParaFeriado}>
            {cargandoFeriado ? "Cargando..." : "Cargar clientes activos"}
          </button>
        </div>

        {clientesParaFeriado && (
          clientesParaFeriado.length === 0 ? (
            <p className="empty-message">No hay clientes activos.</p>
          ) : (
            <div className="whatsapp-cards">
              {clientesParaFeriado.map((fila) => (
                <article className="card item-card" key={fila.id_cliente}>
                  <div className="item-card-top">
                    {yaEnviadoHoy("FERIADO", fila.id_cliente) && (
                      <span className="badge badge-success">✓ Enviado hoy</span>
                    )}
                  </div>
                  <h3>{fila.nombre_cliente}</h3>
                  <p className="item-description">Teléfono: {fila.telefono_cliente || "no registrado"}</p>
                  <div className="item-actions">
                    <button className="btn-primary" onClick={() => enviarFeriadoWhatsApp(fila)}>
                      {yaEnviadoHoy("FERIADO", fila.id_cliente) ? "Reenviar por WhatsApp" : "Enviar por WhatsApp"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )
        )}
      </section>

      </div>

      <div className={panelClass("tesis")}>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Exportaciones para tesis</h2>
            <p>Clientes anonimizados (código C-00X), sin nombres ni DNI.</p>
          </div>
        </div>

        <div className="form-actions">
          <button className="btn-secondary" disabled={exportandoTesis === "F-04"} onClick={exportarF04Tiempos}>
            {exportandoTesis === "F-04" ? "Exportando..." : "F-04: tiempo de respuesta"}
          </button>
          <button className="btn-secondary" disabled={exportandoTesis === "F-05"} onClick={exportarF05Registros}>
            {exportandoTesis === "F-05" ? "Exportando..." : "F-05: registros recientes"}
          </button>
          <button className="btn-secondary" disabled={exportandoTesis === "F-07"} onClick={exportarF07Kcal}>
            {exportandoTesis === "F-07" ? "Exportando..." : "F-07: kcal plan vs. objetivo"}
          </button>
          <button className="btn-secondary" disabled={exportandoTesis === "F-08"} onClick={exportarF08Decisiones}>
            {exportandoTesis === "F-08" ? "Exportando..." : "F-08: decisiones de revisión"}
          </button>
          <button className="btn-secondary" disabled={exportandoTesis === "F-09"} onClick={exportarF09Restricciones}>
            {exportandoTesis === "F-09" ? "Exportando..." : "F-09: verificación de restricciones"}
          </button>
          <button className="btn-secondary" disabled={exportandoTesis === "F-12"} onClick={exportarF12Duplicidad}>
            {exportandoTesis === "F-12" ? "Exportando..." : "F-12: duplicidad de registros"}
          </button>
          <button className="btn-secondary" disabled={exportandoTesis === "F-15"} onClick={exportarF15Progreso}>
            {exportandoTesis === "F-15" ? "Exportando..." : "F-15: seguimiento de progreso"}
          </button>
        </div>
      </section>

      </div>

      <div className={panelClass("mantenimiento")}>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Mantenimiento: limpiar tiempos de respuesta (F-04)</h2>
            <p>
              Es el registro que más rápido crece de todo el sistema (una fila por cada
              petición al backend). Úsalo solo cuando ya no necesites los datos anteriores
              a una fecha -- normalmente, después de haber hecho la medición para la tesis.
              Esto elimina los registros para siempre, no los desactiva.
            </p>
          </div>
        </div>

        <div className="form-actions">
          <div className="form-field">
            <label htmlFor="corte-tiempos">Eliminar registros anteriores a</label>
            <input
              id="corte-tiempos"
              type="date"
              value={corteTiempos}
              onChange={(e) => setCorteTiempos(e.target.value)}
            />
          </div>

          <button className="btn-danger" disabled={limpiandoTiempos} onClick={limpiarTiemposRespuesta}>
            {limpiandoTiempos ? "Eliminando..." : "Eliminar registros antiguos"}
          </button>
        </div>

        {resultadoLimpieza && <p className="empty-message">{resultadoLimpieza}</p>}
      </section>

      </div>

      <div className={panelClass("facturacion")}>

      <section className="table-card">
        <div className="card-header">
          <div>
            <h2>Boletas electrónicas pendientes o rechazadas</h2>
            <p>
              Cada venta de mostrador/tienda y cada pago de membresía confirmado intenta
              declararse como Boleta electrónica ante SUNAT en el momento. Si SUNAT no
              respondió a tiempo o la rechazó, queda listada aquí para reintentar a mano
              -- el sistema no tiene todavía un reintento automático (ver Pendientes.md, P-25).
            </p>
          </div>
          <button className="btn-secondary" disabled={cargandoComprobantes} onClick={cargarComprobantesPendientes}>
            {cargandoComprobantes ? "Cargando..." : "Actualizar lista"}
          </button>
        </div>

        {comprobantesPendientes === null ? (
          <p className="empty-message">Pulsa "Actualizar lista" para cargar los comprobantes pendientes.</p>
        ) : comprobantesPendientes.length === 0 ? (
          <p className="empty-message">No hay comprobantes pendientes ni rechazados.</p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Comprobante</th>
                  <th>Tipo</th>
                  <th>Operación</th>
                  <th>Estado</th>
                  <th>Mensaje de SUNAT</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {comprobantesPendientes.map((c) => (
                  <tr key={c.id_comprobante}>
                    <td>{c.serie}-{String(c.correlativo).padStart(8, "0")}</td>
                    <td>{c.tipo_documento === "NOTA_CREDITO" ? "Nota de Crédito" : "Boleta"}</td>
                    <td>
                      {c.tipo_operacion === "VENTA" ? `Venta #${c.id_venta}` : `Pago #${c.id_pago}`}
                    </td>
                    <td>
                      <span className={c.estado === "RECHAZADO" ? "badge badge-danger" : "badge badge-warning"}>
                        {c.estado}
                      </span>
                    </td>
                    <td>{c.mensaje_sunat || "—"}</td>
                    <td>
                      <button
                        className="btn-primary"
                        disabled={reintentandoId === c.id_comprobante}
                        onClick={() => reintentarComprobante(c.id_comprobante)}
                      >
                        {reintentandoId === c.id_comprobante ? "Reintentando..." : "Reintentar"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      </div>

      <ConfirmModal pregunta={pregunta} onResponder={responderConfirmacion} />
    </div>
  );
}

export default Reportes;
