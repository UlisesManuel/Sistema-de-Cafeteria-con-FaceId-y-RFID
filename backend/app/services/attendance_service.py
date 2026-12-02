
import cv2
import face_recognition
import numpy as np

from app.facial_recognition.face_service import FaceRecognitionService


class AttendanceService:
    def __init__(self, face_service: FaceRecognitionService):
        self.face_service = face_service

    def validate_face(self, image_bytes: bytes):

        # 1. Convertir bytes a imagen
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError("No se pudo procesar la imagen")

        # 2. Redimensionar si la imagen es demasiado grande
        height, width = image.shape[:2]

        if max(height, width) > 1600:
            scale = 1600 / max(height, width)
            image = cv2.resize(
                image,
                (int(width * scale), int(height * scale))
            )

        # 3. Convertir BGR a RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # 4. Detectar rostros
        face_locations = face_recognition.face_locations(
            rgb_image,
            number_of_times_to_upsample=2,
            model="hog"
        )

        print(f">>> Dimensiones de imagen: {rgb_image.shape}")
        print(f">>> Rostros detectados: {len(face_locations)}")

        if len(face_locations) == 0:
            raise ValueError(
                "No se detectó ningún rostro. "
                "Intenta con mejor iluminación y mirando de frente."
            )

        if len(face_locations) > 1:
            raise ValueError(
                "Se detectaron varios rostros. "
                "Solo debe aparecer una persona."
            )

        # 5. Obtener coordenadas
        coordinates = []

        for top, right, bottom, left in face_locations:
            coordinates.append({
                "top": top,
                "right": right,
                "bottom": bottom,
                "left": left
            })

        # 6. Obtener codificación facial
        encodings = face_recognition.face_encodings(
            rgb_image,
            face_locations,
            num_jitters=1,
            model="small"
        )

        if not encodings:
            raise ValueError(
                "Se detectó un rostro, pero no fue posible codificarlo."
            )

        captured_encoding = encodings[0]

        # 7. Reconocer rostro
        recognition = self.face_service.recognize_face(
            captured_encoding
        )

        print(f">>> Resultado: {recognition['identity']}")
        print(f">>> Distancia de reconocimiento: {recognition.get('distance')}")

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
