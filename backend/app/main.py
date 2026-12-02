from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.facial_recognition.face_service import FaceRecognitionService
from app.services.attendance_service import AttendanceService
from app.routers.attendance import router as attendance_router


BASE_DIR = Path(__file__).resolve().parent.parent
FACES_DIRECTORY = BASE_DIR / "storage" / "face_data"

face_service = FaceRecognitionService(FACES_DIRECTORY)
attendance_service = AttendanceService(face_service)


@asynccontextmanager
async def lifespan(app: FastAPI):
    face_service.load_known_faces()
    app.state.attendance_service = attendance_service
    yield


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