"""Usulan perubahan data dari Claude: disimulasikan, disetujui di aplikasi, baru disimpan.

Fungsi simpan yang dipakai sama dengan endpoint aplikasi, sehingga validasi dan efek sampingnya identik.
Simulasi menjalankannya di dalam transaksi yang selalu dibatalkan. Persetujuan mengulang proses yang sama
dan membandingkan hasilnya dengan yang ditampilkan ke penyetuju, sebelum transaksi benar-benar disimpan.
"""
from __future__ import annotations

import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterator, Optional

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, ValidationError, create_model
from sqlalchemy import event
from sqlalchemy.orm import Session

import models
import schemas
from api.r_ba import create_ba
from api.r_do import create_do
from api.r_invoice import create_invoice
from api.r_laporan import update_sap_fields
from api.r_pembayaran import create_pembayaran
from api.r_stok import create_stok_masuk, update_stok
from database import SessionLocal, engine
from endpoints.kontrak import create_kontrak
from services.cache import api_cache

UMUR_USULAN = timedelta(days=3)
MAKS_MENUNGGU = 50
# Berubah di tiap simulasi (sequence, jam server) atau bukan data untuk dibaca.
KOLOM_DIABAIKAN = {"id", "created_at", "kontrak_snapshot"}
NAMA_TABEL = {
    "kontrak": "Kontrak", "kontrak_unit": "Unit kontrak", "kontrak_revisi": "Riwayat revisi kontrak", "invoice": "Invoice",
    "pembayaran": "Pembayaran", "delivery_order": "Delivery Order", "berita_acara": "Berita Acara",
    "stok_ledger": "Entri persediaan",
}


class UsulanDitolak(ValueError):
    """Usulan tidak bisa diajukan atau disimpan; pesannya untuk pengguna."""


def _opsional(nama: str, induk: type[BaseModel], *, tanpa: frozenset[str] = frozenset()) -> type[BaseModel]:
    """Skema yang sama tetapi semua kolom boleh kosong: koreksi cukup menyebut kolom yang berubah."""
    return create_model(nama, __config__=ConfigDict(extra="forbid"), **{
        k: (Optional[f.annotation], None) for k, f in induk.model_fields.items() if k not in tanpa})


DataKontrak = _opsional("DataKontrak", schemas.KontrakCreate, tanpa=frozenset({"status"}))
DataInvoice = _opsional("DataInvoice", schemas.InvoiceCreate)
DataPembayaran = _opsional("DataPembayaran", schemas.PembayaranCreate)
DataDO = _opsional("DataDO", schemas.DeliveryOrderCreate)
DataBA = _opsional("DataBA", schemas.BeritaAcaraCreate, tanpa=frozenset({"bulan_buku"}))


class DataStok(schemas.StokLedgerUpdate):
    model_config = ConfigDict(extra="forbid")
    id: Optional[int] = None


class DataSap(BaseModel):
    model_config = ConfigDict(extra="forbid")
    no_do: Optional[str] = None
    no_invoice: Optional[str] = None
    kontrak_sap: Optional[str] = None
    so_sap: Optional[str] = None
    do_sap: Optional[str] = None
    billing_sap: Optional[str] = None


def _simpan_stok(db: Session, user: models.User, data: dict[str, Any], rec: Any) -> Any:
    isi = {k: v for k, v in data.items() if k != "id"}
    if rec is not None:
        return update_stok(rec.id, schemas.StokLedgerUpdate(**isi), db=db, _=user)
    return create_stok_masuk(schemas.StokLedgerCreate(**isi), db=db, _=user)


def _simpan_sap(db: Session, user: models.User, data: dict[str, Any], rec: Any) -> Any:
    nama = {"kontrak_sap": "Kontrak_SAP", "so_sap": "SO_SAP", "do_sap": "DO_SAP", "billing_sap": "Billing"}
    kunci = {"No_DO": data["no_do"]} if data.get("no_do") else {"No_Invoice": data["no_invoice"]}
    hasil = update_sap_fields({**kunci, **{nama[k]: v for k, v in data.items() if k in nama}}, db=db, _=user)
    if not hasil.get("success"):
        raise UsulanDitolak(hasil.get("message") or "Nomor SAP gagal disimpan")
    return rec


