
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    LargeBinary,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Cafeteria(Base):
    __tablename__ = "cafeterias"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), unique=True)
    activa: Mapped[bool] = mapped_column(Boolean, server_default=text("TRUE"))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Semestre(Base):
    __tablename__ = "semestres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clave: Mapped[str] = mapped_column(String(20), unique=True)
    fecha_inicio: Mapped[date] = mapped_column(Date)
    fecha_fin: Mapped[date] = mapped_column(Date)
    max_faltas: Mapped[int] = mapped_column(
        SmallInteger, server_default=text("6")
    )
    activo: Mapped[bool] = mapped_column(
        Boolean, server_default=text("FALSE")
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class TurnoServicio(Base):
    __tablename__ = "turnos_servicio"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cafeteria_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("cafeterias.id")
    )
    tipo_comida: Mapped[str] = mapped_column(String(10))
    hora_inicio: Mapped[time] = mapped_column(Time)
    hora_fin: Mapped[time] = mapped_column(Time)
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("TRUE"))

    __table_args__ = (
        UniqueConstraint("cafeteria_id", "tipo_comida"),
    )


class DiaNoLaborable(Base):
    __tablename__ = "dias_no_laborables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fecha: Mapped[date] = mapped_column(Date)
    motivo: Mapped[str] = mapped_column(String(150))
    cafeteria_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("cafeterias.id"), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Rol(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(40), unique=True)
    descripcion: Mapped[str | None] = mapped_column(String(180), nullable=True)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rol_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("roles.id")
    )
    cafeteria_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("cafeterias.id"), nullable=True
    )
    username: Mapped[str] = mapped_column(String(60), unique=True)
    nombre: Mapped[str] = mapped_column(String(150))
    password_hash: Mapped[str] = mapped_column(Text)
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("TRUE"))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Alumno(Base):
    __tablename__ = "alumnos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    matricula: Mapped[str] = mapped_column(String(30), unique=True)
    nombre: Mapped[str] = mapped_column(String(150))
    carrera: Mapped[str] = mapped_column(String(120))
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("TRUE"))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class AlumnoTarjeta(Base):
    __tablename__ = "alumno_tarjetas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alumno_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("alumnos.id", ondelete="CASCADE")
    )
    uid_rfid: Mapped[str] = mapped_column(String(64))
    activa: Mapped[bool] = mapped_column(Boolean, server_default=text("TRUE"))
    asignada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    desactivada_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("id", "alumno_id"),
    )


class AlumnoRostro(Base):
    __tablename__ = "alumno_rostros"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alumno_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("alumnos.id", ondelete="CASCADE")
    )
    ruta_archivo: Mapped[str] = mapped_column(Text, unique=True)
    sha256: Mapped[str] = mapped_column(CHAR(64))
    encoding: Mapped[bytes] = mapped_column(LargeBinary)
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("TRUE"))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class InscripcionCafeteria(Base):
    __tablename__ = "inscripciones_cafeteria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alumno_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("alumnos.id")
    )
    semestre_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("semestres.id")
    )
    cafeteria_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("cafeterias.id")
    )
    estado: Mapped[str] = mapped_column(
        String(10), server_default=text("'ACTIVO'")
    )
    fecha_baja: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    motivo_baja: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("alumno_id", "semestre_id"),
        UniqueConstraint("id", "alumno_id"),
    )


class Asistencia(Base):
    __tablename__ = "asistencias"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    inscripcion_id: Mapped[int] = mapped_column(Integer)
    alumno_id: Mapped[int] = mapped_column(Integer)
    cafeteria_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("cafeterias.id")
    )
    tarjeta_id: Mapped[int] = mapped_column(Integer)
    fecha_comida: Mapped[date] = mapped_column(
        Date, server_default=text(
            "((NOW() AT TIME ZONE 'America/Mexico_City')::DATE)"
        )
    )
    tipo_comida: Mapped[str] = mapped_column(String(10))
    distancia_facial: Mapped[Decimal] = mapped_column(Numeric(6, 4))
    registrado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "inscripcion_id", "fecha_comida", "tipo_comida"
        ),
        ForeignKeyConstraint(
            ["inscripcion_id", "alumno_id"],
            ["inscripciones_cafeteria.id", "inscripciones_cafeteria.alumno_id"],
        ),
        ForeignKeyConstraint(
            ["tarjeta_id", "alumno_id"],
            ["alumno_tarjetas.id", "alumno_tarjetas.alumno_id"],
        ),
    )


class Falta(Base):
    __tablename__ = "faltas"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    inscripcion_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("inscripciones_cafeteria.id")
    )
    fecha_comida: Mapped[date] = mapped_column(Date)
    tipo_comida: Mapped[str] = mapped_column(String(10))
    justificada: Mapped[bool] = mapped_column(
        Boolean, server_default=text("FALSE")
    )
    motivo_justificacion: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )
    justificada_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "inscripcion_id", "fecha_comida", "tipo_comida"
        ),
    )
