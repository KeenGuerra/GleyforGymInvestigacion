"""Código QR para la representación impresa de la Boleta electrónica.

Formato confirmado contra la fuente oficial (RS 114-2019/SUNAT, Anexo XIII
-- "Anexo B: Aspectos técnicos", numeral 5.1.3 "Información a consignar"):
10 campos separados por el carácter pipe ("|"), en este orden exacto:

    RUC | TIPO DE DOCUMENTO | SERIE | NÚMERO | MTO TOTAL IGV |
    MTO TOTAL DEL COMPROBANTE | FECHA DE EMISIÓN |
    TIPO DE DOCUMENTO ADQUIRENTE | NÚMERO DE DOCUMENTO ADQUIRENTE |
    VALOR RESUMEN

El Valor Resumen es el <ds:DigestValue> (base64) del XML firmado -- se
extrae del mismo XML que ya se guardó en ComprobanteElectronico.xml_firmado,
no se recalcula.

Características técnicas exigidas (mismo numeral, 5.1.1/5.1.2/5.1.4):
QR Code 2005 (ISO/IEC 18004:2006), no Micro QR, nivel de corrección de
error Q, codificación UTF-8, tamaño máximo 6x6 cm."""
import io
import re

import qrcode
from qrcode.constants import ERROR_CORRECT_Q


def extraer_valor_resumen(xml_firmado: str) -> str:
    match = re.search(r"<ds:DigestValue>(.*?)</ds:DigestValue>", xml_firmado)
    return match.group(1) if match else ""


def construir_contenido_qr(
    *,
    ruc_emisor: str,
    tipo_documento: str,  # catalogo 01 SUNAT, "03" para Boleta
    serie: str,
    correlativo: int,
    igv: float,
    total: float,
    fecha_emision: str,  # mismo formato usado en el XML (YYYY-MM-DD)
    tipo_doc_cliente: str | None,
    numero_doc_cliente: str | None,
    valor_resumen: str,
) -> str:
    campos = [
        ruc_emisor,
        tipo_documento,
        serie,
        f"{correlativo:08d}",
        f"{igv:.2f}",
        f"{total:.2f}",
        fecha_emision,
        tipo_doc_cliente or "",
        numero_doc_cliente or "",
        valor_resumen,
    ]
    return "|".join(campos)


def generar_imagen_qr_png(contenido: str) -> bytes:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_Q, border=1)
    qr.add_data(contenido.encode("utf-8"))
    qr.make(fit=True)
    imagen = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    imagen.save(buffer, format="PNG")
    return buffer.getvalue()
