from datetime import datetime
from database import db

# Relación N:N explícita: un restaurante puede tener varias categorías
# y una categoría puede identificar a múltiples restaurantes.
restaurante_categorias = db.Table(
    "restaurante_categorias",
    db.Column("restaurante_id", db.Integer, db.ForeignKey("restaurantes.id", ondelete="CASCADE"), primary_key=True),
    db.Column("categoria_id", db.Integer, db.ForeignKey("categorias.id", ondelete="CASCADE"), primary_key=True),
)

class Categoria(db.Model):
    __tablename__ = "categorias"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False)
    restaurantes = db.relationship(
        "Restaurante", secondary=restaurante_categorias, back_populates="categorias"
    )



class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre_usuario = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="CLIENTE")
    plan = db.Column(db.String(20), nullable=False, default="FREE")
    activo = db.Column(db.Boolean, nullable=False, default=True)


    # 👇 NUEVO: relación con reservas
    reservas = db.relationship(
        "Reserva",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Usuario {self.nombre_usuario} ({self.rol})>"

    @property
    def es_premium(self):
        return (self.plan or "").upper() == "VIP"


class Restaurante(db.Model):
    __tablename__ = "restaurantes"
    # El panel de propietario lista establecimientos por propietario_id.
    __table_args__ = (
        db.Index("ix_restaurantes_propietario", "propietario_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    tipo_cocina = db.Column(db.String(80), nullable=False)
    capacidad_total = db.Column(db.Integer, nullable=False, default=0)

    propietario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id"),  # 👈 OJO: 'usuarios' en plural
        nullable=False,
    )

    propietario = db.relationship("Usuario", backref="restaurantes_propietario")
    reservas = db.relationship("Reserva", back_populates="restaurante")
    categorias = db.relationship("Categoria", secondary=restaurante_categorias, back_populates="restaurantes")

    def __repr__(self):
        return f"<Restaurante {self.nombre} ({self.tipo_cocina})>"


class Reserva(db.Model):
    __tablename__ = "reservas"
    # Índices compuestos para consultar aforo y el historial de un usuario.
    # No crean restricciones nuevas; se mantienen mediante Alembic.
    __table_args__ = (
        db.Index("ix_reservas_rest_fecha_hora_estado",
                 "restaurante_id", "fecha", "hora", "estado"),
        db.Index("ix_reservas_usuario_fecha_hora",
                 "usuario_id", "fecha", "hora"),
    )

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False)
    hora = db.Column(db.Time, nullable=False)
    numero_personas = db.Column(db.Integer, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="PENDIENTE")
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id"),   # 👈 'usuarios' en plural
        nullable=False,
    )
    restaurante_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurantes.id"),  # 👈 'restaurantes' en plural
        nullable=False,
    )

    usuario = db.relationship("Usuario", back_populates="reservas")
    restaurante = db.relationship("Restaurante", back_populates="reservas")

    def __repr__(self):
        return (
            f"<Reserva {self.id} usuario={self.usuario_id} "
            f"restaurante={self.restaurante_id} {self.fecha} {self.hora}>"
        )
class Plato(db.Model):
    __tablename__ = "platos"
    __table_args__ = (
        db.Index("ix_platos_restaurante", "restaurante_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.String(255), nullable=True)
    precio = db.Column(db.Float, nullable=False)

    restaurante_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurantes.id"),
        nullable=False,
    )

    restaurante = db.relationship("Restaurante", backref="platos")

    def __repr__(self):
        return f"<Plato {self.nombre} (${self.precio})>"

class Oferta(db.Model):
    __tablename__ = "ofertas"

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.String(255), nullable=True)
    descuento_porcentaje = db.Column(db.Float, nullable=False)

    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=False)

    restaurante_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurantes.id"),
        nullable=False,
    )

    restaurante = db.relationship("Restaurante", backref="ofertas")

    def esta_activa(self, hoy=None):
        from datetime import date as _date
        if hoy is None:
            hoy = _date.today()
        return self.fecha_inicio <= hoy <= self.fecha_fin

class Suscripcion(db.Model):
    __tablename__ = "suscripciones"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="ACTIVA")
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=True)
    mp_subscription_id = db.Column(db.String(100), nullable=True)  # ID de Mercado Pago si se integra

    usuario = db.relationship("Usuario", backref="suscripciones")


class Cupon(db.Model):
    __tablename__ = "cupones"

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(50), unique=True, nullable=False)
    descuento_porcentaje = db.Column(db.Float, nullable=False)
    fecha_expiracion = db.Column(db.Date, nullable=False)
    usado = db.Column(db.Boolean, nullable=False, default=False)

    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    restaurante_id = db.Column(db.Integer, db.ForeignKey("restaurantes.id"), nullable=True)

    usuario = db.relationship("Usuario", backref="cupones")
    restaurante = db.relationship("Restaurante", backref="cupones")

class Visita(db.Model):
    __tablename__ = "visitas"

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False)
    path = db.Column(db.String(255), nullable=False)

    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=True)
    usuario = db.relationship("Usuario", backref="visitas")
