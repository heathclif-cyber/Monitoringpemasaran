"""Usulan Claude: simulasi tidak menyimpan, persetujuan menyimpan sekali, dan data basi ditolak."""
import unittest
from datetime import date

from fastapi import HTTPException

import models
from api.r_usulan_claude import daftar_usulan
from database import SessionLocal, engine
from services.auth import hash_password, require_write
from services.usulan_claude import (
    DataInvoice, DataKontrak, DataPembayaran, DataSap, DataStok, UsulanDitolak, ajukan, putuskan,
)

K = "TEST-USUL-K"
INV = "TEST-USUL-I"


class UsulanClaudeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.url.database != "tax_preview":
            raise RuntimeError("Tes ini butuh database terisolasi tax_preview")
        models.Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.bersihkan()
        with SessionLocal() as db:
            for nama, role in (("test-usul-a", "staff"), ("test-usul-b", "staff"), ("test-usul-t", "tamu")):
                db.add(models.User(username=nama, hashed_password=hash_password("x"), nama_lengkap=nama, role=role))
            db.commit()
            self.a, self.b, self.tamu = [db.query(models.User.id).filter_by(username=n).scalar()
                                         for n in ("test-usul-a", "test-usul-b", "test-usul-t")]

    tearDown = lambda self: self.bersihkan()

    def bersihkan(self):
        with SessionLocal() as db:
            db.query(models.McpUsulan).filter(models.McpUsulan.pengusul.like("test-usul-%")).delete()
            for m in (models.Pembayaran, models.Invoice):
                db.query(m).filter(m.no_invoice == INV).delete()
            for m in (models.KontrakRevisi, models.KontrakUnit, models.Kontrak):
                db.query(m).filter(m.no_kontrak == K).delete()
            db.query(models.StokLedger).filter_by(unit="TEST-USUL").delete()
            db.query(models.User).filter(models.User.username.like("test-usul-%")).delete()
            db.commit()

    def kontrak(self, **isi):
        return DataKontrak(no_kontrak=K, tanggal_kontrak=date(2026, 9, 1), pembeli="PT A", komoditi="Karet", satuan="Kg",
                           volume=100, harga_satuan=1000, **isi)

    def ada(self, model, **k):
        with SessionLocal() as db:
            return db.query(model).filter_by(**k).count()

    def simpan(self, jenis, mode, data):
        return putuskan(self.a, ajukan(self.a, jenis, mode, data, "alasan")["id"], True)

    def test_usulan_belum_menyimpan_dan_persetujuan_hanya_sekali(self):
        u = ajukan(self.a, "kontrak", "baru", self.kontrak(), "kontrak baru")
        self.assertEqual(self.ada(models.Kontrak, no_kontrak=K), 0)
        self.assertEqual({p["kolom"]: p["sesudah"] for p in u["perubahan"]}["nilai_transaksi"], 111000)
        self.assertEqual(putuskan(self.a, u["id"], True)["status"], "disetujui")
        self.assertEqual(self.ada(models.Kontrak, no_kontrak=K), 1)
        with self.assertRaisesRegex(UsulanDitolak, "sudah disetujui"):
            putuskan(self.a, u["id"], True)

    def test_koreksi_mempertahankan_kolom_lain(self):
        self.simpan("kontrak", "baru", self.kontrak(catatan="tetap", ppn_persen=12))
        u = ajukan(self.a, "kontrak", "koreksi", DataKontrak(no_kontrak=K, pembeli="PT B"), "ganti nama")
        self.assertEqual([(p["kolom"], p["sebelum"], p["sesudah"]) for p in u["perubahan"]], [("pembeli", "PT A", "PT B")])
        putuskan(self.a, u["id"], True)
        with SessionLocal() as db:
            k = db.get(models.Kontrak, K)
            self.assertEqual((k.pembeli, k.catatan, k.ppn_persen, k.volume), ("PT B", "tetap", 12, 100))

    def test_data_yang_berubah_setelah_diusulkan_ditolak(self):
        self.simpan("kontrak", "baru", self.kontrak())
        u = ajukan(self.a, "kontrak", "koreksi", DataKontrak(no_kontrak=K, pembeli="PT B"), "ganti nama")
        with SessionLocal() as db:
            db.get(models.Kontrak, K).catatan = "diubah orang lain"
            db.commit()
        with self.assertRaisesRegex(UsulanDitolak, "sudah berubah"):
            putuskan(self.a, u["id"], True)
        with SessionLocal() as db:
            self.assertEqual(db.get(models.Kontrak, K).pembeli, "PT A")
            self.assertEqual(db.get(models.McpUsulan, u["id"]).status, "menunggu")

    def test_aturan_aplikasi_tetap_berlaku(self):
        self.simpan("kontrak", "baru", self.kontrak())
        inv = dict(no_invoice=INV, no_kontrak=K, tanggal_transaksi=date(2026, 9, 2))
        with self.assertRaisesRegex(UsulanDitolak, "melebihi nilai kontrak"):
            ajukan(self.a, "invoice", "baru", DataInvoice(**inv, jumlah_pembayaran=999999), "lebih")
        self.simpan("invoice", "baru", DataInvoice(**inv))
        with self.assertRaisesRegex(UsulanDitolak, "sudah ada"):
            ajukan(self.a, "invoice", "baru", DataInvoice(**inv), "dobel")
        bayar = self.simpan("pembayaran", "baru", DataPembayaran(no_invoice=INV, tanggal_pembayaran=date(2026, 9, 3), nominal_transfer=111000))
        self.assertTrue(bayar["nomor"])
        self.simpan("sap", "koreksi", DataSap(no_invoice=INV, billing_sap="90001"))
        with SessionLocal() as db:
            self.assertEqual(db.get(models.Invoice, INV).billing_sap, "90001")

    def test_stok_baru_dan_koreksi(self):
        self.simpan("stok", "baru", DataStok(tanggal=date(2026, 9, 1), unit="TEST-USUL", jenis_material="Karet", volume=10))
        with SessionLocal() as db:
            sid = db.query(models.StokLedger.id).filter_by(unit="TEST-USUL").scalar()
        self.simpan("stok", "koreksi", DataStok(id=sid, volume=12))
        self.assertEqual(self.ada(models.StokLedger, unit="TEST-USUL", volume=12), 1)

    def test_hak_akses(self):
        u = ajukan(self.a, "kontrak", "baru", self.kontrak(), "kontrak baru")
        with self.assertRaises(LookupError):
            putuskan(self.b, u["id"], True)
        with self.assertRaisesRegex(UsulanDitolak, "tidak berhak"):
            ajukan(self.tamu, "kontrak", "baru", self.kontrak(), "kontrak baru")
        with SessionLocal() as db:
            self.assertEqual(daftar_usulan(db=db, user=db.get(models.User, self.b)), [])
            with self.assertRaises(HTTPException):
                require_write(db.get(models.User, self.tamu))
        putuskan(self.a, u["id"], False)
        self.assertEqual(self.ada(models.Kontrak, no_kontrak=K), 0)


if __name__ == "__main__":
    unittest.main()
