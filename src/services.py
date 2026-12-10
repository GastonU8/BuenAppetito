from datetime import date, datetime, timedelta, time
from functools import wraps
from flask import session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func, update
from database import db
from models import Usuario, Restaurante, Reserva, Suscripcion, Cupon
from observer import Subject
import random
import string


# ========== FACHADA DE USUARIO ==========

class UsuarioFacade:
    """Maneja registro, login, logout y operaciones básicas de usuario."""

    @staticmethod
    def registrar_usuario(nombre_usuario, email, password, rol="CLIENTE"):
        # El alta pública jamás debe permitir privilegios administrativos.
        if rol != "CLIENTE":
            return None, "El rol debe ser asignado por un administrador"
        # Validar si ya existe el usuario
        if Usuario.query.filter_by(email=email).first():
            return None, "El email ya está registrado"

        if Usuario.query.filter_by(nombre_usuario=nombre_usuario).first():
            return None, "El nombre de usuario ya existe"

        nuevo = Usuario(
            nombre_usuario=nombre_usuario,
            email=email,
            password_hash=generate_password_hash(password),
            rol=rol
        )

        db.session.add(nuevo)
        db.session.commit()

        return nuevo, None

    @staticmethod
    def autenticar(email, password):
        usuario = Usuario.query.filter_by(email=email).first()

        if usuario and usuario.activo and check_password_hash(usuario.password_hash, password):
            session["usuario_id"] = usuario.id
            session["usuario_rol"] = usuario.rol
            session["usuario_nombre"] = usuario.nombre_usuario
            session["usuario_plan"] = usuario.plan
            return usuario, None

        return None, "Credenciales incorrectas"


    @staticmethod
    def logout():
        session.pop("usuario_id", None)
        session.pop("usuario_rol", None)
        session.pop("usuario_nombre", None)
        session.pop("usuario_plan", None)

    @staticmethod
    def obtener_usuario_actual():
        uid = session.get("usuario_id")
        if uid:
            return Usuario.query.get(uid)
        return None


# ========== DECORADORES DE SEGURIDAD ==========

def requiere_login(f):
    """Exige que haya un usuario logueado."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not UsuarioFacade.obtener_usuario_actual() or not UsuarioFacade.obtener_usuario_actual().activo:
            flash("Debes iniciar sesión", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return wrapper


def requiere_rol(*roles_permitidos):
    """Exige que el usuario tenga alguno de los roles indicados."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            usuario = UsuarioFacade.obtener_usuario_actual()
            rol = usuario.rol if usuario and usuario.activo else None
            if rol not in roles_permitidos:
                flash("No tienes permisos para acceder a esta sección", "danger")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ========== SERVICIO DE RESERVAS (creación) + OBSERVER ==========

