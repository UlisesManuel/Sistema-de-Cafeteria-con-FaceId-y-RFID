
import cv2
import face_recognition
import numpy as np

from sqlalchemy.orm import Session

from app.facial_recognition.face_service import FaceRecognitionService


class AttendanceService:

    def __init__(self, face_service: FaceRecognitionService):
        self.face_service = face_service

    def validate_face(
        self,
        image_bytes: bytes,
        alumno_id: int,
        db: Session
    ):

        # 1. Convertir bytes a imagen
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError("No se pudo procesar la imagen")

        # 2. Redimensionar imagen
        height, width = image.shape[:2]

        if max(height, width) > 1600:
            scale = 1600 / max(height, width)

            image = cv2.resize(
                image,
                (int(width * scale), int(height * scale))
            )

        # 3. Convertir BGR a RGB
        rgb_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        # 4. Detectar rostros
        face_locations = face_recognition.face_locations(
            rgb_image,
            number_of_times_to_upsample=2,
            model="hog"
        )

        if len(face_locations) == 0:
            raise ValueError("No se detectó ningún rostro")

        if len(face_locations) > 1:
            raise ValueError("Se detectaron varios rostros")

        # 5. Obtener coordenadas
        coordinates = []

        for top, right, bottom, left in face_locations:
            coordinates.append({
                "top": top,
                "right": right,
                "bottom": bottom,
                "left": left
            })

        # 6. Generar encoding del rostro capturado
        encodings = face_recognition.face_encodings(
            rgb_image,
            face_locations,
            num_jitters=1,
            model="small"
        )

        if not encodings:
            raise ValueError(
                "No fue posible generar el encoding facial"
            )

        captured_encoding = encodings[0]

        # 7. Comparar con el rostro del alumno RFID
        recognition = self.face_service.recognize_face(
            captured_encoding,
            alumno_id,
            db
        )

        print(f">>> Resultado facial: {recognition['identity']}")
        print(f">>> Distancia: {recognition['distance']}")

        return {
            "status": (
                "success"
                if recognition["name"] is not None
                else "rejected"
            ),
            "identity": recognition["identity"],
            "name": recognition["name"],
            "similarity": recognition["similarity"],
            "faces_detected": len(face_locations),
            "coordinates": coordinates
        }
