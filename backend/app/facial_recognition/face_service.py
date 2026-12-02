
import face_recognition
import numpy as np

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AlumnoRostro


class FaceRecognitionService:

    def recognize_face(
        self,
        captured_encoding,
        alumno_id: int,
        db: Session
    ):

        # 1. Buscar el rostro registrado del alumno
        query = select(AlumnoRostro).where(
            AlumnoRostro.alumno_id == alumno_id,
            AlumnoRostro.activo.is_(True)
        )

        rostro = db.scalar(query)

        if rostro is None:
            return {
                "identity": "El alumno no tiene un rostro registrado",
                "name": None,
                "similarity": None,
                "distance": None
            }

        # 2. Recuperar el encoding almacenado en PostgreSQL
        registered_encoding = np.frombuffer(
            bytes(rostro.encoding),
            dtype=np.float64
        )

        if registered_encoding.shape != (128,):
            raise ValueError(
                "El encoding facial almacenado tiene un formato inválido"
            )

        # 3. Comparar el rostro capturado con el registrado
        distance = float(
            face_recognition.face_distance(
                [registered_encoding],
                captured_encoding
            )[0]
        )

        # 4. Evaluar coincidencia
        tolerance = 0.6

        if distance <= tolerance:

            similarity = (1 - distance) * 100

            return {
                "identity": "Rostro reconocido correctamente",
                "name": "Reconocido",
                "similarity": round(similarity, 2),
                "distance": round(distance, 4)
            }

        return {
            "identity": "El rostro no corresponde al alumno de la tarjeta",
            "name": None,
            "similarity": None,
            "distance": round(distance, 4)
        }