class ReservaService(Subject):
    """
    Maneja creación de reservas e informa a los observadores.
    """

    def __init__(self):
        super().__init__()

    @staticmethod
    def disponibilidad(restaurante_id, fecha, hora):
        """Consulta informativa: la disponibilidad definitiva se revalida al crear."""
        restaurante = db.session.get(Restaurante, restaurante_id)
        if restaurante is None:
            return None
        ocupadas = (db.session.query(func.coalesce(func.sum(Reserva.numero_personas), 0))
                    .filter(Reserva.restaurante_id == restaurante_id,
                            Reserva.fecha == fecha, Reserva.hora == hora,
                            Reserva.estado.in_(("PENDIENTE", "CONFIRMADA"))).scalar())
        return max(restaurante.capacidad_total - int(ocupadas), 0)

    def crear_reserva(self, usuario, restaurante_id, fecha, hora, personas):
        """Serializa escritores mediante UPDATE de fila del restaurante.

        UPDATE toma bloqueo de escritura en SQLite y bloqueo de fila en
        PostgreSQL. La suma posterior y el INSERT ocurren en la misma
        transacción. No mover el commit ni la suma fuera del bloqueo.
        """
        if not usuario or not usuario.activo:
            return None, "El usuario no está activo"
        if type(personas) is not int or personas < 1:
            return None, "El número de personas debe ser positivo"
        if not isinstance(fecha, date) or not isinstance(hora, time):
            return None, "Fecha u hora inválidas"
        if datetime.combine(fecha, hora) <= datetime.now():
            return None, "La fecha y hora deben ser futuras"

        # Para SQLite, el primer statement que escribe consigue el
        # bloqueo de escritura. Para PostgreSQL, bloquea esta fila.
        # La capacidad no se modifica; se usa la fila como mutex.
        try:
            locked = db.session.execute(
                update(Restaurante)
                .where(Restaurante.id == restaurante_id)
                .values(capacidad_total=Restaurante.capacidad_total)
            )
            if locked.rowcount != 1:
                db.session.rollback()
                return None, "El restaurante no existe"

            restaurante = db.session.get(Restaurante, restaurante_id)
            ocupadas = (db.session.query(func.coalesce(func.sum(Reserva.numero_personas), 0))
                        .filter(Reserva.restaurante_id == restaurante_id,
                                Reserva.fecha == fecha, Reserva.hora == hora,
                                Reserva.estado.in_(("PENDIENTE", "CONFIRMADA")))
                        .scalar())
            if personas + int(ocupadas) > restaurante.capacidad_total:
                db.session.rollback()
                return None, "No hay capacidad suficiente para esa franja"

            nueva = Reserva(usuario_id=usuario.id, restaurante_id=restaurante_id,
                            fecha=fecha, hora=hora, numero_personas=personas,
                            estado="PENDIENTE")
            db.session.add(nueva)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

        from notification_service import notificar_reserva
        notificar_reserva(nueva)
        self.notify({"restaurante": restaurante.nombre, "fecha": fecha,
                     "hora": hora, "personas": personas})
        return nueva, None


# ========== SERVICIO DE ESTADO DE RESERVAS ==========

class ReservaEstadoService:
    """Permite modificar el estado de una reserva."""

    @staticmethod
    def cambiar_estado(reserva_id, nuevo_estado):
        reserva = Reserva.query.get(reserva_id)

        if not reserva:
            return None, "La reserva no existe"

        transiciones = {
            "PENDIENTE": {"CONFIRMADA", "CANCELADA"},
            "CONFIRMADA": {"COMPLETADA", "CANCELADA"},
            "CANCELADA": set(),
            "COMPLETADA": set(),
        }
        if nuevo_estado not in transiciones.get(reserva.estado, set()):
            return None, "Transición de estado no permitida"
        anterior = reserva.estado
        from sqlalchemy import update
        resultado = db.session.execute(
            update(Reserva)
            .where(Reserva.id == reserva_id, Reserva.estado == anterior)
            .values(estado=nuevo_estado)
        )
        if resultado.rowcount != 1:
            db.session.rollback()
            return None, "La reserva cambió; actualizar la pantalla"
        db.session.commit()
        return db.session.get(Reserva, reserva_id), None


# ========== SERVICIO DE REPORTES/DASHBOARD ==========

