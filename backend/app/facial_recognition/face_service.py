
import face_recognition
import numpy as np

from pathlib import Path


class FaceRecognitionService:
    def __init__(self, faces_directory: Path):
        self.faces_directory = faces_directory

        self.users = {
            "Manuel": "manuel.jpg",
            "Rey": "rey.jpg",
            "Raziel": "raz.jpg",
            "Brisa": "brisa.jpg",
            "Aquino": "david-a.jpg",
            "Canseco": "david-c.jpg",
            "Diana": "diana.jpg",
            "Guadalupe": "guadalaupe.jpg",
            "Irving": "irving.jpg",
            "Ivan": "ivan.jpg",
            "Joaquin": "joaquin.jpg",
            "Luz": "luz.jpg",
        }

        self.known_encodings = []
        self.known_names = []

    def load_known_faces(self):
        self.known_encodings.clear()
        self.known_names.clear()

        for name, filename in self.users.items():
            image_path = self.faces_directory / filename

            if not image_path.exists():
                print(f">>> Imagen no encontrada: {image_path}")
                continue

            try:
                image = face_recognition.load_image_file(str(image_path))
                encodings = face_recognition.face_encodings(image)

                if not encodings:
                    print(f">>> No se encontró un rostro en {filename}")
                    continue

                self.known_encodings.append(encodings[0])
                self.known_names.append(name)

                print(f">>> Rostro de {name} cargado correctamente")

            except Exception as error:
                print(f">>> Error al cargar {filename}: {error}")

    def recognize_face(self, captured_encoding):
        if not self.known_encodings:
            return {
                "identity": "No hay rostros registrados",
                "name": None,
                "similarity": None,
            }

        distances = face_recognition.face_distance(
            self.known_encodings,
            captured_encoding
        )

        best_index = int(np.argmin(distances))
        best_distance = float(distances[best_index])

        tolerance = 0.6

        if best_distance <= tolerance:
            name = self.known_names[best_index]
            similarity = (1 - best_distance) * 100

            return {
                "identity": f"¡Bienvenido {name}!",
                "name": name,
                "similarity": round(similarity, 2),
            }

        return {
            "identity": "Desconocido (Acceso denegado)",
            "name": None,
            "similarity": None,
        }
