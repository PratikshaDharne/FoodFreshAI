import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.db import ChatMessage, User, get_db
from backend.app.routers.analyze import read_image
from backend.app.routers.pantry import user_items
from backend.app.schemas import ChatIn
from backend.app.security import current_user
from backend.app.services import buddy, packaged

router = APIRouter(prefix="/api")


@router.get("/chat", tags=["chat"])
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ChatMessage).where(ChatMessage.user_id == user.id)
                      .order_by(ChatMessage.id.desc()).limit(50)).all()
    return [{"role": m.role, "content": m.content} for m in reversed(rows)]


@router.post("/chat", tags=["chat"])
def chat(body: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    reply = buddy.answer(body.message, user_items(db, user, "active"), history(user, db))
    db.add_all([ChatMessage(user_id=user.id, role="user", content=body.message),
                ChatMessage(user_id=user.id, role="assistant", content=reply)])
    db.commit()
    return {"reply": reply}


@router.delete("/chat", status_code=204, tags=["chat"])
def clear(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(ChatMessage).where(ChatMessage.user_id == user.id))
    db.commit()


@router.get("/barcode/{code}", tags=["packaged"])
def barcode(code: str, user: User = Depends(current_user)):
    if not (code.isdigit() and 8 <= len(code) <= 14):
        raise HTTPException(422, "A barcode has 8 to 14 digits.")
    try:
        product = packaged.lookup_barcode(code)
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "Open Food Facts could not be reached. Enter the details manually.")
    if not product:
        raise HTTPException(404, "Product not found. Enter the details manually.")
    return product


@router.post("/barcode/scan", tags=["packaged"])
def scan(file: UploadFile = File(...), user: User = Depends(current_user)):
    code = packaged.decode_barcode(read_image(file))
    if not code:
        raise HTTPException(422, "No barcode found. Try a sharper, closer photo.")
    return {"barcode": code}


@router.post("/ocr", tags=["packaged"])
def ocr(file: UploadFile = File(...), user: User = Depends(current_user)):
    image = read_image(file)
    try:
        return packaged.read_label(image)
    except Exception:
        raise HTTPException(503, "OCR needs the Tesseract program installed (see README).")