class ReportService:
    """Obtiene estadísticas para los dashboards según el rol."""

    # =============================
    # CLIENTE
    # =============================
    
    @staticmethod
    def stats_cliente(usuario: Usuario):
        """Estadísticas generales para dashboard de cliente."""
        hoy = date.today()
        ahora = datetime.now().time()

        # Total de reservas del usuario
        total_reservas = Reserva.query.filter_by(usuario_id=usuario.id).count()

        # Reservas futuras (hoy en adelante)
        futuras = Reserva.query.filter(
            Reserva.usuario_id == usuario.id,
            (
                (Reserva.fecha > hoy)
                | ((Reserva.fecha == hoy) & (Reserva.hora >= ahora))
            ),
        ).count()

        # Última reserva (la más reciente)
        ultima = (
            Reserva.query.filter_by(usuario_id=usuario.id)
            .order_by(Reserva.fecha.desc(), Reserva.hora.desc())
            .first()
        )

        return {
            "total_reservas": total_reservas,
            "reservas_futuras": futuras,
            "ultima_reserva": ultima,
        }

    @staticmethod
    def cliente_reservas_por_restaurante(usuario: Usuario):
        """Devuelve {nombre_restaurante: cantidad_reservas} para un cliente."""
        resultados = (
            db.session.query(Restaurante.nombre, db.func.count(Reserva.id))
            .join(Reserva, Reserva.restaurante_id == Restaurante.id)
            .filter(Reserva.usuario_id == usuario.id)
            .group_by(Restaurante.nombre)
            .all()
        )
        return {nombre: cantidad for nombre, cantidad in resultados}

    @staticmethod
    def cliente_reservas_por_fecha(usuario: Usuario):
        """Devuelve lista de dicts: [{fecha: 'YYYY-MM-DD', cantidad: n}, ...]."""
        resultados = (
            db.session.query(Reserva.fecha, db.func.count(Reserva.id))
            .filter(Reserva.usuario_id == usuario.id)
            .group_by(Reserva.fecha)
            .order_by(Reserva.fecha)
            .all()
        )
        return [
            {"fecha": f.strftime("%Y-%m-%d"), "cantidad": c} for f, c in resultados
        ]

    @staticmethod
    def cliente_porcentaje_completadas(usuario: Usuario):
        """Porcentaje de reservas COMPLETADAS sobre el total del cliente."""
        total = Reserva.query.filter_by(usuario_id=usuario.id).count()
        completadas = Reserva.query.filter_by(
            usuario_id=usuario.id, estado="COMPLETADA"
        ).count()

        if total == 0:
            return 0
        return round((completadas / total) * 100)

    # =============================
    # PROPIETARIO
    # =============================

    @staticmethod
    def stats_propietario(usuario: Usuario):
        """Estadísticas generales para dashboard de propietario."""
        # Restaurantes del propietario
        restaurantes = Restaurante.query.filter_by(propietario_id=usuario.id).all()
        ids_restaurantes = [r.id for r in restaurantes]

        total_restaurantes = len(restaurantes)

        if ids_restaurantes:
            total_reservas = (
                Reserva.query.filter(Reserva.restaurante_id.in_(ids_restaurantes))
                .count()
            )

            hoy = date.today()
            reservas_hoy = (
                Reserva.query.filter(
                    Reserva.restaurante_id.in_(ids_restaurantes),
                    Reserva.fecha == hoy,
                )
                .count()
            )

            capacidad_total = (
                db.session.query(db.func.sum(Restaurante.capacidad_total))
                .filter(Restaurante.id.in_(ids_restaurantes))
                .scalar()
                or 0
            )
        else:
            total_reservas = 0
            reservas_hoy = 0
            capacidad_total = 0

        return {
            "total_restaurantes": total_restaurantes,
            "total_reservas": total_reservas,
            "reservas_hoy": reservas_hoy,
            "capacidad_total": capacidad_total,
        }

    @staticmethod
    def propietario_reservas_por_restaurante(usuario: Usuario):
        """Cantidad de reservas agrupadas por cada restaurante del propietario."""
        restaurantes = Restaurante.query.filter_by(propietario_id=usuario.id).all()
        ids_restaurantes = [r.id for r in restaurantes]

        if not ids_restaurantes:
            return {}

        resultados = (
            db.session.query(Restaurante.nombre, db.func.count(Reserva.id))
            .join(Reserva, Reserva.restaurante_id == Restaurante.id)
            .filter(Reserva.restaurante_id.in_(ids_restaurantes))
            .group_by(Restaurante.nombre)
            .all()
        )
        return {nombre: cantidad for nombre, cantidad in resultados}

    @staticmethod
    def propietario_porcentaje_confirmadas(usuario: Usuario):
        """Porcentaje de reservas CONFIRMADAS sobre el total (propietario)."""
        restaurantes = Restaurante.query.filter_by(propietario_id=usuario.id).all()
        ids_restaurantes = [r.id for r in restaurantes]

        if not ids_restaurantes:
            return 0

        total = (
            Reserva.query.filter(Reserva.restaurante_id.in_(ids_restaurantes))
            .count()
        )
        confirmadas = (
            Reserva.query.filter(
                Reserva.restaurante_id.in_(ids_restaurantes),
                Reserva.estado == "CONFIRMADA",
            )
            .count()
        )

        if total == 0:
            return 0
        return round((confirmadas / total) * 100)

    @staticmethod
    def propietario_ocupacion_hoy(usuario: Usuario):
        """
        Devuelve lista de dicts con ocupación de HOY:
        [{restaurante: nombre, ocupacion: porcentaje}, ...]
        """
        from datetime import date as _date

        hoy = _date.today()

        restaurantes = Restaurante.query.filter_by(propietario_id=usuario.id).all()
        datos = []

        for r in restaurantes:
            reservas_hoy = Reserva.query.filter_by(
                restaurante_id=r.id, fecha=hoy
            ).all()
            personas_reservadas = sum(res.numero_personas for res in reservas_hoy)
            if r.capacidad_total > 0:
                ocup = round((personas_reservadas / r.capacidad_total) * 100)
            else:
                ocup = 0
            datos.append(
                {
                    "restaurante": r.nombre,
                    "ocupacion": ocup,
                }
            )

        return datos

    @staticmethod
    def propietario_hora_pico(usuario: Usuario):
        """Hora con más reservas (histórico) entre todos los restaurantes del propietario."""
        restaurantes = Restaurante.query.filter_by(propietario_id=usuario.id).all()
        ids_restaurantes = [r.id for r in restaurantes]

        if not ids_restaurantes:
            return None

        resultado = (
            db.session.query(Reserva.hora, db.func.count(Reserva.id))
            .filter(Reserva.restaurante_id.in_(ids_restaurantes))
            .group_by(Reserva.hora)
            .order_by(db.func.count(Reserva.id).desc())
            .first()
        )

        if not resultado:
            return None

        hora, cantidad = resultado
        return {"hora": hora.strftime("%H:%M"), "cantidad": cantidad}

    # =============================
    # ADMIN
    # =============================

    @staticmethod
    def stats_admin():
        from models import Visita

        total_usuarios = Usuario.query.count()
        total_clientes = Usuario.query.filter_by(rol="CLIENTE").count()
        total_propietarios = Usuario.query.filter_by(rol="PROPIETARIO").count()
        total_admins = Usuario.query.filter_by(rol="ADMIN").count()

        total_vip = Usuario.query.filter_by(plan="VIP").count()
        total_free = Usuario.query.filter_by(plan="FREE").count()

        total_restaurantes = Restaurante.query.count()
        total_reservas = Reserva.query.count()

        hoy = date.today()
        visitas_totales = Visita.query.count()
        visitas_hoy = Visita.query.filter_by(fecha=hoy).count()

        return {
            "total_usuarios": total_usuarios,
            "total_clientes": total_clientes,
            "total_propietarios": total_propietarios,
            "total_admins": total_admins,
            "total_vip": total_vip,
            "total_free": total_free,
            "total_restaurantes": total_restaurantes,
            "total_reservas": total_reservas,
            "visitas_totales": visitas_totales,
            "visitas_hoy": visitas_hoy,
        }


