"""OAuth 2.1 untuk konektor Claude: pengguna masuk dengan akun aplikasi, Claude menerima token terbatas.

Scope "baca" = menarik data; "usul" = mengajukan perubahan yang tetap harus disetujui di aplikasi.
Token bukan token sesi aplikasi, jadi tidak bisa dipakai memanggil API biasa atau menyetujui usulan.
Sambungan putus otomatis bila akun dinonaktifkan, role-nya dicabut, atau password-nya diganti.
"""
from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urlparse
from uuid import uuid4

from anyio.to_thread import run_sync
from mcp.server.auth.provider import (
    AccessToken, AuthorizationCode, AuthorizationParams, AuthorizeError, OAuthAuthorizationServerProvider,
    RefreshToken, RegistrationError, TokenError, construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

import models
from database import SessionLocal
from services.auth import verify_password

SCOPE_BACA = "baca"
SCOPE_USUL = "usul"
ROLE_DIIZINKAN = frozenset({"admin", "staff"})
HOST_CLAUDE = frozenset({"claude.ai", "claude.com"})
HOST_LOKAL = frozenset({"localhost", "127.0.0.1"})  # Claude Code / Desktop di komputer pengguna

UMUR = {
    "login": timedelta(minutes=10),
    "code": timedelta(minutes=5),
    "access": timedelta(hours=1),
    "refresh": timedelta(days=30),
}
MAKS_PERCOBAAN = 5
T = models.McpToken


def _hash(nilai: str) -> str:
    return hashlib.sha256(nilai.encode()).hexdigest()


def redirect_diizinkan(uri: str) -> bool:
    u = urlparse(uri)
    return (u.scheme == "https" and u.hostname in HOST_CLAUDE) or (u.scheme == "http" and u.hostname in HOST_LOKAL)


def _simpan(db: Session, jenis: str, client_id: str, data: dict[str, Any], *, user_id: Optional[int] = None,
            grant_id: Optional[str] = None) -> str:
    nilai = secrets.token_urlsafe(32)
    db.add(T(token_hash=_hash(nilai), jenis=jenis, client_id=client_id, user_id=user_id, grant_id=grant_id,
             data=data, expires_at=datetime.now(timezone.utc) + UMUR[jenis]))
    db.flush()
    return nilai


def _muat(db: Session, jenis: str, nilai: str, *, kunci: bool = False) -> Optional[models.McpToken]:
    """Token yang masih berlaku dan akunnya masih berhak."""
    q = select(T).where(T.token_hash == _hash(nilai), T.jenis == jenis, T.expires_at > func.now())
    row = db.execute(q.with_for_update() if kunci else q).scalar_one_or_none()
    if row is None or jenis == "login":
        return row
    user = db.get(models.User, row.user_id) if row.user_id else None
    if not (user and user.is_active and user.role in ROLE_DIIZINKAN and row.data.get("sidik") == _hash(user.hashed_password)):
        return None
    return row


def _terbitkan(db: Session, row: models.McpToken) -> OAuthToken:
    kunci = {"user_id": row.user_id, "grant_id": row.grant_id}
    data = {k: row.data.get(k) for k in ("sidik", "resource", "scopes")}
    akses = _simpan(db, "access", row.client_id, data, **kunci)
    segar = _simpan(db, "refresh", row.client_id, data, **kunci)
    return OAuthToken(access_token=akses, refresh_token=segar, token_type="Bearer",
                      expires_in=int(UMUR["access"].total_seconds()), scope=" ".join(data["scopes"]))


@dataclass
class HasilLogin:
    tujuan: Optional[str] = None
    galat: Optional[str] = None
    selesai: bool = False


def info_login(txn: str) -> Optional[dict[str, Any]]:
    with SessionLocal() as db:
        row = _muat(db, "login", txn)
        return dict(row.data) if row else None


def proses_login(txn: str, username: str, password: str, izinkan_usul: bool) -> HasilLogin:
    with SessionLocal() as db:
        # Baris dikunci supaya percobaan paralel tidak lolos dari batas dan sesi hanya terpakai sekali.
        row = _muat(db, "login", txn, kunci=True)
        if not row:
            return HasilLogin(galat="Sesi masuk sudah berakhir. Ulangi penyambungan dari Claude.", selesai=True)
        user = db.query(models.User).filter(models.User.username == username.strip()).first()
        if not user or not user.is_active or not verify_password(password, user.hashed_password):
            gagal = int(row.data.get("gagal", 0)) + 1
            habis = gagal >= MAKS_PERCOBAAN
            if habis:
                db.delete(row)
            else:
                row.data = {**row.data, "gagal": gagal}
            db.commit()
            return HasilLogin(galat="Terlalu banyak percobaan. Ulangi penyambungan dari Claude." if habis
                              else "Username atau password salah.", selesai=habis)
        if user.role not in ROLE_DIIZINKAN:
            return HasilLogin(galat="Akun ini tidak dapat disambungkan ke Claude. Gunakan akun Admin atau Staff.")
        d = dict(row.data)
        client_id = row.client_id
        db.delete(row)
        code = _simpan(db, "code", client_id, {
            "code_challenge": d["code_challenge"], "redirect_uri": d["redirect_uri"], "eksplisit": d["eksplisit"],
            "resource": d["resource"], "sidik": _hash(user.hashed_password),
            "scopes": [SCOPE_BACA, SCOPE_USUL] if izinkan_usul else [SCOPE_BACA],
        }, user_id=user.id, grant_id=str(uuid4()))
        db.commit()
        return HasilLogin(tujuan=construct_redirect_uri(d["redirect_uri"], code=code, state=d["state"]))


class PenyediaOAuth(OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]):
    def __init__(self, resource_url: str, login_url: str):
        self.resource_url = resource_url
        self.login_url = login_url

    async def get_client(self, client_id: str) -> Optional[OAuthClientInformationFull]:
        def kerja():
            with SessionLocal() as db:
                row = db.get(models.McpKlien, client_id)
                return row.data if row else None
        data = await run_sync(kerja)
        return OAuthClientInformationFull.model_validate(data) if data else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        if not client_info.redirect_uris or not all(redirect_diizinkan(str(u)) for u in client_info.redirect_uris):
            raise RegistrationError("invalid_redirect_uri", "Hanya aplikasi Claude yang dapat disambungkan")

        def kerja():
            with SessionLocal() as db:
                # Pendaftaran terbuka untuk umum; buang token kedaluwarsa dan pendaftaran yang tidak pernah dipakai.
                db.execute(delete(T).where(T.expires_at < func.now()))
                kemarin = datetime.now(timezone.utc) - timedelta(days=1)
                db.execute(delete(models.McpKlien).where(
                    models.McpKlien.created_at < kemarin,
                    ~select(T.token_hash).where(T.client_id == models.McpKlien.client_id).exists()))
                db.add(models.McpKlien(client_id=client_info.client_id, data=client_info.model_dump(mode="json")))
                db.commit()
        await run_sync(kerja)

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        if params.resource and params.resource.rstrip("/") != self.resource_url:
            raise AuthorizeError("invalid_target", "Alamat server tidak dikenal")
        data = {
            "state": params.state, "code_challenge": params.code_challenge, "redirect_uri": str(params.redirect_uri),
            "eksplisit": params.redirect_uri_provided_explicitly, "resource": self.resource_url,
            "aplikasi": (client.client_name or "Claude")[:80],
        }

        def kerja():
            with SessionLocal() as db:
                txn = _simpan(db, "login", client.client_id, data)
                db.commit()
                return txn
        return construct_redirect_uri(self.login_url, txn=await run_sync(kerja))

    async def _baca(self, jenis: str, nilai: str) -> Optional[dict[str, Any]]:
        def kerja():
            with SessionLocal() as db:
                row = _muat(db, jenis, nilai)
                return row and {"client_id": row.client_id, "subject": str(row.user_id), "scopes": row.data["scopes"],
                                "resource": row.data["resource"], "expires_at": row.expires_at.timestamp(), "data": row.data}
        return await run_sync(kerja)

    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str) -> Optional[AuthorizationCode]:
        r = await self._baca("code", authorization_code)
        if not r or r["client_id"] != client.client_id:
            return None
        d = r["data"]
        return AuthorizationCode(
            code=authorization_code, scopes=r["scopes"], expires_at=r["expires_at"], client_id=r["client_id"],
            code_challenge=d["code_challenge"], redirect_uri=d["redirect_uri"],
            redirect_uri_provided_explicitly=d["eksplisit"], resource=r["resource"], subject=r["subject"])

    async def _tukar(self, jenis: str, nilai: str) -> OAuthToken:
        def kerja():
            with SessionLocal() as db:
                # Hapus-lalu-terbitkan dalam satu transaksi: kode dan refresh token hanya bisa dipakai sekali.
                row = _muat(db, jenis, nilai, kunci=True)
                if not row:
                    raise TokenError("invalid_grant", "Token sudah tidak berlaku")
                if jenis == "refresh":
                    db.execute(delete(T).where(T.grant_id == row.grant_id, T.jenis == "access"))
                token = _terbitkan(db, row)
                db.delete(row)
                db.commit()
                return token
        return await run_sync(kerja)

    async def exchange_authorization_code(self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode) -> OAuthToken:
        return await self._tukar("code", authorization_code.code)

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str) -> Optional[RefreshToken]:
        r = await self._baca("refresh", refresh_token)
        if not r or r["client_id"] != client.client_id:
            return None
        return RefreshToken(token=refresh_token, client_id=r["client_id"], scopes=r["scopes"],
                            expires_at=int(r["expires_at"]), resource=r["resource"], subject=r["subject"])

    async def exchange_refresh_token(self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]) -> OAuthToken:
        return await self._tukar("refresh", refresh_token.token)

    async def load_access_token(self, token: str) -> Optional[AccessToken]:
        r = await self._baca("access", token)
        return r and AccessToken(token=token, client_id=r["client_id"], scopes=r["scopes"], expires_at=int(r["expires_at"]),
                                 resource=r["resource"], subject=r["subject"])

    async def verify_token(self, token: str) -> Optional[AccessToken]:
        return await self.load_access_token(token)

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        def kerja():
            with SessionLocal() as db:
                grant = db.execute(select(T.grant_id).where(T.token_hash == _hash(token.token))).scalar()
                if grant:
                    db.execute(delete(T).where(T.grant_id == grant))
                    db.commit()
        await run_sync(kerja)
