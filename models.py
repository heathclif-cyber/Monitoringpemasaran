from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    nama_lengkap = Column(String, nullable=False)
    jabatan = Column(String, nullable=True)
    # role: admin | staff | tamu | integrasi
    role = Column(String, nullable=False, default="staff")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class TaxProfile(Base):
    __tablename__ = "tax_profile"
    __table_args__ = (UniqueConstraint('kind', 'source_key', 'revision', name='uq_tax_profile_revision'),)
    id = Column(Integer, primary_key=True)
    kind = Column(String, nullable=False, index=True)
    source_key = Column(String, nullable=False, index=True)
    label = Column(String, nullable=False)
    verified = Column(Boolean, nullable=False, default=False)
    effective_from = Column(Date, nullable=False)
    effective_until = Column(Date, nullable=True)
    evidence = Column(String, nullable=False, default="")
    settings = Column(JSON, nullable=False)
    revision = Column(Integer, nullable=False, default=1)


class TaxDecision(Base):
    __tablename__ = "tax_decision"
    no_invoice = Column(String, ForeignKey("invoice.no_invoice", ondelete="CASCADE"), primary_key=True)
    mode = Column(String, nullable=False)
    result = Column(JSON, nullable=False)
    automatic_snapshot = Column(JSON, nullable=False)
    source_snapshot = Column(JSON, nullable=False)
    reason = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    revision = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class TaxAudit(Base):
    __tablename__ = "tax_audit"
    id = Column(Integer, primary_key=True)
    entity = Column(String, nullable=False, index=True)
    entity_key = Column(String, nullable=False, index=True)
    actor = Column(String, nullable=False)
    action = Column(String, nullable=False)
    before = Column(JSON, nullable=True)
    after = Column(JSON, nullable=False)
    reason = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class KontrakRevisi(Base):
    __tablename__ = "kontrak_revisi"

    id = Column(Integer, primary_key=True, autoincrement=True)
    no_kontrak = Column(String, nullable=False, index=True)
    actor = Column(String, nullable=False)
    changes = Column(JSON, nullable=False)  # {field: [lama, baru]}; kunci "units" = [daftar lama, daftar baru]
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Kontrak(Base):
    __tablename__ = "kontrak"
    
    no_kontrak = Column(String, primary_key=True, index=True)
    tanggal_kontrak = Column(Date, nullable=False)
    status = Column(String, default="Active")
    pembeli = Column(String)
    nama_direktur = Column(String)
    alamat_pembeli = Column(String)
    
    komoditi = Column(String)
    jenis_komoditi = Column(String)
    satuan = Column(String)
    tahun_panen = Column(String)
    kebun_produsen = Column(String)
    simbol = Column(String)
    packaging = Column(String)
    deskripsi_produk = Column(String)
    mutu = Column(String)
    pelabuhan_muat = Column(String)
    
    volume = Column(Float, default=0.0)
    harga_satuan = Column(Float, default=0.0)
    premi = Column(Float, default=0.0)
    is_ppn = Column(String, default="true")
    ppn_persen = Column(Float, default=11.0)
    
    is_pph = Column(String, default="false") # using String for boolean ease across sqlite/postgres
    pph_persen = Column(Float, default=0.25)
    
    alamat_produksi = Column(String)
    chop = Column(String)
    pack_qty = Column(Float, default=0.0)
    banyaknya_bale_karung = Column(Float, default=0.0)
    no_kav_chop = Column(String)
    
    kondisi_penyerahan = Column(String)
    waktu_penyerahan = Column(String)
    penyerahan_hari = Column(Integer, default=0)
    lama_pembayaran_hari = Column(Integer, default=0)
    levering = Column(String)
    catatan = Column(String)
    no_reff = Column(String)
    bid_offer_nomor = Column(String, default="-")
    pemilik_komoditas = Column(String, default="PT Perkebunan Nusantara I Regional 8")
    penjual = Column(String, default="PT Perkebunan Nusantara I Regional 8\nJalan Urip Sumoharjo No. 72-76, Kota Makassar")
    pembayaran_metode = Column(String, default="Tunai")
    pembayaran_cara = Column(String, default="Transfer")
    pembayaran_bank = Column(String, default="Bank Rakyat Indonesia")
    pembayaran_atas_nama = Column(String, default="PT Perkebunan Nusantara I Regional 8")
    pembayaran_rek_no = Column(String, default="No. 0050-01-005356-30-0")
    syarat_syarat = Column(String, default="a. Pembayaran dilaksanakan selambat-lambatnya 15 hari kalender setelah ditandatanganinya Kontrak penjualan\nb. Penyerahan barang dilaksanakan setelah diterima bukti transfer pembayaran\nc. Pengambilan barang selambat-lambatnya 15 hari kalender dari batas akhir tanggal pembayaran\nd. Biaya-biaya yang terkait dengan administrasi Bank menjadi beban pembeli")
    dasar_ketentuan = Column(String, default="Mengacu kepada tata Cara dan Ketentuan Penjualan Komoditi Perkebunan PT Perkebunan Nusantara III (Persero)")
    lokasi = Column(String, default="Makassar")
    tipe_alur = Column(String, default="STANDAR")  # STANDAR | PAYUNG_BA
    
    # Calculated Fields
    nilai_transaksi = Column(Float, default=0.0)
    nominal_ppn = Column(Float, default=0.0)
    jatuh_tempo_pembayaran = Column(Date)
    terbilang = Column(String)
    
    invoices = relationship("Invoice", back_populates="kontrak", cascade="all, delete-orphan")
    units = relationship("KontrakUnit", back_populates="kontrak", cascade="all, delete-orphan", order_by="KontrakUnit.urutan")
    berita_acara = relationship("BeritaAcara", back_populates="kontrak", cascade="all, delete-orphan")

