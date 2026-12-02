
import hashlib
from pathlib import Path

import face_recognition
import numpy as np
from sqlalchemy import select

from app.database.connection import get_db
from app.models import Alumno, AlumnoRostro


ALUMNO_ID = 1
IMAGEN = Path("storage/face_data/manuel.jpg")


def registrar_rostro():
    db = next(get_db())

    try:
        # 1. Comprobar que existe el alumno
        alumno = db.get(Alumno, ALUMNO_ID)

        if alumno is None:
            raise ValueError("El alumno no existe")

        # 2. Comprobar que existe la imagen
        if not IMAGEN.exists():
            raise FileNotFoundError(f"No existe: {IMAGEN}")

        # 3. Evitar duplicar un rostro activo
        rostro_existente = db.scalar(
            select(AlumnoRostro).where(
                AlumnoRostro.alumno_id == ALUMNO_ID,
                AlumnoRostro.activo.is_(True)
            )
        )

        if rostro_existente:
            print("El alumno ya tiene un rostro activo.")
            return

        # 4. Cargar fotografía
        imagen = face_recognition.load_image_file(str(IMAGEN))

        # 5. Generar encoding
        encodings = face_recognition.face_encodings(imagen)

        if len(encodings) != 1:
            raise ValueError(
                f"Se esperaba un rostro y se encontraron {len(encodings)}"
            )

        encoding = encodings[0]

        # 6. Convertir encoding a bytes
        encoding_bytes = np.asarray(
            encoding,
            dtype=np.float64
        ).tobytes()

        # 7. Calcular SHA-256
        sha256 = hashlib.sha256(IMAGEN.read_bytes()).hexdigest()

        # 8. Registrar en PostgreSQL
        nuevo_rostro = AlumnoRostro(
            alumno_id=ALUMNO_ID,
            ruta_archivo=str(IMAGEN.resolve()),
            sha256=sha256,
            encoding=encoding_bytes,
            activo=True
        )

        db.add(nuevo_rostro)
        db.commit()
        db.refresh(nuevo_rostro)

        print("Rostro registrado correctamente")
        print(f"ID del rostro: {nuevo_rostro.id}")
        print(f"Alumno: {alumno.nombre}")
        print(f"Encoding: {len(encoding_bytes)} bytes")
        print(f"SHA-256: {sha256}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    registrar_rostro()