@dataclass(frozen=True)
class Jenis:
    label: str
    model: Any
    kunci: str
    bentuk: type[BaseModel]
    simpan: Callable[[Session, models.User, dict[str, Any], Any], Any]
    skema: Optional[type[BaseModel]] = None  # untuk koreksi: kolom yang tidak disebut diisi dari data sekarang
    kunci_otomatis: bool = False


JENIS: dict[str, Jenis] = {
    "kontrak": Jenis("Kontrak", models.Kontrak, "no_kontrak", DataKontrak,
                     lambda db, u, d, _r: create_kontrak(schemas.KontrakCreate(**d), db=db, user=u), schemas.KontrakCreate),
    "invoice": Jenis("Invoice", models.Invoice, "no_invoice", DataInvoice,
                     lambda db, u, d, _r: create_invoice(schemas.InvoiceCreate(**d), db=db, _=u), schemas.InvoiceCreate),
    "pembayaran": Jenis("Pembayaran", models.Pembayaran, "no_pembayaran", DataPembayaran,
                        lambda db, u, d, _r: create_pembayaran(schemas.PembayaranCreate(**d), db=db, _=u),
                        schemas.PembayaranCreate, True),
    "do": Jenis("Delivery Order", models.DeliveryOrder, "no_do", DataDO,
                lambda db, u, d, _r: create_do(schemas.DeliveryOrderCreate(**d), db=db, _=u), schemas.DeliveryOrderCreate),
    "ba": Jenis("Berita Acara", models.BeritaAcara, "no_ba", DataBA,
                lambda db, u, d, _r: create_ba(schemas.BeritaAcaraCreate(**d), db=db, _=u), schemas.BeritaAcaraCreate),
    "stok": Jenis("Persediaan", models.StokLedger, "id", DataStok, _simpan_stok, None, True),
    "sap": Jenis("Nomor SAP", None, "", DataSap, _simpan_sap),
}


@contextmanager
def _transaksi() -> Iterator[tuple[Session, Callable[[], None]]]:
    """Sesi yang commit()-nya hanya savepoint; data tersimpan hanya bila fungsi sahkan() dipanggil."""
    with engine.connect() as conn:
        luar = conn.begin()
        db = SessionLocal(bind=conn, join_transaction_mode="create_savepoint")

        def sahkan() -> None:
            db.commit()
            luar.commit()
        try:
            yield db, sahkan
        finally:
            db.close()
            if luar.is_active:
                luar.rollback()


def _potret(rec: Any) -> Optional[dict[str, Any]]:
    if rec is None:
        return None
    isi = {c.key: getattr(rec, c.key) for c in rec.__mapper__.column_attrs if c.key not in KOLOM_DIABAIKAN}
    if isinstance(rec, models.Kontrak):
        kolom = list(schemas.KontrakUnitInput.model_fields)
        isi["units"] = [{k: getattr(u, k) for k in kolom} for u in sorted(rec.units, key=lambda u: u.urutan or 0)]
    return jsonable_encoder(isi)


def _target(jenis: str, data: dict[str, Any]) -> tuple[Any, str, Any]:
    if jenis != "sap":
        j = JENIS[jenis]
        return j.model, j.kunci, data.get(j.kunci)
    if bool(data.get("no_do")) == bool(data.get("no_invoice")):
        raise UsulanDitolak("Isi salah satu: no_do (bila barisnya sudah punya DO) atau no_invoice.")
    if data.get("no_do"):
        return models.DeliveryOrder, "no_do", data["no_do"]
    return models.Invoice, "no_invoice", data["no_invoice"]


