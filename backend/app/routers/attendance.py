
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.attendance import AttendanceResponse, RFIDRequest, RFIDResponse
from app.services.attendance_service import AttendanceService
from app.services.rfid_service import RFIDService

router = APIRouter(
    prefix="/api",
    tags=["Attendance"]
)


def get_attendance_service(request: Request) -> AttendanceService:
    return request.app.state.attendance_service


@router.post(
    "/detectar-rostro/",
    response_model=AttendanceResponse
)
async def detectar_rostro(
    request: Request,
    file: UploadFile = File(...)
):
    try:
        contents = await file.read()

        service = get_attendance_service(request)

        result = service.validate_face(contents)

        return result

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


@router.post ("/validar-rfid/", response_model = RFIDResponse) 

def validar_rfid(data: RFIDRequest, db : Session = Depends(get_db)):
    try :
        service = RFIDService(db)

        result =service.validate_card(data.uid_rfid)

        return result
    except ValueError as error :
        raise HTTPException(status_code = 400, details = str (error))
    except Exception as error:
        print(f"Error durante la validación RFID: {error}")
        raise HTTPException(
            status_code=500,
            detail="Error interno durante la validación RFID"
        )