class CuponService:
    """Manejo de cupones para usuarios VIP."""

    @staticmethod
    def _generar_codigo():
        return "VIP-" + "".join(
            random.choices(string.ascii_uppercase + string.digits, k=6)
        )

    @staticmethod
    def generar_cupones_iniciales(usuario: Usuario, cantidad=3):
        hoy = date.today()
        expira = hoy + timedelta(days=30)

        for i in range(cantidad):
            codigo = CuponService._generar_codigo()
            descuento = 10 + i * 5  # ej: 10%, 15%, 20%
            cupon = Cupon(
                codigo=codigo,
                descuento_porcentaje=descuento,
                fecha_expiracion=expira,
                usado=False,
                usuario_id=usuario.id,
            )
            db.session.add(cupon)

        db.session.commit()

class PagoService:
    """
    Servicio para gestionar suscripciones.
    Aquí es donde después se conectaría Mercado Pago.
    """

    @staticmethod
    def activar_premium_demo(usuario: Usuario):
        """Activa plan VIP 'simulado' y genera cupones."""
        from datetime import date as _date

        # Actualizar plan del usuario
        usuario.plan = "VIP"

        # Crear suscripción "ACTIVA"
        sus = Suscripcion(
            usuario_id=usuario.id,
            estado="ACTIVA",
            fecha_inicio=_date.today(),
            fecha_fin=None,
            mp_subscription_id=None,  # Aquí iría el ID real de MP si se integra
        )
        db.session.add(sus)

        # Generar cupones iniciales
        CuponService.generar_cupones_iniciales(usuario)

        db.session.commit()

        # Actualizar info en la sesión
        session["usuario_plan"] = usuario.plan