class KontrakUnit(Base):
    __tablename__ = "kontrak_unit"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    no_kontrak = Column(String, ForeignKey("kontrak.no_kontrak", ondelete="CASCADE"))
    nama_unit = Column(String, nullable=False)
    urutan = Column(Integer, default=0)
    volume = Column(Float, default=0.0)

    # Material fields — satu kontrak bisa punya beberapa material via unit
    komoditi = Column(String)
    jenis_komoditi = Column(String)
    satuan = Column(String)
    tahun_panen = Column(String)
    deskripsi_produk = Column(String)

    kontrak = relationship("Kontrak", back_populates="units")


class Invoice(Base):
    __tablename__ = "invoice"
    
    no_invoice = Column(String, primary_key=True, index=True)
    no_kontrak = Column(String, ForeignKey("kontrak.no_kontrak"))
    tanggal_transaksi = Column(Date, nullable=False)
    status_invoice = Column(String, default="Unpaid")
    pph_22_persen = Column(Float, default=0.0)
    
    nama_unit = Column(String, nullable=True)
    no_ba = Column(String, ForeignKey("berita_acara.no_ba"), nullable=True)

    # Calculated Fields
    jumlah_pembayaran = Column(Float, default=0.0)
    # Volume fisik invoice (isi manual) — acuan Volume Invoice & default volume DO
    volume = Column(Float, nullable=True)
    terbilang_invoice = Column(String)
    superman = Column(String, nullable=True)

    # SAP fields — disimpan di invoice jika DO belum dibuat (alur invoice-first)
    kontrak_sap = Column(String, nullable=True)
    so_sap = Column(String, nullable=True)
    do_sap = Column(String, nullable=True)
    billing_sap = Column(String, nullable=True)
    link_deklarasi_penerimaan = Column(String, nullable=True)
    # Salinan data kontrak saat invoice dibuat — dokumen turunan tidak berubah saat kontrak diedit
    kontrak_snapshot = Column(JSON, nullable=True)

    kontrak = relationship("Kontrak", back_populates="invoices")
    berita_acara = relationship("BeritaAcara", back_populates="invoice", foreign_keys=[no_ba])
    pembayaran = relationship("Pembayaran", back_populates="invoice", cascade="all, delete-orphan")
    delivery_orders = relationship("DeliveryOrder", back_populates="invoice", cascade="all, delete-orphan")


class Pembayaran(Base):
    __tablename__ = "pembayaran"

    no_pembayaran = Column(String, primary_key=True, index=True)
    no_invoice = Column(String, ForeignKey("invoice.no_invoice"))
    tanggal_pembayaran = Column(Date, nullable=False)
    nominal_transfer = Column(Float, default=0.0)
    is_pph_disetor = Column(String, default="false")
    selisih = Column(Float, default=0.0)
    superman = Column(String, nullable=True)

    invoice = relationship("Invoice", back_populates="pembayaran")
    delivery_order = relationship("DeliveryOrder", back_populates="pembayaran", uselist=False)


class DeliveryOrder(Base):
    __tablename__ = "delivery_order"
    
    no_do = Column(String, primary_key=True, index=True)
    no_invoice = Column(String, ForeignKey("invoice.no_invoice"))
    no_pembayaran = Column(String, ForeignKey("pembayaran.no_pembayaran"), nullable=True)
    no_ba = Column(String, ForeignKey("berita_acara.no_ba"), nullable=True)
    tanggal_do = Column(Date, nullable=False)
    kepada_unit = Column(String)
    alamat_unit = Column(String)
    tanggal_pembayaran = Column(Date, nullable=True)
    nominal_transfer = Column(Float, default=0.0)
    is_pph_disetor = Column(String, default="false")
    
    # New SAP Fields
    superman = Column(String, nullable=True)
    kontrak_sap = Column(String, nullable=True)
    so_sap = Column(String, nullable=True)
    do_sap = Column(String, nullable=True)
    billing_sap = Column(String, nullable=True)
    link_deklarasi_penerimaan = Column(String, nullable=True)
    link_berita_acara_serah_terima = Column(String, nullable=True)
    
    rencana_pengambilan = Column(Date, nullable=True)
    
    # Calculated Fields
    selisih = Column(Float, default=0.0)
    volume_do = Column(Float, default=0.0)
    
    invoice = relationship("Invoice", back_populates="delivery_orders")
    pembayaran = relationship("Pembayaran", back_populates="delivery_order")
    berita_acara = relationship("BeritaAcara", back_populates="delivery_orders", foreign_keys=[no_ba])


