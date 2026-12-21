import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import Pagos from "./Pagos";
import api from "../api/api";

vi.mock("../api/api", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("../utils/descargarArchivo", () => ({
  descargarBlob: vi.fn(),
}));

const mockPagos = [
  {
    id_pago: 1,
    id_cliente: 1,
    id_cliente_membresia: 10,
    monto: 100,
    metodo_pago: "EFECTIVO",
    fecha_pago: "2026-06-01",
    estado: "PAGADO",
  },
];

const mockClientes = [
  { id_cliente: 1, nombres: "Juan", apellidos: "Perez", estado: "ACTIVO" },
];

const mockAsignaciones = [
  {
    id_cliente_membresia: 10,
    id_cliente: 1,
    estado: "ACTIVA",
    nombre_membresia: "Plan Oro",
    fecha_fin: "2026-12-01",
  },
];

describe("Pagos Page Component", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      if (url.includes("/comprobante-electronico")) return Promise.reject({ response: { status: 404 } });
      return Promise.resolve({ data: mockPagos });
    });
  });

  it("renders headers, payment form and payments list", async () => {
    render(<Pagos />);
    expect(screen.getByText("Gestión de pagos")).toBeDefined();
    expect(screen.getByText("Lista de pagos")).toBeDefined();
    await waitFor(() => {
      expect(screen.getAllByText("Juan Perez").length).toBeGreaterThan(0);
    });
  });

  it("shows a dash when a payment has no electronic receipt declared yet", async () => {
    render(<Pagos />);
    await waitFor(() => expect(screen.getAllByText("Juan Perez").length).toBeGreaterThan(0));
    expect(screen.getByText("—")).toBeDefined();
  });

  it("shows the electronic receipt status for a paid payment", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      if (url.includes("/comprobante-electronico")) {
        return Promise.resolve({ data: { id_comprobante: 1, estado: "RECHAZADO", mensaje_sunat: "Error" } });
      }
      return Promise.resolve({ data: mockPagos });
    });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Rechazado")).toBeDefined();
    });
  });

  it("downloads the credit note for a payment whose receipt was credited", async () => {
    const { descargarBlob } = await import("../utils/descargarArchivo");
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      if (url.includes("/comprobante-electronico")) {
        return Promise.resolve({ data: { id_comprobante: 2, tipo_documento: "NOTA_CREDITO", estado: "ACEPTADO" } });
      }
      if (url === "/pagos/1/nota-credito") return Promise.resolve({ data: new Blob() });
      return Promise.resolve({ data: mockPagos });
    });

    render(<Pagos />);

    await waitFor(() => expect(screen.getByText("Nota de crédito")).toBeDefined());
    fireEvent.click(screen.getByText("Nota de crédito"));

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/pagos/1/nota-credito", { responseType: "blob" });
      expect(descargarBlob).toHaveBeenCalledWith(expect.anything(), "nota-credito-pago-1.pdf");
    });
  });

  it("does not show the credit note button when the receipt is still accepted", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      if (url.includes("/comprobante-electronico")) {
        return Promise.resolve({ data: { id_comprobante: 1, estado: "ACEPTADO" } });
      }
      return Promise.resolve({ data: mockPagos });
    });

    render(<Pagos />);

    await waitFor(() => expect(screen.getAllByText("Juan Perez").length).toBeGreaterThan(0));
    expect(screen.queryByText("Nota de crédito")).toBeNull();
  });

  it("shows the plan name in the Membresía dropdown, not just its internal id", async () => {
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByRole("option", { name: "Juan Perez" })).toBeDefined();
    });
    fireEvent.change(screen.getByLabelText("Cliente"), { target: { value: "1" } });

    await waitFor(() => {
      expect(
        screen.getByRole("option", {
          name: "Plan Oro (ACTIVA, vence 1/12/2026) — pagado completo",
        })
      ).toBeDefined();
    });
    expect(screen.queryByText("#10")).toBeNull();
  });

  it("shows the pending balance in the Membresía option and auto-fills Monto with it", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) {
        return Promise.resolve({
          data: [{ ...mockAsignaciones[0], saldo_pendiente: 40 }],
        });
      }
      return Promise.resolve({ data: mockPagos });
    });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByRole("option", { name: "Juan Perez" })).toBeDefined();
    });
    fireEvent.change(screen.getByLabelText("Cliente"), { target: { value: "1" } });

    await waitFor(() => {
      expect(
        screen.getByRole("option", {
          name: "Plan Oro (ACTIVA, vence 1/12/2026) — falta S/ 40.00",
        })
      ).toBeDefined();
    });

    fireEvent.change(screen.getByLabelText("Membresía"), { target: { value: "10" } });

    await waitFor(() => {
      expect(screen.getByLabelText("Monto (S/)").value).toBe("40");
    });
  });

  it("does not overwrite a manually entered Monto when selecting a membership with a pending balance", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) {
        return Promise.resolve({
          data: [{ ...mockAsignaciones[0], saldo_pendiente: 40 }],
        });
      }
      return Promise.resolve({ data: mockPagos });
    });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByRole("option", { name: "Juan Perez" })).toBeDefined();
    });
    fireEvent.change(screen.getByLabelText("Cliente"), { target: { value: "1" } });
    fireEvent.change(screen.getByLabelText("Monto (S/)"), { target: { value: "999" } });

    await waitFor(() => {
      expect(
        screen.getByRole("option", { name: /falta S\/ 40\.00/ })
      ).toBeDefined();
    });

    fireEvent.change(screen.getByLabelText("Membresía"), { target: { value: "10" } });

    expect(screen.getByLabelText("Monto (S/)").value).toBe("999");
  });

  it("fails validation if form fields are missing or invalid", async () => {
    render(<Pagos />);

    // Espera a que carguen los clientes/membresías antes de interactuar con
    // los selects: si no, la opción "1" todavía no existe en el DOM y el
    // fireEvent.change de más abajo se pierde (carrera intermitente en CI).
    await waitFor(() => {
      expect(screen.getByRole("option", { name: "Juan Perez" })).toBeDefined();
    });

    // 1. Missing client
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => {
      expect(screen.getByText("Seleccione un cliente")).toBeDefined();
    });

    // Select client
    fireEvent.change(screen.getByLabelText("Cliente"), { target: { value: "1" } });

    // 1b. Missing membership
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => {
      expect(screen.getByText("Seleccione la membresía asociada a este pago")).toBeDefined();
    });

    fireEvent.change(screen.getByLabelText("Membresía"), { target: { value: "10" } });

    // 2. Monto zero or negative
    fireEvent.change(screen.getByLabelText("Monto (S/)"), { target: { value: "0" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => {
      expect(screen.getByText("El monto debe ser mayor a 0")).toBeDefined();
    });

    // Set monto
    fireEvent.change(screen.getByLabelText("Monto (S/)"), { target: { value: "120" } });

    // 3. Missing metodo_pago
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => {
      expect(screen.getByText("Seleccione un método de pago")).toBeDefined();
    });
  });

  it("submits the form successfully to create a new payment", async () => {
    api.post.mockResolvedValue({ data: {} });
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByRole("option", { name: "Juan Perez" })).toBeDefined();
    });

    const fechaPagoInput = screen.getByLabelText("Fecha de pago");
    fireEvent.change(screen.getByLabelText("Cliente"), { target: { value: "1" } });
    fireEvent.change(screen.getByLabelText("Membresía"), { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Monto (S/)"), { target: { value: "120" } });
    fireEvent.change(screen.getByLabelText("Método de pago"), { target: { value: "YAPE" } });
    fireEvent.change(fechaPagoInput, { target: { value: "2026-06-02" } });
    // Evita una condición de carrera: sin esto, el clic puede dispararse
    // antes de que React procese estos cambios (mismo fix que en
    // Nutricion.test.jsx/Rutinas.test.jsx, que sí llegó a fallar en CI).
    await waitFor(() => expect(fechaPagoInput.value).toBe("2026-06-02"));

    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/pagos/", {
        id_cliente: 1,
        id_cliente_membresia: 10,
        monto: 120,
        metodo_pago: "YAPE",
        fecha_pago: "2026-06-02",
        estado: "PAGADO",
        observacion: null,
      });
    });
  });

  it("enters edit mode and updates payment via PUT", async () => {
    api.put.mockResolvedValue({ data: {} });
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Editar")).toBeDefined();
    });

    // Click Edit button on the first payment row
    fireEvent.click(screen.getByText("Editar"));

    // Form title should change to "Editar pago"
    expect(screen.getByRole("heading", { name: "Editar pago" })).toBeDefined();

    // Change amount
    const montoInput = screen.getByLabelText("Monto (S/)");
    fireEvent.change(montoInput, { target: { value: "180" } });
    await waitFor(() => expect(montoInput.value).toBe("180"));

    // Submit form (button is now "Actualizar")
    fireEvent.click(screen.getByRole("button", { name: "Actualizar" }));

    await waitFor(() => {
      expect(api.put).toHaveBeenCalledWith("/pagos/1", {
        id_cliente_membresia: 10,
        monto: 180,
        metodo_pago: "EFECTIVO",
        fecha_pago: "2026-06-01",
        estado: "PAGADO",
        observacion: null,
      });
    });
  });

  it("anulates a payment with confirmation", async () => {
    api.delete.mockResolvedValue({ data: {} });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Anular")).toBeDefined();
    });

    fireEvent.click(screen.getByText("Anular"));

    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByText("Confirmar"));

    await waitFor(() => {
      expect(api.delete).toHaveBeenCalledWith("/pagos/1");
    });
  });

  it("does not anulate a payment if confirmation is cancelled", async () => {
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Anular")).toBeDefined();
    });

    fireEvent.click(screen.getByText("Anular"));

    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByText("Cancelar"));

    expect(api.delete).not.toHaveBeenCalled();
  });

  it("filters the payments list by search query", async () => {
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText("Buscar...")).toBeDefined();
    });

    const searchInput = screen.getByPlaceholderText("Buscar...");
    
    // Search non-existent
    fireEvent.change(searchInput, { target: { value: "XYZ" } });
    await waitFor(() => {
      expect(screen.queryByRole("cell", { name: "Juan Perez" })).toBeNull();
    });

    // Search existing payment method
    fireEvent.change(searchInput, { target: { value: "EFECTIVO" } });
    await waitFor(() => {
      expect(screen.getByRole("cell", { name: "Juan Perez" })).toBeDefined();
    });
  });

  it("shows error if loading fails", async () => {
    api.get.mockRejectedValue(new Error("Loading failed"));
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Error al cargar los datos de pagos")).toBeDefined();
    });
  });

  it("shows error if payment creation fails", async () => {
    api.post.mockRejectedValue({
      response: { data: { detail: "El cliente no está activo" } }
    });
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByRole("option", { name: "Juan Perez" })).toBeDefined();
    });

    const metodoPagoSelect = screen.getByLabelText("Método de pago");
    fireEvent.change(screen.getByLabelText("Cliente"), { target: { value: "1" } });
    fireEvent.change(screen.getByLabelText("Membresía"), { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Monto (S/)"), { target: { value: "120" } });
    fireEvent.change(metodoPagoSelect, { target: { value: "YAPE" } });
    await waitFor(() => expect(metodoPagoSelect.value).toBe("YAPE"));

    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => {
      expect(screen.getByText("El cliente no está activo")).toBeDefined();
    });
  });

  it("shows error if payment update fails", async () => {
    api.put.mockRejectedValue({
      response: { data: { detail: "Error de red al actualizar" } }
    });
    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Editar")).toBeDefined();
    });

    fireEvent.click(screen.getByText("Editar"));
    fireEvent.click(screen.getByRole("button", { name: "Actualizar" }));

    await waitFor(() => {
      expect(screen.getByText("Error de red al actualizar")).toBeDefined();
    });
  });

  it("shows error if payment anulation fails", async () => {
    api.delete.mockRejectedValue(new Error("Anulate Error"));

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Anular")).toBeDefined();
    });

    fireEvent.click(screen.getByText("Anular"));

    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByText("Confirmar"));

    await waitFor(() => {
      expect(screen.getByText("Error al anular el pago")).toBeDefined();
    });
  });

  it("confirms a pending payment after the staff verifies the Yape transfer arrived", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      return Promise.resolve({
        data: [{ ...mockPagos[0], estado: "PENDIENTE" }],
      });
    });
    api.post.mockResolvedValue({ data: { ...mockPagos[0], estado: "PAGADO" } });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Confirmar pago")).toBeDefined();
    });

    fireEvent.click(screen.getByText("Confirmar pago"));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/pagos/1/confirmar");
    });
  });

  it("shows a distinct badge for a self-service (AUTOSERVICIO) pending payment", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      return Promise.resolve({
        data: [{ ...mockPagos[0], estado: "PENDIENTE", origen: "AUTOSERVICIO" }],
      });
    });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("En línea")).toBeDefined();
      expect(screen.getByText("Confirmar pago")).toBeDefined();
    });
  });

  it("shows an error when confirming a payment fails", async () => {
    api.get.mockImplementation((url) => {
      if (url.includes("/clientes/")) return Promise.resolve({ data: mockClientes });
      if (url.includes("/cliente-membresias/")) return Promise.resolve({ data: mockAsignaciones });
      return Promise.resolve({
        data: [{ ...mockPagos[0], estado: "PENDIENTE" }],
      });
    });
    api.post.mockRejectedValue({ response: { data: { detail: "El pago no está en estado PENDIENTE" } } });

    render(<Pagos />);

    await waitFor(() => {
      expect(screen.getByText("Confirmar pago")).toBeDefined();
    });

    fireEvent.click(screen.getByText("Confirmar pago"));

    await waitFor(() => {
      expect(screen.getByText("El pago no está en estado PENDIENTE")).toBeDefined();
    });
  });
});
