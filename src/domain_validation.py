"""Validación server-side reutilizable de los formularios de BuenAppetito.

Los atributos min/max de HTML ayudan al usuario, pero no son seguridad.
Controladores y servicios nunca deben confiar en valores del navegador.
"""
from datetime import date
from decimal import Decimal, InvalidOperation


class DatoInvalido(ValueError):
    """Datos inconsistentes, sin registrar cambios en la base de datos."""


def texto(form, nombre, minimo, maximo):
    valor = form.get(nombre, "")
    if not isinstance(valor, str):
        raise DatoInvalido(f"El campo {nombre} es inválido.")
    valor = valor.strip()
    if not minimo <= len(valor) <= maximo:
        raise DatoInvalido(f"{nombre}: debe tener entre {minimo} y {maximo} caracteres.")
    return valor


def decimal_form(form, nombre, minimo, maximo):
    raw = form.get(nombre, "")
    if not isinstance(raw, str) or not raw.strip():
        raise DatoInvalido(f"Valor requerido: {nombre}.")
    try:
        numero = Decimal(raw.strip())
    except (InvalidOperation, ValueError):
        raise DatoInvalido(f"Valor numérico inválido: {nombre}.") from None
    if not numero.is_finite() or not minimo <= numero <= maximo:
        raise DatoInvalido(f"{nombre}: valor fuera del rango permitido.")
    return numero


def restaurante(form):
    nombre = texto(form, "nombre", 2, 120)
    cocina = texto(form, "tipo_cocina", 2, 80)
    raw = form.get("capacidad_total", "")
    try:
        if not isinstance(raw, str) or not raw.isdecimal():
            raise ValueError()
        capacidad = int(raw)
    except ValueError:
        raise DatoInvalido("La capacidad debe ser un entero positivo.") from None
    if not 1 <= capacidad <= 10000:
        raise DatoInvalido("La capacidad debe estar entre 1 y 10000 personas.")
    return {"nombre": nombre, "tipo_cocina": cocina, "capacidad_total": capacidad}


def plato(form):
    nombre = texto(form, "nombre", 1, 120)
    descripcion = texto(form, "descripcion", 0, 255)
    importe = decimal_form(form, "precio", Decimal("0"), Decimal("100000000"))
    if importe.as_tuple().exponent < -2 and importe != importe.quantize(Decimal("0.01")):
        raise DatoInvalido("El precio admite como máximo dos decimales.")
    return {"nombre": nombre, "descripcion": descripcion, "precio": float(importe)}


def oferta(form):
    titulo = texto(form, "titulo", 2, 120)
    descripcion = texto(form, "descripcion", 0, 255)
    descuento = decimal_form(form, "descuento_porcentaje", Decimal("0"), Decimal("100"))
    if descuento.as_tuple().exponent < -2 and descuento != descuento.quantize(Decimal("0.01")):
        raise DatoInvalido("El descuento admite como máximo dos decimales.")
    try:
        inicio = date.fromisoformat(form.get("fecha_inicio", ""))
        fin = date.fromisoformat(form.get("fecha_fin", ""))
    except (ValueError, TypeError):
        raise DatoInvalido("Fechas inválidas: usar formato AAAA-MM-DD.") from None
    if fin < inicio:
        raise DatoInvalido("La fecha de finalización no puede ser anterior al inicio.")
    return {"titulo": titulo, "descripcion": descripcion, "descuento_porcentaje": float(descuento),
            "fecha_inicio": inicio, "fecha_fin": fin}
