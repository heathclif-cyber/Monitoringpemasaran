"""Persetujuan usulan perubahan dari Claude. Hanya menerima token sesi aplikasi, bukan token MCP."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import models
from database import get_db
from services.auth import require_write
from services.usulan_claude import UsulanDitolak, milik, putuskan, tampilkan

router = APIRouter(prefix="/api/usulan-claude", tags=["Usulan Claude"])


@router.get("")
def daftar_usulan(limit: int = 100, db: Session = Depends(get_db), user: models.User = Depends(require_write)):
    rows = milik(db, user).order_by(models.McpUsulan.created_at.desc()).limit(min(max(limit, 1), 300)).all()
    return [tampilkan(r) for r in rows]


@router.get("/{usulan_id}")
def detail_usulan(usulan_id: str, db: Session = Depends(get_db), user: models.User = Depends(require_write)):
    row = milik(db, user).filter(models.McpUsulan.id == usulan_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Usulan tidak ditemukan")
    return tampilkan(row)


def _putuskan(user: models.User, usulan_id: str, setuju: bool):
    try:
        return putuskan(user.id, usulan_id, setuju)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except UsulanDitolak as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None


@router.post("/{usulan_id}/setujui")
def setujui_usulan(usulan_id: str, user: models.User = Depends(require_write)):
    return _putuskan(user, usulan_id, True)


@router.post("/{usulan_id}/tolak")
def tolak_usulan(usulan_id: str, user: models.User = Depends(require_write)):
    return _putuskan(user, usulan_id, False)
