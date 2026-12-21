import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/api";
import Navbar from "../components/Navbar";
import { descargarBlob } from "../utils/descargarArchivo";

const CART_KEY = "carrito_tienda";

function Tienda() {
  const navigate = useNavigate();
  const token = localStorage.getItem("token");
  const isLoggedIn = !!token;

  const [productos, setProductos] = useState([]);
  const [pedidos, setPedidos] = useState([]);
  const [carrito, setCarrito] = useState(() => {
    try { return JSON.parse(localStorage.getItem(CART_KEY)) || []; }
    catch { return []; }
  });
  const [busqueda, setBusqueda] = useState("");
  const [error, setError] = useState("");
  const [tab, setTab] = useState("tienda");
  const [observaciones, setObservaciones] = useState("");
  const [procesando, setProcesando] = useState(false);
  const [mostrandoQrPara, setMostrandoQrPara] = useState(null);

  useEffect(() => {
    localStorage.setItem(CART_KEY, JSON.stringify(carrito));
  }, [carrito]);

  const descargarBoleta = async (id) => {
    try {
      const res = await api.get(`/ventas/${id}/boleta`, { responseType: "blob" });
      descargarBlob(res.data, `boleta-venta-${id}.pdf`);
    } catch {
      setError("No se pudo descargar la boleta");
    }
  };

  const cargar = useCallback(async () => {
    try {
      setError("");
      const resProd = await api.get("/productos/disponibles");
      setProductos(resProd.data);
      if (isLoggedIn) {
        try {
          const resPed = await api.get("/ventas/mis-pedidos");
          setPedidos(resPed.data);
        } catch { setPedidos([]); }
      }
    } catch {
      setError("Error al cargar productos");
    }
  }, [isLoggedIn]);

  useEffect(() => { cargar(); }, [cargar]);

  const agregarAlCarrito = (producto) => {
    if (!isLoggedIn) { navigate("/login"); return; }
    if ((producto.stock_actual || 0) <= 0) { setError("Producto sin stock"); return; }
    setCarrito((prev) => {
      const existente = prev.find((c) => c.id_producto === producto.id_producto);
      if (existente) {
        if (existente.cantidad >= producto.stock_actual) {
          setError(`Stock insuficiente: ${producto.nombre} (disponible: ${producto.stock_actual})`);
          return prev;
        }
        return prev.map((c) =>
          c.id_producto === producto.id_producto ? { ...c, cantidad: c.cantidad + 1 } : c
        );
      }
      return [...prev, {
        id_producto: producto.id_producto, nombre: producto.nombre,
        precio_venta: producto.precio_venta, stock_actual: producto.stock_actual,
        unidad_medida: producto.unidad_medida, nombre_categoria: producto.nombre_categoria, cantidad: 1,
      }];
    });
    setError("");
  };

  const actualizarCantidad = (id_producto, nuevaCantidad) => {
    const cantidad = Math.max(1, Number(nuevaCantidad) || 1);
    setCarrito((prev) => prev.map((c) => {
      if (c.id_producto !== id_producto) return c;
      if (cantidad > c.stock_actual) { setError(`Stock insuficiente: ${c.nombre}`); return c; }
      return { ...c, cantidad };
    }));
  };

  const eliminarDelCarrito = (id_producto) => {
    setCarrito((prev) => prev.filter((c) => c.id_producto !== id_producto));
  };

  const subtotal = carrito.reduce((sum, c) => sum + c.cantidad * c.precio_venta, 0);
  const total = Math.max(0, subtotal);

  const checkout = async () => {
    if (!isLoggedIn) { navigate("/login"); return; }
    if (carrito.length === 0) { setError("El carrito está vacío"); return; }
    try {
      setProcesando(true); setError("");
      await api.post("/ventas/solicitar", {
        // Único método de pago: Yape por QR -- el cliente paga y el pago se
        // confirma en el gimnasio (ver "Pago con Yape" en la pestaña Mis
        // pedidos), sin ninguna pasarela de por medio.
        metodo_pago: "YAPE", descuento: 0,
        observaciones: observaciones || null,
        detalles: carrito.map((c) => ({ id_producto: c.id_producto, cantidad: c.cantidad })),
      });
      setCarrito([]); setObservaciones(""); setTab("pedidos"); await cargar();
    } catch (err) {
      setError(err.response?.data?.detail || "Error al realizar el pedido");
    } finally { setProcesando(false); }
  };

  const filtrados = productos.filter((p) => {
    const t = busqueda.toLowerCase();
    return String(p.nombre || "").toLowerCase().includes(t) ||
      String(p.nombre_categoria || "").toLowerCase().includes(t);
  });

  const badgeColor = (estado) => {
    if (estado === "ENTREGADA") return "badge badge-success";
    if (estado === "CONFIRMADA") return "badge badge-warning";
    if (estado === "ANULADA") return "badge badge-danger";
    return "badge";
  };

  const totalCarrito = carrito.reduce((s, c) => s + c.cantidad, 0);

  return (
    <div className="public-page">
      <Navbar cartCount={totalCarrito} onCartClick={() => setTab("carrito")} />

      <section className="public-section public-content" id="tienda">
        <div className="section-title centered">
          <span className="badge">Tienda</span>
          <h2>Productos y suplementos</h2>
        </div>

        <div className="tienda-search-wrap">
          <input
            className="search-input full"
            placeholder="Buscar producto..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
          />
        </div>

        {error && <p className="error-message centered">{error}</p>}

        {isLoggedIn && (
          <div className="tienda-tabs">
            <button className={tab === "tienda" ? "btn-primary" : "btn-secondary"} onClick={() => setTab("tienda")}>Tienda</button>
            <button className={tab === "carrito" ? "btn-primary" : "btn-secondary"} onClick={() => setTab("carrito")}>Carrito ({totalCarrito})</button>
            <button className={tab === "pedidos" ? "btn-primary" : "btn-secondary"} onClick={() => setTab("pedidos")}>Mis pedidos ({pedidos.length})</button>
          </div>
        )}

        {!isLoggedIn && (
          <p className="tienda-guest-notice">
            <button type="button" className="link-button" onClick={() => navigate("/login")}>Inicia sesión</button>
            {" "}o{" "}
            <button type="button" className="link-button" onClick={() => navigate("/registro")}>crea una cuenta</button>
            {" "}para agregar productos al carrito.
          </p>
        )}

        {/* TAB: TIENDA */}
        {tab === "tienda" && (
          <div className="cards-grid">
            {filtrados.length === 0 ? (
              <p className="empty-message">No hay productos disponibles.</p>
            ) : (
              filtrados.map((p) => (
                <div key={p.id_producto} className="card item-card product-card">
                  <div className="product-image">
                    {p.imagen_url ? (
                      <img src={p.imagen_url} alt={p.nombre} />
                    ) : (
                      <div className="product-image-placeholder">
                        <span>{p.nombre.charAt(0)}</span>
                      </div>
                    )}
                  </div>
                  <div className="product-info">
                    <div className="item-card-top">
                      <span className="badge">{p.nombre_categoria || "PRODUCTO"}</span>
                      <span className="badge badge-success">S/ {Number(p.precio_venta).toFixed(2)}</span>
                    </div>
                    <h3>{p.nombre}</h3>
                    {p.descripcion && <p className="item-description">{p.descripcion}</p>}
                    <button
                      className="btn-primary"
                      disabled={(p.stock_actual || 0) <= 0}
                      onClick={() => agregarAlCarrito(p)}
                    >
                      {(p.stock_actual || 0) <= 0 ? "Sin stock" : isLoggedIn ? "+ Agregar" : "Inicia sesión o regístrate"}
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* TAB: CARRITO */}
        {isLoggedIn && tab === "carrito" && (
          <div className="tienda-narrow">
            {carrito.length === 0 ? (
              <p className="empty-message">Tu carrito está vacío.</p>
            ) : (
              <>
                {carrito.map((c) => (
                  <div key={c.id_producto} className="card item-card cart-item">
                    <div className="cart-item-info">
                      <h3>{c.nombre}</h3>
                      <p className="item-description">S/ {c.precio_venta.toFixed(2)} c/u</p>
                    </div>
                    <div className="cart-item-controls">
                      <input
                        type="number" min="1" max={c.stock_actual} value={c.cantidad}
                        onChange={(e) => actualizarCantidad(c.id_producto, e.target.value)}
                        className="cart-qty-input"
                      />
                      <strong className="cart-item-subtotal">S/ {(c.cantidad * c.precio_venta).toFixed(2)}</strong>
                      <button className="btn-danger cart-item-remove" onClick={() => eliminarDelCarrito(c.id_producto)}>X</button>
                    </div>
                  </div>
                ))}

                <div className="card cart-summary">
                  <div className="form-grid">
                    <div className="form-field">
                      <label>Método de pago</label>
                      {/* Único método: Yape por QR, pagado y confirmado en el
                          gimnasio -- no se usa ninguna pasarela de pago. */}
                      <p className="payment-method-value">Yape (QR)</p>
                    </div>
                    <div className="form-field field-large">
                      <label>Observaciones</label>
                      <input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} placeholder="Nota opcional" />
                    </div>
                  </div>
                  <div className="cart-totals">
                    <p>Subtotal: <strong>S/ {subtotal.toFixed(2)}</strong></p>
                    <p><strong>Total: S/ {total.toFixed(2)}</strong></p>
                  </div>
                  <p className="pickup-notice">
                    📍 Todas las compras se recogen en el gimnasio — no hacemos delivery.
                  </p>
                  <div className="form-actions">
                    <button className="btn-secondary" onClick={() => setCarrito([])}>Vaciar</button>
                    <button className="btn-primary" disabled={procesando} onClick={checkout}>
                      {procesando ? "Procesando..." : "Confirmar pedido"}
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* TAB: PEDIDOS */}
        {isLoggedIn && tab === "pedidos" && (
          <div className="tienda-narrow">
            {pedidos.length === 0 ? (
              <p className="empty-message">No tienes pedidos registrados.</p>
            ) : (
              <div className="cards-grid orders-list">
                {pedidos.map((v) => (
                  <div key={v.id_venta} className="card item-card order-card">
                    <div className="item-card-top">
                      <span className={badgeColor(v.estado)}>{v.estado}</span>
                      <span className="badge">#{v.id_venta}</span>
                    </div>
                    <div className="mini-stats-grid order-stats">
                      <div><strong>S/ {v.total?.toFixed(2)}</strong><span>Total</span></div>
                      <div><strong>{v.metodo_pago}</strong><span>Método</span></div>
                      <div><strong>{v.detalles?.length || 0}</strong><span>Productos</span></div>
                    </div>
                    <p className="item-description">{new Date(v.fecha_venta).toLocaleString()}</p>
                    {v.detalles && v.detalles.length > 0 && (
                      <div className="order-details">
                        {v.detalles.map((d) => (
                          <p key={d.id_detalle_venta} className="item-description">
                            {d.nombre_producto} x{d.cantidad} — S/ {d.subtotal?.toFixed(2)}
                          </p>
                        ))}
                      </div>
                    )}
                    {v.estado === "PENDIENTE" && (
                      <>
                        <button
                          className="btn-primary order-pay-btn"
                          onClick={() =>
                            setMostrandoQrPara(mostrandoQrPara === v.id_venta ? null : v.id_venta)
                          }
                        >
                          {mostrandoQrPara === v.id_venta ? "Ocultar QR" : "Pagar con Yape"}
                        </button>
                        {mostrandoQrPara === v.id_venta && (
                          <div className="order-qr">
                            <img
                              src="/yape-qr.png"
                              alt="Código QR para pagar con Yape"
                            />
                            <p className="item-description">
                              Escanea con Yape y paga <strong>S/ {v.total?.toFixed(2)}</strong>. Pasa a
                              recogerlo al gimnasio -- ahí se confirma tu pago.
                            </p>
                          </div>
                        )}
                      </>
                    )}
                    {v.estado === "CONFIRMADA" && (
                      <p className="success-message order-status-message">
                        ✔ Pago confirmado. Recógelo en el gimnasio — no hacemos delivery.
                      </p>
                    )}
                    {v.estado === "ENTREGADA" && (
                      <p className="success-message order-status-message">
                        ✔ Entregado. ¡Gracias por tu compra!
                      </p>
                    )}
                    {(v.estado === "CONFIRMADA" || v.estado === "ENTREGADA") && (
                      <button className="btn-secondary order-pay-btn" onClick={() => descargarBoleta(v.id_venta)}>
                        Descargar boleta
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      <footer className="public-footer">
        <h3>Gleyfor<span>Gym</span></h3>
        <p>© 2026 Todos los derechos reservados</p>
      </footer>
    </div>
  );
}

export default Tienda;
