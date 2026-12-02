
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Alumno,
    AlumnoTarjeta,
    Cafeteria,
    InscripcionCafeteria,
    Semestre,
)


class RFIDService:
    def __init__(self, db: Session):
        self.db = db

    def validate_card(self, uid_rfid: str):
        uid_rfid = uid_rfid.strip()

        if not uid_rfid:
            raise ValueError("El UID está vacío")

        query = (
            select(AlumnoTarjeta, Alumno)
            .join(Alumno, Alumno.id == AlumnoTarjeta.alumno_id)
            .where(
                AlumnoTarjeta.uid_rfid == uid_rfid,
                AlumnoTarjeta.activa.is_(True),
                Alumno.activo.is_(True),
            )
        )

        result = self.db.execute(query).first()

        if result is None:
            raise ValueError(
                "Tarjeta no registrada, desactivada o alumno inactivo"
            )

        tarjeta, alumno = result

        query = (
            select(InscripcionCafeteria, Semestre, Cafeteria)
            .join(
                Semestre,
                Semestre.id == InscripcionCafeteria.semestre_id
            )
            .join(
                Cafeteria,
                Cafeteria.id == InscripcionCafeteria.cafeteria_id
            )
            .where(
                InscripcionCafeteria.alumno_id == alumno.id,
                InscripcionCafeteria.estado == "ACTIVO",
                Semestre.activo.is_(True),
                Cafeteria.activa.is_(True),
            )
        )

        result = self.db.execute(query).first()

        if result is None:
            raise ValueError(
                "El alumno no tiene una inscripción vigente en una cafetería activa"
            )

        inscripcion, semestre, cafeteria = result

        return {
            "status": "success",
            "message": "Tarjeta validada correctamente",
            "alumno": {
                "id": alumno.id,
                "matricula": alumno.matricula,
                "nombre": alumno.nombre,
                "carrera": alumno.carrera,
            },
            "tarjeta": {
                "id": tarjeta.id,
                "uid_rfid": tarjeta.uid_rfid,
            },
            "inscripcion": {
                "id": inscripcion.id,
                "estado": inscripcion.estado,
            },
            "semestre": {
                "id": semestre.id,
                "clave": semestre.clave,
            },
            "cafeteria": {
                "id": cafeteria.id,
                "nombre": cafeteria.nombre,
            },
        }
