
from typing import Optional

from pydantic import BaseModel, Field


class RFIDRequest(BaseModel):
    uid_rfid: str = Field(min_length=1, max_length=64)


class RFIDAlumno(BaseModel):
    id: int
    matricula: str
    nombre: str
    carrera: str


class RFIDTarjeta(BaseModel):
    id: int
    uid_rfid: str


class RFIDInscripcion(BaseModel):
    id: int
    estado: str


class RFIDSemestre(BaseModel):
    id: int
    clave: str


class RFIDCafeteria(BaseModel):
    id: int
    nombre: str


class RFIDResponse(BaseModel):
    status: str
    message: str
    alumno: RFIDAlumno
    tarjeta: RFIDTarjeta
    inscripcion: RFIDInscripcion
    semestre: RFIDSemestre
    cafeteria: RFIDCafeteria


class FaceCoordinates(BaseModel):
    top: int
    right: int
    bottom: int
    left: int


class AttendanceResponse(BaseModel):
    status: str
    identity: str
    name: Optional[str] = None
    similarity: Optional[float] = None
    faces_detected: int
    coordinates: list[FaceCoordinates]

class AttendanceValidationResponse(BaseModel):
    status: str
    message: str
    alumno: RFIDAlumno
    tarjeta: RFIDTarjeta
    inscripcion: RFIDInscripcion
    semestre: RFIDSemestre
    cafeteria: RFIDCafeteria
    facial: AttendanceResponse
