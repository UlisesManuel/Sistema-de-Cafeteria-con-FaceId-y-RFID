
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.attendance import (
    AttendanceResponse,
    AttendanceValidationResponse,
    RFIDRequest,
    RFIDResponse,
)
from app.services.attendance_service import AttendanceService
from app.services.rfid_service import RFIDService


router = APIRouter(
    prefix="/api",
    tags=["Attendance"]
)


def get_attendance_service(request: Request) -> AttendanceService:
    return request.app.state.attendance_service



@router.post(
    "/validar-rfid/",
    response_model=RFIDResponse
)
def validar_rfid(
    data: RFIDRequest,
    db: Session = Depends(get_db)
):
    try:
        service = RFIDService(db)

        return service.validate_card(data.uid_rfid)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print(f"Error durante la validación RFID: {error}")

        raise HTTPException(
            status_code=500,
            detail="Error interno durante la validación RFID"
        )



@router.post(
    "/detectar-rostro/",
    response_model=AttendanceResponse
)
async def detectar_rostro(
    request: Request,
    alumno_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    service: AttendanceService = Depends(get_attendance_service)
):
    try:
        contents = await file.read()

        if not contents:
            raise ValueError("La imagen está vacía")

        return service.validate_face(
            contents,
            alumno_id,
            db
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print(f"Error durante el reconocimiento facial: {error}")

        raise HTTPException(
            status_code=500,
            detail="Error interno durante el reconocimiento facial"
        )



@router.post(
    "/validar-asistencia/",
    response_model=AttendanceValidationResponse
)
async def validar_asistencia(
    uid_rfid: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    service: AttendanceService = Depends(get_attendance_service)
):
    try:
        # 1. Validar tarjeta RFID
        rfid_service = RFIDService(db)

        rfid_result = rfid_service.validate_card(uid_rfid)

        # 2. Obtener alumno desde el RFID
        alumno_id = rfid_result["alumno"]["id"]

        # 3. Leer fotografía
        contents = await file.read()

        if not contents:
            raise ValueError("La imagen está vacía")

        # 4. Validar rostro del mismo alumno
        facial_result = service.validate_face(
            contents,
            alumno_id,
            db
        )

        # 5. Preparar respuesta
        if facial_result["status"] == "success":
            status = "success"
            message = "Tarjeta y rostro validados correctamente"
        else:
            status = "rejected"
            message = facial_result["identity"]

        response_data = {
            "status": status,
            "message": message,
            "alumno": rfid_result["alumno"],
            "tarjeta": rfid_result["tarjeta"],
            "inscripcion": rfid_result["inscripcion"],
            "semestre": rfid_result["semestre"],
            "cafeteria": rfid_result["cafeteria"],
            "facial": facial_result
        }

        # 6. Si el rostro no coincide, devolver HTTP 403
        if status == "rejected":
            return JSONResponse(
                status_code=403,
                content=response_data
            )

        return response_data

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print(f"Error durante la validación de asistencia: {error}")

        raise HTTPException(
            status_code=500,
            detail="Error interno durante la validación de asistencia"
        )