class BeritaAcara(Base):
    __tablename__ = "berita_acara"

    no_ba = Column(String, primary_key=True, index=True)
    no_kontrak = Column(String, ForeignKey("kontrak.no_kontrak", ondelete="CASCADE"), nullable=False)
    # Normal flow: many pickup BAs may reference the same issued DO.
    no_do = Column(String, ForeignKey("delivery_order.no_do"), nullable=True, index=True)
    tanggal_ba = Column(Date, nullable=False)
    bulan_buku = Column(Date, nullable=True)  # periode pembukuan (biasanya ≠ bulan tanggal BA)
    volume_ba = Column(Float, default=0.0)
    harga_satuan = Column(Float, default=0.0)  # harga komoditi saat transaksi (payung)
    nama_unit = Column(String, nullable=True)
    komoditi = Column(String, nullable=True)
    deskripsi = Column(String, nullable=True)
    link_berita_acara = Column(String, nullable=True)
    status = Column(String, default="Draft")  # Draft | Selesai | Ter-invoice

    kontrak = relationship("Kontrak", back_populates="berita_acara")
    invoice = relationship("Invoice", back_populates="berita_acara", foreign_keys="Invoice.no_ba", uselist=False)
    delivery_orders = relationship("DeliveryOrder", back_populates="berita_acara", foreign_keys="DeliveryOrder.no_ba")


class LaporanBypass(Base):
    __tablename__ = "laporan_bypass"
    
    id = Column(Integer, primary_key=True, index=True)
    unit = Column(String)
    komoditi = Column(String)
    tanggal = Column(Date, nullable=False)
    nominal = Column(Float, default=0.0)
    pembeli = Column(String)
    deskripsi = Column(String)
    volume = Column(Float, default=0.0)
    satuan = Column(String, default="Kg")
    
    # Optional SAP fields
    superman = Column(String, nullable=True)
    kontrak_sap = Column(String, nullable=True)
    so_sap = Column(String, nullable=True)
    do_sap = Column(String, nullable=True)
    billing_sap = Column(String, nullable=True)
    link_deklarasi_penerimaan = Column(String, nullable=True)


class DocumentUpload(Base):
    __tablename__ = "document_upload"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    entity_type = Column(String, nullable=False, index=True)
    entity_id = Column(String, nullable=False, index=True)
    doc_type = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    storage_path = Column(String, nullable=True)
    web_url = Column(String, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())


class StokLedger(Base):
    __tablename__ = "stok_ledger"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    tanggal = Column(Date, nullable=False, index=True)
    unit = Column(String, nullable=False, index=True)
    jenis_material = Column(String, nullable=False, index=True)
    volume = Column(Float, nullable=False, default=0.0)
    satuan = Column(String, nullable=False, default="Kg")
    arah = Column(String, nullable=False)  # MASUK | KELUAR
    sumber = Column(String, nullable=False, default="manual")  # manual | do
    referensi_id = Column(String, nullable=True, index=True)
    catatan = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KontakPajak(Base):
    """Personil pajak tujuan WhatsApp saat invoice terbit (minta faktur pajak)."""
    __tablename__ = "kontak_pajak"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nama = Column(String, nullable=False)
    no_wa = Column(String, nullable=False)  # format internasional tanpa '+', mis. 6281234567890
    keterangan = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class McpKlien(Base):
    """Aplikasi Claude yang mendaftar lewat OAuth (dynamic client registration)."""
    __tablename__ = "mcp_klien"

    client_id = Column(String, primary_key=True)
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class McpToken(Base):
    """Sesi login, kode, dan token OAuth konektor Claude. Nilai token hanya disimpan sebagai hash."""
    __tablename__ = "mcp_token"

    token_hash = Column(String, primary_key=True)
    jenis = Column(String, nullable=False)  # login | code | access | refresh
    client_id = Column(String, ForeignKey("mcp_klien.client_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    grant_id = Column(String, nullable=True, index=True)
    data = Column(JSON, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)


class McpUsulan(Base):
    """Usulan perubahan data dari Claude. Baru tersimpan ke data transaksi setelah disetujui di aplikasi."""
    __tablename__ = "mcp_usulan"

    id = Column(String, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    pengusul = Column(String, nullable=False)
    jenis = Column(String, nullable=False)
    mode = Column(String, nullable=False)  # baru | koreksi
    kunci = Column(String, nullable=True)
    alasan = Column(String, nullable=False)
    data = Column(JSON, nullable=False)
    sebelum = Column(JSON, nullable=True)
    sesudah = Column(JSON, nullable=False)
    dampak = Column(JSON, nullable=False)
    status = Column(String, nullable=False, default="menunggu", index=True)  # menunggu | disetujui | ditolak
    diputuskan_oleh = Column(String, nullable=True)
    diputuskan_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