def _pesan_validasi(exc: ValidationError) -> str:
    return "; ".join(f"{'.'.join(str(x) for x in e['loc'])}: {e['msg']}" for e in exc.errors()[:8])


def _jalankan(db: Session, user: models.User, jenis: str, mode: str, data: dict[str, Any]) -> dict[str, Any]:
    j = JENIS[jenis]
    model, kolom_kunci, nilai = _target(jenis, data)
    rec = db.query(model).filter(getattr(model, kolom_kunci) == nilai).with_for_update().first() if nilai else None
    if mode == "koreksi" and rec is None:
        raise UsulanDitolak(f"{j.label} {nilai or '(nomor belum diisi)'} tidak ditemukan.")
    if mode == "baru":
        if jenis == "sap":
            raise UsulanDitolak("Nomor SAP hanya bisa diisi pada data yang sudah ada.")
        if rec is not None:
            raise UsulanDitolak(f"{j.label} {nilai} sudah ada. Gunakan mode koreksi bila memang ingin mengubahnya.")
        if not nilai and not j.kunci_otomatis:
            raise UsulanDitolak(f"{kolom_kunci} wajib diisi.")
        if nilai and j.kunci_otomatis:
            raise UsulanDitolak(f"{kolom_kunci} dibuat otomatis; kosongkan untuk data baru.")

    sebelum = _potret(rec)
    lengkap = dict(data)
    if rec is not None and j.skema is not None:
        lengkap = {k: sebelum[k] for k in j.skema.model_fields if k in sebelum} | lengkap

    dampak: dict[tuple[str, str], set[str]] = {}

    def catat(sesi: Session, _ctx: Any) -> None:
        for aksi, isi in (("dibuat", sesi.new), ("diubah", sesi.dirty), ("dihapus", sesi.deleted)):
            for obj in isi:
                if aksi == "diubah" and not sesi.is_modified(obj):
                    continue
                pk = obj.__mapper__.primary_key_from_instance(obj)
                nomor = str(pk[0]) if isinstance(pk[0], str) else ""
                dampak.setdefault((obj.__tablename__, nomor), set()).add(aksi)

    event.listen(db, "after_flush", catat)
    try:
        hasil = j.simpan(db, user, lengkap, rec)
    except ValidationError as exc:
        raise UsulanDitolak(_pesan_validasi(exc)) from None
    except HTTPException as exc:
        raise UsulanDitolak(str(exc.detail)) from None
    finally:
        event.remove(db, "after_flush", catat)

    baca = hasil.get if isinstance(hasil, dict) else lambda k: getattr(hasil, k, None)
    peringatan = [p for p in (baca("warning"), baca("peringatan_sap")) if p]
    nilai_akhir = nilai or baca(kolom_kunci)
    db.expire_all()
    akhir = db.query(model).filter(getattr(model, kolom_kunci) == nilai_akhir).first()
    sesudah = _potret(akhir)
    if sebelum == sesudah:
        raise UsulanDitolak("Tidak ada yang berubah: data yang diusulkan sama dengan data sekarang.")
    utama = (model.__tablename__, str(nilai_akhir) if isinstance(nilai_akhir, str) else "")
    lain = sorted(f"{NAMA_TABEL.get(t, t)}{' ' + n if n else ''} {'/'.join(sorted(a))}"
                  for (t, n), a in dampak.items() if (t, n) != utama)
    return {"kunci": str(nilai_akhir) if nilai or not j.kunci_otomatis else None, "sebelum": sebelum, "sesudah": sesudah,
            "dampak": {"lain": lain, "peringatan": peringatan}, "nomor": str(nilai_akhir)}


def _user(db: Session, user_id: int) -> models.User:
    user = db.get(models.User, user_id)
    if not user or not user.is_active or user.role not in ("admin", "staff"):
        raise UsulanDitolak("Akun ini tidak berhak mengubah data.")
    return user


