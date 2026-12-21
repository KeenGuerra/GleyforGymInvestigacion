import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import GestionAvisos from "./GestionAvisos";
import api from "../api/api";

vi.mock("../api/api", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

const mockAvisos = [
  { id_aviso: 1, titulo: "Deyvi", contenido: "Lun-Vie", tipo: "COACHES", estado: "ACTIVO" },
];

// Fecha futura calculada en vez de hardcodeada -- una fecha fija se vuelve
// pasado con el tiempo y el test empieza a fallar solo (ya pasó una vez).
function fechaFutura(diasDesdeHoy) {
  const fecha = new Date();
  fecha.setDate(fecha.getDate() + diasDesdeHoy);
  const pad = (n) => String(n).padStart(2, "0");
  return `${fecha.getFullYear()}-${pad(fecha.getMonth() + 1)}-${pad(fecha.getDate())}`;
}

describe("GestionAvisos Page Component", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    api.get.mockResolvedValue({ data: mockAvisos });
  });

  it("renders the avisos list", async () => {
    render(<GestionAvisos />);
    expect(screen.getByText("Gestión de avisos")).toBeDefined();
    await waitFor(() => {
      expect(screen.getByText("Deyvi")).toBeDefined();
    });
  });

  it("shows the event date for EVENTO avisos and a dash for the rest", async () => {
    const fecha = fechaFutura(10);
    api.get.mockResolvedValue({
      data: [
        ...mockAvisos,
        { id_aviso: 2, titulo: "Noche de retos", contenido: "Trae a un amigo", tipo: "EVENTO", fecha_evento: fecha, estado: "ACTIVO" },
      ],
    });
    render(<GestionAvisos />);

    await waitFor(() => {
      expect(screen.getByText("Noche de retos")).toBeDefined();
    });

    const filaEvento = screen.getByText("Noche de retos").closest("tr");
    expect(within(filaEvento).getByText(new Date(`${fecha}T00:00:00`).toLocaleDateString("es-PE"))).toBeDefined();

    const filaSinFecha = screen.getByText("Deyvi").closest("tr");
    // Dos guiones en esta fila: sin imagen y sin fecha de evento.
    expect(within(filaSinFecha).getAllByText("—").length).toBe(2);
  });

  it("marks a past EVENTO as 'Pasado' but not a future one", async () => {
    api.get.mockResolvedValue({
      data: [
        { id_aviso: 3, titulo: "Evento pasado", contenido: "Ya ocurrió", tipo: "EVENTO", fecha_evento: "2026-01-01", estado: "ACTIVO" },
        { id_aviso: 4, titulo: "Evento futuro", contenido: "Próximamente", tipo: "EVENTO", fecha_evento: fechaFutura(10), estado: "ACTIVO" },
      ],
    });
    render(<GestionAvisos />);

    await waitFor(() => {
      expect(screen.getByText("Evento pasado")).toBeDefined();
    });

    const filaPasado = screen.getByText("Evento pasado").closest("tr");
    expect(within(filaPasado).getByText("Pasado")).toBeDefined();

    const filaFuturo = screen.getByText("Evento futuro").closest("tr");
    expect(within(filaFuturo).queryByText("Pasado")).toBeNull();
  });

  it("creates a new aviso", async () => {
    api.post.mockResolvedValue({ data: {} });
    render(<GestionAvisos />);

    fireEvent.click(screen.getByText("+ Nuevo aviso"));
    await waitFor(() => expect(screen.getByLabelText("Título")).toBeDefined());

    fireEvent.change(screen.getByLabelText("Título"), { target: { value: "Nuevo horario" } });
    fireEvent.change(screen.getByLabelText("Contenido"), { target: { value: "9am - 6pm" } });
    fireEvent.click(screen.getByText("Guardar aviso"));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalled();
    });
    const formData = api.post.mock.calls[0][1];
    expect(formData.get("titulo")).toBe("Nuevo horario");
    expect(formData.get("contenido")).toBe("9am - 6pm");
  });

  it("creates a new aviso with an image", async () => {
    api.post.mockResolvedValue({ data: {} });
    render(<GestionAvisos />);

    fireEvent.click(screen.getByText("+ Nuevo aviso"));
    await waitFor(() => expect(screen.getByLabelText("Título")).toBeDefined());

    fireEvent.change(screen.getByLabelText("Título"), { target: { value: "Con foto" } });
    fireEvent.change(screen.getByLabelText("Contenido"), { target: { value: "x" } });

    const archivo = new File(["img"], "foto.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText("Imagen (opcional)"), { target: { files: [archivo] } });

    fireEvent.click(screen.getByText("Guardar aviso"));

    await waitFor(() => expect(api.post).toHaveBeenCalled());
    const formData = api.post.mock.calls[0][1];
    expect(formData.get("imagen")).toBe(archivo);
  });

  it("replaces the image when editing by calling the media endpoint", async () => {
    api.put.mockResolvedValue({ data: {} });
    render(<GestionAvisos />);

    await waitFor(() => expect(screen.getByText("Editar")).toBeDefined());
    fireEvent.click(screen.getByText("Editar"));
    await waitFor(() => expect(screen.getByLabelText("Reemplazar imagen (opcional)")).toBeDefined());

    const archivo = new File(["img"], "nueva.jpg", { type: "image/jpeg" });
    fireEvent.change(screen.getByLabelText("Reemplazar imagen (opcional)"), { target: { files: [archivo] } });
    fireEvent.click(screen.getByText("Actualizar aviso"));

    await waitFor(() => {
      expect(api.put).toHaveBeenCalledWith(
        "/avisos/1/media",
        expect.any(FormData),
        expect.objectContaining({ headers: { "Content-Type": "multipart/form-data" } })
      );
    });
    const mediaCall = api.put.mock.calls.find((call) => call[0] === "/avisos/1/media");
    expect(mediaCall[1].get("imagen")).toBe(archivo);
  });

  it("shows validation error when title is missing", async () => {
    render(<GestionAvisos />);
    fireEvent.click(screen.getByText("+ Nuevo aviso"));
    await waitFor(() => expect(screen.getByText("Guardar aviso")).toBeDefined());

    fireEvent.click(screen.getByText("Guardar aviso"));

    await waitFor(() => {
      expect(screen.getByText("Ingrese el título del aviso")).toBeDefined();
    });
  });

  it("deactivates an aviso after confirmation", async () => {
    api.delete.mockResolvedValue({ data: {} });

    render(<GestionAvisos />);
    await waitFor(() => expect(screen.getByText("Desactivar")).toBeDefined());

    fireEvent.click(screen.getByText("Desactivar"));

    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByText("Confirmar"));

    await waitFor(() => {
      expect(api.delete).toHaveBeenCalledWith("/avisos/1");
    });
  });

  it("shows an Activar button instead of Desactivar for an INACTIVO aviso, and reactivates it", async () => {
    api.get.mockResolvedValue({ data: [{ ...mockAvisos[0], estado: "INACTIVO" }] });
    api.put.mockResolvedValue({ data: {} });

    render(<GestionAvisos />);
    await waitFor(() => expect(screen.getByText("Activar")).toBeDefined());
    expect(screen.queryByText("Desactivar")).toBeNull();

    fireEvent.click(screen.getByText("Activar"));

    await waitFor(() => {
      expect(api.put).toHaveBeenCalledWith("/avisos/1", { estado: "ACTIVO" });
    });
  });
});
