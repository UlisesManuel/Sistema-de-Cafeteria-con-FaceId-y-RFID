
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.facial_recognition.face_service import FaceRecognitionService
from app.services.attendance_service import AttendanceService
from app.routers.attendance import router as attendance_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Inicializar servicios
    face_service = FaceRecognitionService()

    attendance_service = AttendanceService(
        face_service
    )

    # Compartir el servicio con los endpoints
    app.state.attendance_service = attendance_service

    print(">>> Servicios de asistencia inicializados")

    yield

    print(">>> API de asistencia detenida")


app = FastAPI(
    title="Sistema de Asistencia",
    description="Sistema de asistencia con reconocimiento facial y RFID",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(attendance_router)


@app.get("/")
def root():
    return {
        "message": "API del sistema de asistencia funcionando"
    }