def ajukan(user_id: int, jenis: str, mode: str, data: BaseModel, alasan: str) -> dict[str, Any]:
    isi = data.model_dump(mode="json", exclude_unset=True)
    with _transaksi() as (db, _sahkan):
        user = _user(db, user_id)
        pengusul = user.username
        hasil = _jalankan(db, user, jenis, mode, isi)
    sekarang = datetime.now(timezone.utc)
    with SessionLocal() as db:
        menunggu = db.query(models.McpUsulan).filter(
            models.McpUsulan.user_id == user_id, models.McpUsulan.status == "menunggu", models.McpUsulan.expires_at > sekarang).count()
        if menunggu >= MAKS_MENUNGGU:
            raise UsulanDitolak(f"Sudah ada {menunggu} usulan yang menunggu. Setujui atau tolak dulu di aplikasi.")
        usulan = models.McpUsulan(
            id=secrets.token_urlsafe(9), user_id=user_id, pengusul=pengusul, jenis=jenis, mode=mode, kunci=hasil["kunci"],
            alasan=alasan.strip(), data=isi, sebelum=hasil["sebelum"], sesudah=hasil["sesudah"], dampak=hasil["dampak"],
            status="menunggu", created_at=sekarang, expires_at=sekarang + UMUR_USULAN)
        db.add(usulan)
        db.commit()
        return tampilkan(usulan)


def status_usulan(u: models.McpUsulan) -> str:
    return "kedaluwarsa" if u.status == "menunggu" and u.expires_at <= datetime.now(timezone.utc) else u.status


def tampilkan(u: models.McpUsulan) -> dict[str, Any]:
    lama = u.sebelum or {}
    perubahan = [{"kolom": k, "sebelum": lama.get(k), "sesudah": v, "diusulkan": k in u.data}
                 for k, v in u.sesudah.items() if lama.get(k) != v]
    return jsonable_encoder({
        "id": u.id, "jenis": u.jenis, "label": JENIS[u.jenis].label, "mode": u.mode, "nomor": u.kunci, "alasan": u.alasan,
        "pengusul": u.pengusul, "status": status_usulan(u), "perubahan": perubahan,
        "dampak_lain": u.dampak["lain"], "peringatan": u.dampak["peringatan"],
        "diputuskan_oleh": u.diputuskan_oleh, "diputuskan_at": u.diputuskan_at,
        "created_at": u.created_at, "expires_at": u.expires_at,
    })


def milik(db: Session, user: models.User):
    q = db.query(models.McpUsulan)
    return q if user.role == "admin" else q.filter(models.McpUsulan.user_id == user.id)


def putuskan(user_id: int, usulan_id: str, setuju: bool) -> dict[str, Any]:
    with _transaksi() as (db, sahkan):
        user = _user(db, user_id)
        usulan = milik(db, user).filter(models.McpUsulan.id == usulan_id).with_for_update().first()
        if usulan is None:
            raise LookupError("Usulan tidak ditemukan")
        if status_usulan(usulan) != "menunggu":
            raise UsulanDitolak(f"Usulan ini sudah {status_usulan(usulan)}.")
        username = user.username
        if setuju:
            hasil = _jalankan(db, user, usulan.jenis, usulan.mode, usulan.data)
            if (hasil["sebelum"], hasil["sesudah"]) != (usulan.sebelum, usulan.sesudah):
                raise UsulanDitolak("Data terkait sudah berubah sejak usulan dibuat, jadi hasilnya tidak lagi sama dengan yang "
                                    "ditampilkan. Tolak usulan ini lalu minta Claude mengajukan ulang.")
            usulan.kunci = hasil["nomor"]
        usulan.status = "disetujui" if setuju else "ditolak"
        usulan.diputuskan_oleh = username
        usulan.diputuskan_at = datetime.now(timezone.utc)
        db.flush()
        tampil = tampilkan(usulan)
        sahkan()
    api_cache.invalidate_reporting()
    return tampil
