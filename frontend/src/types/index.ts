// ============================================================
// Union / Enum Types
// ============================================================

export type KontrakStatus = 'Draft' | 'Active'
export type TipeAlur = 'STANDAR' | 'PAYUNG_BA'
export type BAStatus = 'Draft' | 'Selesai' | 'Ter-invoice'
export type InvoiceStatus = 'Unpaid' | 'Paid'
export type Satuan = 'Kg' | 'EA'
export type PpnStatus = 'true' | 'false'
export type PphStatus = 'true' | 'false'
export type PphDisetorStatus = 'true' | 'false'

export type SapField =
  | 'superman'
  | 'kontrak_sap'
  | 'so_sap'
  | 'do_sap'
  | 'billing_sap'
  | 'link_deklarasi_penerimaan'
  | 'link_berita_acara_serah_terima'

export type DocumentEntityType = 'kontrak' | 'invoice' | 'do' | 'bypass' | 'ba'
export type DocumentDocType =
  | 'kontrak'
  | 'invoice'
  | 'kuitansi'
  | 'rekening_koran'
  | 'faktur_pajak'
  | 'do'
  | 'deklarasi'
  | 'berita_acara' // BA Serah Terima Barang (biasanya di DO) — unit
  | 'ba_panen' // legacy — file lama; UI baru pakai berita_acara

export type DocumentResponsibility = 'regional' | 'unit'

// ============================================================
// Entity Interfaces — matching backend models.py / schemas.py
// ============================================================

export interface KontrakUnit {
  id: number
  no_kontrak: string
  nama_unit: string
  urutan: number
  volume: number
  komoditi?: string | null
  jenis_komoditi?: string | null
  satuan?: string | null
  tahun_panen?: string | null
  deskripsi_produk?: string | null
}

export interface Kontrak {
  no_kontrak: string
  tanggal_kontrak: string // date
  status: string
  pembeli: string | null
  nama_direktur: string | null
  alamat_pembeli: string | null
  komoditi: string | null
  jenis_komoditi: string | null
  satuan: string | null
  tahun_panen: string | null
  kebun_produsen: string | null
  simbol: string | null
  packaging: string | null
  deskripsi_produk: string | null
  mutu: string | null
  pelabuhan_muat: string | null
  volume: number
  harga_satuan: number
  premi: number
  is_ppn: string
  ppn_persen: number
  is_pph: string
  pph_persen: number
  alamat_produksi: string | null
  chop: string | null
  pack_qty: number
  banyaknya_bale_karung: number
  no_kav_chop: string | null
  kondisi_penyerahan: string | null
  waktu_penyerahan: string | null
  penyerahan_hari: number
  lama_pembayaran_hari: number
  levering: string | null
  catatan: string | null
  no_reff: string | null
  bid_offer_nomor: string | null
  pemilik_komoditas: string | null
  penjual: string | null
  pembayaran_metode: string | null
  pembayaran_cara: string | null
  pembayaran_bank: string | null
  pembayaran_atas_nama: string | null
  pembayaran_rek_no: string | null
  syarat_syarat: string | null
  dasar_ketentuan: string | null
  lokasi: string | null
  tipe_alur?: TipeAlur | string
  // Computed
  nilai_transaksi: number
  nominal_ppn: number
  jatuh_tempo_pembayaran: string | null
  terbilang: string | null
  units?: KontrakUnit[]
  peringatan_sap?: string | null
}

export interface KontrakRevisi {
  id: number
  actor: string
  created_at: string
  changes: Record<string, [unknown, unknown]>
}

export interface Invoice {
  no_invoice: string
  no_kontrak: string
  tanggal_transaksi: string // date
  status_invoice: string
  pph_22_persen: number
  nama_unit: string | null
  no_ba?: string | null
  // Computed
  jumlah_pembayaran: number
  /** Volume fisik invoice (manual) — acuan laporan & default volume DO */
  volume?: number | null
  terbilang_invoice: string | null
  superman?: string | null
  // Joined relation
  kontrak?: Kontrak
}

export interface Pembayaran {
  no_pembayaran: string
  no_invoice: string
  tanggal_pembayaran: string
  nominal_transfer: number
  is_pph_disetor: string
  selisih: number
  superman?: string | null
  no_do?: string | null
  warning?: string | null
}

export interface PembayaranInput {
  no_pembayaran?: string
  no_invoice: string
  tanggal_pembayaran: string
  nominal_transfer: number
  is_pph_disetor?: string
}

export interface DeliveryOrder {
  no_do: string
  no_invoice: string
  no_pembayaran?: string | null
  tanggal_do: string // date
  kepada_unit: string | null
  alamat_unit: string | null
  tanggal_pembayaran: string | null
  nominal_transfer: number
  is_pph_disetor: string
  rencana_pengambilan: string | null
  no_ba?: string | null
  // SAP fields
  superman: string | null
  kontrak_sap: string | null
  so_sap: string | null
  do_sap: string | null
  billing_sap: string | null
  link_deklarasi_penerimaan: string | null
  link_berita_acara_serah_terima: string | null
  // Computed
  selisih: number
  volume_do: number
  // Joined
  invoice?: Invoice
}

export interface BeritaAcara {
  no_ba: string
  no_kontrak: string
  no_do?: string | null
  tanggal_ba: string
  bulan_buku: string | null
  volume_ba: number
  harga_satuan: number
  nama_unit?: string | null
  komoditi?: string | null
  deskripsi?: string | null
  link_berita_acara?: string | null
  status: BAStatus | string
}

export interface BAAvailable {
  no_ba: string
  tanggal_ba: string | null
  bulan_buku: string | null
  volume_ba: number
  harga_satuan: number
  nama_unit?: string | null
  komoditi?: string | null
  status: string
  siap_invoice?: boolean
}

export interface LaporanBypass {
  id: number
  unit: string | null
  komoditi: string | null
  tanggal: string
  nominal: number
  pembeli: string | null
  deskripsi: string | null
  volume: number
  satuan: string
  superman: string | null
  kontrak_sap: string | null
  so_sap: string | null
  do_sap: string | null
  billing_sap: string | null
  link_deklarasi_penerimaan: string | null
}

// ============================================================
// Laporan Row (from GET /api/laporan)
// ============================================================

export interface SupermanDocRequirement {
  label: string
  entity_type: string
  entity_id: string
  doc_type: string
  uploaded: boolean
  required?: boolean
  file_name?: string | null
  upload_hint?: string | null
}

export interface LaporanRow {
  Row_ID?: string
  Row_Type?: 'REALISASI' | 'RENCANA' | 'PEMBAYARAN' | 'INVOICE' | 'KONTRAK' | 'BYPASS'
  Report_Date?: string
  Reporting_Warnings?: string[]
  Volume_Pengambilan_Invoice?: number
  Volume_DO_Dokumen?: number
  No_DO: string
  No_Pembayaran?: string
  No_Invoice: string
  No_Kontrak: string
  Unit: string
  Komoditi: string
  Satuan: string
  Billing_Date: string
  Tanggal_Transfer: string
  Jumlah_Transfer: number
  Pelunasan: number
  Mitra_Pembeli: string
  Deskripsi_Produk: string
  Jumlah_Invoice: number
  Harga_Satuan: number
  Volume_Invoice: number
  Jumlah_DO: number
  /** Total BA selesai terkait invoice/DO; berulang antar-DO, null jika belum tercatat. */
  Volume_Pengambilan?: number | null
  Outstanding_Pengambilan?: number
  /** Total volume semua DO terbit pada invoice, untuk acuan outstanding. */
  Volume_DO_Invoice?: number
  PPN_Persen?: number
  PPh_Persen?: number
  Pendapatan_Pokok: number
  Pendapatan_Setelah_PPN: number
  DPP_Pokok: number
  Pajak_PPN: number
  PPh_Nominal: number
  PPh_Setor: string
  Kewajiban_Pembayaran: number
  Sisa_Pembayaran: number
  Sisa_Volume: number
  Bulan_Buku: string
  /** Periode pembukuan lengkap YYYY-MM-DD; dipakai untuk filter lintas tahun. */
  Raw_Bulan_Buku?: string
  No_BA?: string
  Tanggal_BA?: string
  Rencana_Pengambilan: string
  Raw_Date: string
  Superman: string
  Kontrak_SAP: string
  SO_SAP: string
  DO_SAP: string
  Billing: string
  Link_Deklarasi_Penerimaan: string
  Link_Berita_Acara_Serah_Terima: string
  Dokumen_Superman?: SupermanDocRequirement[]
  Dokumen_Superman_Siap?: boolean
}

/** Dimensi pengelompokan rekap Laporan */
export type LaporanRekapDimension = 'komoditi' | 'produk' | 'unit' | 'pembeli' | 'bulan'

/** Satu baris rekap Laporan (nilai penjualan sebelum PPN) */
export interface LaporanRekapRow {
  key: string
  label: string
  /** Penjualan = realisasi BA + rencana DO + bypass */
  sales: number
  /** Bagian penjualan yang masih rencana DO (belum BA) */
  salesRencana: number
  salesKg: number
  salesEa: number
  volumeKg: number
  volumeEa: number
  cashIn: number
  transferCount: number
  /** Kurang bayar invoice terkait (null = data piutang belum dimuat) */
  shortfall: number | null
  unpaidInvoices: number
  pickupOutstandingKg: number
  pickupOutstandingEa: number
  /** Volume DO terbit per invoice (posisi saat ini) */
  doIssuedKg: number
  doIssuedEa: number
  /** Volume DO terlayani (BA selesai) per invoice */
  servedKg: number
  servedEa: number
  komoditiCount: number
}

/** Satu invoice (atau baris tunggal tanpa invoice) pada rincian Laporan */
export interface LaporanInvoiceGroup {
  key: string
  /** Baris acuan untuk detail: kejadian penjualan bila ada, selain itu pembayaran */
  main: LaporanRow
  rows: LaporanRow[]
  sales: number
  volume: number
  cashIn: number
  /** Total volume DO terbit & sisa belum diambil untuk invoice (posisi saat ini) */
  doIssued: number
  served: number
  outstanding: number
  salesDate: string
  cashDate: string
  sortDate: string
  rowTypes: string[]
  warnings: string[]
}

export type SapImportScope = 'billing' | 'delivery'
export type SapImportCell = string | number
export type SapImportField =
  | 'documentNumber' | 'localInvoice' | 'localDo' | 'salesOrder'
  | 'quantity' | 'unit' | 'unitPrice' | 'pricingUnit' | 'currency' | 'grossAmount'
  | 'netAmount' | 'vatAmount' | 'withholdingAmount'
  | 'documentDate' | 'pricingDate' | 'plannedGiDate' | 'actualGiDate'
  | 'billingDate' | 'giStatus' | 'billingStatus'
export type SapImportMapping = Partial<Record<SapImportField, number>>
export interface SapImportSheet {
  name: string
  rows: SapImportCell[][]
}
export interface SapFieldGuide {
  key: SapImportField
  label: string
  help: string
  aliases: string[]
}
export interface SapReconciliationCheck {
  label: string
  local: string
  sap: string
  state: 'match' | 'difference' | 'info' | 'pending'
  message?: string
}
export interface SapReconciliationResult {
  sourceRow: number
  documentNumber: string
  localInvoice: string
  localDo: string
  status: 'matched' | 'difference' | 'partial' | 'unmatched' | 'ambiguous' | 'invalid'
  message: string
  checks: SapReconciliationCheck[]
}

export interface DocumentUpload {
  id: number
  entity_type: DocumentEntityType
  entity_id: string
  doc_type: DocumentDocType
  file_name: string
  storage_path: string | null
  web_url: string
  uploaded_at: string | null
  file_exists?: boolean
}

export interface DocumentStatusResponse {
  configured: boolean
  mode: 'personal' | 'organizational' | 'pending_auth' | null
  auth_url: string | null
  redirect_uri: string | null
  doc_types: DocumentDocType[]
  entity_types: DocumentEntityType[]
}

export interface DocumentSlot {
  doc_type: DocumentDocType
  label: string
  uploaded: boolean
  file_exists?: boolean  // undefined = anggap ada (backend lama tidak kirim field ini)
  file_name: string | null
  web_url: string | null
  uploaded_at: string | null
  document_id: number | null
  required?: boolean
  entity_type?: DocumentEntityType | null
  entity_id?: string | null
  slot_key?: string | null
  responsibility?: DocumentResponsibility
}

export type DocumentPipelineSupermanStatus = 'done' | 'ready' | 'missing_docs' | 'none'

export interface DocumentPipelineSlot {
  slot_key: string
  label: string
  required: boolean
  entity_type: DocumentEntityType | null
  entity_id: string | null
  doc_type: DocumentDocType | null
  uploaded: boolean
  file_exists?: boolean
  file_name: string | null
  web_url: string | null
  uploaded_at: string | null
  document_id: number | null
  note?: string | null
  responsibility?: DocumentResponsibility
}

export interface DocumentPipelineRow {
  row_key: string
  no_kontrak: string
  no_invoice: string | null
  no_do: string | null
  no_ba: string | null
  unit: string | null
  komoditi: string | null
  pembeli: string | null
  tanggal: string | null
  /** Volume DO (volume_do) — acuan BA Serah Terima */
  volume?: number | null
  satuan?: string | null
  tipe_alur: string
  superman: string | null
  superman_status: DocumentPipelineSupermanStatus
  slots: DocumentPipelineSlot[]
  required_total: number
  required_uploaded: number
  missing_required: string[]
  is_complete: boolean
  regional_complete?: boolean
  unit_complete?: boolean
  missing_regional?: string[]
  missing_unit?: string[]
}

export interface DocumentUnitAgg {
  unit: string
  total: number
  complete: number
  incomplete: number
  missing_ba_st: number
  with_ba_panen: number
  pct: number
}

export interface DocumentPipelineSummary {
  total_rows: number
  complete: number
  incomplete: number
  incomplete_regional?: number
  incomplete_unit?: number
  missing_kontrak: number
  missing_invoice: number
  missing_do: number
  missing_deklarasi: number
  missing_faktur_pajak?: number
  missing_ba_serah_terima: number
  missing_superman: number
  with_ba_panen: number
  by_unit?: DocumentUnitAgg[]
}

export interface DocumentPipelineResponse {
  summary: DocumentPipelineSummary
  rows: DocumentPipelineRow[]
  units: string[]
  buyers?: string[]
  scope?: 'all' | 'unit'
}

export interface DocumentCompletenessSummary {
  total: number
  uploaded: number
  missing: number
}

export interface DocumentCompleteness {
  entity_type: DocumentEntityType
  entity_id: string
  display_label: string
  sublabel: string | null
  slots: DocumentSlot[]
  summary: DocumentCompletenessSummary
  related: DocumentCompleteness[]
}

export interface DocumentSummaryRow {
  entity_type: DocumentEntityType
  entity_id: string
  display_label: string
  sublabel: string | null
  total: number
  uploaded: number
  missing: number
  slots: DocumentSlot[]
}

export interface DocumentReference {
  entity_type: DocumentEntityType
  entity_id: string
  label: string
  sublabel: string | null
}

// ============================================================
// Dashboard Types
// ============================================================

export interface SapStats {
  missing_kontrak: number
  missing_so: number
  missing_do: number
  missing_billing: number
}

export interface DashboardSummary {
  reporting_warnings?: string[]
  total_kontrak: number
  total_invoice: number
  total_do: number
  total_pendapatan: number
  total_nilai_invoice: number
  total_cash_in: number
  total_volume_all: number
  total_volume_kg: number
  total_volume_butir: number
  sap_stats: SapStats
}

export interface ChartData {
  labels: string[]
  values: number[]
}

export interface BulananChart {
  labels: string[]
  pendapatan: number[]
  invoice: number[]
  cashin: number[]
  volume_kg: number[]
  volume_butir: number[]
}

export interface SapBulanan {
  labels: string[]
  missing_kontrak: number[]
  missing_so: number[]
  missing_do: number[]
  missing_billing: number[]
}

export interface DashboardCharts {
  komoditas: ChartData
  unit: ChartData
  bulanan: BulananChart
  sap_bulanan: SapBulanan
}

export interface DashboardResponse {
  summary: DashboardSummary
  charts: DashboardCharts
  available_years: number[]
  selected_year: number
  available_units: string[]
  selected_unit: string
  available_komoditas: string[]
  selected_komoditi: string
}

export interface DashboardFilters {
  year: number
  unit: string
  komoditi: string
}

// ============================================================
// Input Types (for forms)
// ============================================================

export interface KontrakInput {
  no_kontrak: string
  tanggal_kontrak: string
  status?: string
  pembeli?: string
  nama_direktur?: string
  alamat_pembeli?: string
  komoditi?: string
  jenis_komoditi?: string
  satuan?: string
  tahun_panen?: string
  kebun_produsen?: string
  simbol?: string
  packaging?: string
  deskripsi_produk?: string
  mutu?: string
  pelabuhan_muat?: string
  volume?: number
  harga_satuan?: number
  premi?: number
  is_ppn?: string
  ppn_persen?: number
  is_pph?: string
  pph_persen?: number
  alamat_produksi?: string
  chop?: string
  pack_qty?: number
  banyaknya_bale_karung?: number
  no_kav_chop?: string
  kondisi_penyerahan?: string
  waktu_penyerahan?: string
  penyerahan_hari?: number
  lama_pembayaran_hari?: number
  levering?: string
  catatan?: string
  no_reff?: string
  bid_offer_nomor?: string
  pemilik_komoditas?: string
  penjual?: string
  pembayaran_metode?: string
  pembayaran_cara?: string
  pembayaran_bank?: string
  pembayaran_atas_nama?: string
  pembayaran_rek_no?: string
  syarat_syarat?: string
  dasar_ketentuan?: string
  lokasi?: string
  tipe_alur?: TipeAlur | string
  units?: { nama_unit: string; volume?: number; komoditi?: string; jenis_komoditi?: string; satuan?: string; tahun_panen?: string; deskripsi_produk?: string }[]
}

export interface InvoiceInput {
  no_invoice: string
  no_kontrak: string
  tanggal_transaksi: string
  status_invoice?: string
  pph_22_persen?: number
  no_ba?: string
  jumlah_pembayaran?: number
  volume?: number
  nama_unit?: string
}

export interface BeritaAcaraInput {
  no_ba: string
  no_kontrak: string
  no_do?: string | null
  tanggal_ba: string
  bulan_buku?: string
  volume_ba: number
  harga_satuan: number
  nama_unit?: string
  komoditi?: string
  deskripsi?: string
  link_berita_acara?: string
  status?: string
}

export interface DeliveryOrderInput {
  no_do: string
  no_pembayaran: string
  no_invoice?: string
  tanggal_do: string
  kepada_unit?: string
  alamat_unit?: string
  rencana_pengambilan?: string | null
  no_ba?: string
  volume_do?: number
}

export interface BypassInput {
  Unit?: string
  Komoditi?: string
  Tanggal?: string
  Volume?: number
  Satuan?: string
  Nominal?: number
  Pembeli?: string
  Deskripsi?: string
}

export interface SapUpdateInput {
  No_DO: string
  Superman?: string
  Kontrak_SAP?: string
  SO_SAP?: string
  DO_SAP?: string
  Billing?: string
  Link_Deklarasi_Penerimaan?: string
  Link_Berita_Acara_Serah_Terima?: string
}

// ============================================================
// Kontrak Trace (dari GET /api/kontrak/trace)
// ============================================================

export type PaymentStatus = 'LUNAS' | 'SEBAGIAN' | 'BELUM'

export interface TracePembayaran {
  no_pembayaran: string
  tanggal_pembayaran: string | null
  nominal_transfer: number
  selisih: number
  is_pph_disetor: string
  no_do: string | null
  status_do: string
}

export interface TraceDO {
  no_do: string
  no_pembayaran?: string | null
  tanggal_do: string | null
  tanggal_pembayaran: string | null
  rencana_pengambilan: string | null
  kepada_unit: string | null
  nominal_transfer: number
  volume_do: number
  selisih: number
  is_pph_disetor: string
}

export interface TraceInvoice {
  no_invoice: string
  tanggal_transaksi: string | null
  nama_unit: string | null
  jumlah_pembayaran: number
  kewajiban: number
  total_terbayar: number
  sisa_pembayaran: number
  persen_terbayar: number
  payment_status: PaymentStatus
  jumlah_record_pembayaran?: number
  jumlah_do: number
  pembayaran?: TracePembayaran[]
  delivery_orders: TraceDO[]
}

export interface KontrakTraceSummary {
  volume_pengambilan?: number
  total_nilai: number
  total_terbayar: number
  sisa_pembayaran: number
  persen_terbayar: number
  total_volume: number
  total_volume_do: number
  sisa_volume: number
  persen_volume: number
  jumlah_invoice: number
  jumlah_do: number
  overall_status: PaymentStatus
}

export interface KontrakTrace {
  document_flow?: DocumentFlow
  no_kontrak: string
  tanggal_kontrak: string | null
  jatuh_tempo_pembayaran: string | null
  pembeli: string | null
  komoditi: string | null
  satuan: string | null
  nilai_transaksi: number
  volume: number
  kebun_produsen: string | null
  summary: KontrakTraceSummary
  invoices: TraceInvoice[]
}

export interface DocumentFlowNode {
  unit_price?: number | null
  id: string
  kind: 'KONTRAK' | 'BA' | 'INVOICE' | 'PEMBAYARAN' | 'DO'
  number: string
  date: string | null
  status: string
  volume: number
  amount: number
}

export interface DocumentFlow {
  mode: 'STANDAR' | 'PAYUNG_BA'
  nodes: DocumentFlowNode[]
  edges: { source: string; target: string }[]
  warnings: string[]
}

export interface PiutangRow {
  row_key: string
  no_kontrak: string
  no_invoice: string
  mitra: string
  komoditi: string | null
  unit: string | null
  tanggal_invoice: string | null
  jumlah_pembayaran: number
  total_dibayar_efektif: number
  piutang_pokok: number
  piutang_pph_belum_setor: number
  kategori: string[]
  is_pph_kontrak: string
  jumlah_termin_pph_belum_setor: number
  superman: string | null
}

export interface PiutangMitraAgg {
  mitra: string
  jumlah_invoice: number
  total_piutang_pokok: number
  total_piutang_pph_belum_setor: number
}

export interface PiutangSummary {
  total_invoice_outstanding: number
  total_piutang_pokok: number
  total_piutang_pph_belum_setor: number
  jumlah_invoice_pokok: number
  jumlah_invoice_pph_belum_setor: number
  jumlah_mitra_terdampak: number
  by_mitra: PiutangMitraAgg[]
}

export interface PiutangResponse {
  summary: PiutangSummary
  rows: PiutangRow[]
  mitra: string[]
}

// ============================================================
// Stok
// ============================================================

export interface StokLedgerEntry {
  id: number
  tanggal: string
  unit: string
  jenis_material: string
  volume: number
  satuan: string
  arah: 'MASUK' | 'KELUAR'
  sumber: 'manual' | 'do'
  referensi_id: string | null
  catatan: string | null
  created_at: string | null
}

export interface StokSaldo {
  unit: string
  jenis_material: string
  satuan: string
  saldo: number
}

export interface StokInput {
  tanggal: string
  unit: string
  jenis_material: string
  volume: number
  satuan: string
  catatan?: string
}

// ============================================================
// Auth
// ============================================================

export type UserRole = 'admin' | 'staff' | 'tamu' | 'integrasi'

export interface User {
  id: number
  username: string
  nama_lengkap: string
  jabatan?: string | null
  role: UserRole
  is_active: boolean
}

export interface SupermanCredentialHint {
  username: string
  password_length: number
  password_from_b64?: boolean
}

export interface SupermanStatus {
  configured: boolean
  session_exists: boolean
  session_valid: boolean
  session_path: string
  base_url: string
  headless: boolean
  credential_hint?: SupermanCredentialHint
  captcha_hint?: string | null
}

/** Hasil GET /api/superman/debug/connectivity */
export interface SupermanConnectivity {
  ok: boolean
  stage?: string
  url?: string
  error_type?: string
  error?: string
  elapsed_s?: number
  hint?: string
  has_login_form?: boolean
  has_captcha_img?: boolean
}

export interface SupermanCaptchaChallenge {
  challenge_id: string
  image_base64: string
  mime_type: string
}

export interface SupermanCaptchaVerifyResult {
  ok: boolean
  session_valid?: boolean
  error?: string
  failure_kind?: 'captcha' | 'credentials' | 'lockout' | 'unknown'
  credential_hint?: SupermanCredentialHint
  challenge_id?: string
  image_base64?: string
  mime_type?: string
}

export interface SupermanAgentInfo {
  agent_id: string
  name: string
  username?: string
  user_id?: number
  hostname?: string
  last_seen?: number
  age_seconds?: number
  version?: string
}

export interface SupermanAgentStatus {
  online: boolean
  online_count: number
  mine_online?: boolean
  user_id?: number | null
  ttl_seconds: number
  agents: SupermanAgentInfo[]
  all_online_count?: number
  hint?: string
}

export interface SupermanDeklarasiJobStart {
  job_id: string
  no_invoice?: string
  no_pembayaran?: string
  executor?: 'server' | 'agent'
  message?: string
}

export interface SupermanDeklarasiProgress {
  job_id: string
  no_invoice?: string
  no_pembayaran?: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  percent: number
  stage: string
  executor?: 'server' | 'agent'
  agent_id?: string
  result?: SupermanDeklarasiResult
  error?: string
}

export interface SupermanDeklarasiResult {
  ok: boolean
  partial?: boolean
  recoverable?: boolean
  recovered?: boolean
  warning?: string
  no_invoice?: string
  no_pembayaran?: string
  no_do?: string
  no_kontrak: string
  jenis_form: string
  pph_nominal: number
  total_sppn: number
  support_doc: string
  superman_url: string
  message: string
  sppb_no?: string | null
  sppn_no?: string | null
  sppb_total?: number | null
  sppn_jumlah?: number | null
  tanggal?: string | null
  spp_id?: number | null
  superman_saved?: string
}

export interface AuthState {
  token: string | null
  user: User | null
}

// ============================================================
// Notification
// ============================================================

export type NotificationType = 'success' | 'error' | 'info' | 'warning'

export interface Notification {
  id: string
  message: string
  type: NotificationType
}

// ============================================================
// Nav Item (sidebar)
// ============================================================

export interface NavItem {
  label: string
  to?: string
  icon: string // lucide icon name
  children?: NavItem[]
}

/** Personil pajak tujuan WhatsApp (permintaan faktur pajak saat invoice terbit). */
export interface KontakPajak {
  id: number
  nama: string
  /** Format internasional tanpa '+', mis. 6281234567890 */
  no_wa: string
  keterangan?: string | null
}

export interface KontakPajakInput {
  nama: string
  no_wa: string
  keterangan?: string | null
}
// Tax assessment is separate from posted invoice amounts and deposit evidence.
export interface TaxSettings {
  pph22_agri_eligible: boolean
  role: 'unknown' | 'industry_exporter' | 'trader' | 'government' | 'designated'
  industrial_use: boolean
  domestic: boolean
  tax_identity_confirmed: boolean
  seller_pkp_confirmed: boolean
  bhpt_election_confirmed: boolean
  vat_scheme: 'unknown' | 'general_nonluxury' | 'bhpt_specific' | 'exempt_sugar' | 'exempt_livestock'
  manufacturing: 'unknown' | 'unprocessed' | 'processed'
  specification_confirmed: boolean
}
export interface TaxProfile {
  kind: 'partner' | 'product'
  source_key: string
  label: string
  verified: boolean
  effective_from: string
  effective_until: string | null
  evidence: string
  settings: TaxSettings
  revision: number
}
export interface TaxSource {
  no_invoice: string
  no_kontrak: string
  partner: string
  product: string
  partner_key: string
  product_key: string
  reference_date: string
  price_before_vat: number
  ambiguous_product: boolean
  stored_vat_rate: number
  stored_pph_rate: number
  basis_note: string
}
export interface TaxResult {
  rule_version: string
  status: 'review' | 'automatic' | 'manual'
  vat_scheme: string | null
  vat_rate: number | null
  statutory_vat_rate: number | null
  fiscal_dpp: number | null
  vat_amount: number | null
  pph_type: string | null
  pph_rate: number | null
  pph_amount: number | null
  collector: string | null
  legal_basis: string[]
  warnings: string[]
}
export interface TaxDecision {
  mode: 'automatic' | 'manual'
  result: TaxResult
  automatic_snapshot: TaxResult
  source_snapshot: TaxSource
  reason: string
  actor: string
  revision: number
  updated_at: string
}
export interface TaxRow {
  source: TaxSource
  result: TaxResult
  automatic: TaxResult
  decision: TaxDecision | null
  changed_since_decision: boolean
}
export interface TaxResponse {
  rule_version: string
  legal_sources: Record<string, string>
  profiles: TaxProfile[]
  rows: TaxRow[]
}
export interface TaxAuditEntry {
  id: number
  actor: string
  action: string
  reason: string
  created_at: string
  before: unknown
  after: unknown
}
export interface TaxStore {
  data: TaxResponse | null
  loading: boolean
  error: string | null
  fetch: () => Promise<void>
  saveProfile: (body: TaxProfile & { reason: string }) => Promise<void>
  saveDecision: (body: TaxDecisionInput) => Promise<void>
}
export interface TaxDecisionInput {
  no_invoice: string
  revision: number
  mode: 'automatic' | 'manual'
  reason: string
  manual?: {
    vat_scheme: 'general_nonluxury' | 'bhpt_specific' | 'exempt' | 'other'
    vat_rate: number
    pph_type: 'PPh 22' | 'Tidak dipungut' | 'Lainnya'
    pph_rate: number
    legal_basis: string
  }
}
export interface TransactionTaxInput {
  partner?: string | null
  commodity?: string | null
  material?: string | null
  date?: string | null
  isVat?: string | null
  vatRate?: number | null
  isWithholding?: string | null
  withholdingRate?: number | null
  priceBeforeVat?: number | null
  multipleMaterials?: boolean
  document: 'contract' | 'invoice'
}
export interface TransactionTaxConclusion {
  category: string
  indications: string[]
  vat: string
  withholding: string
  vatAmount: number | null
  withholdingAmount: number | null
  notes: string[]
  references: { label: string; url: string }[]
}

// ── Tren harga bulanan (GET /api/laporan/harga-bulanan) ──
export interface HargaBulananPoint {
  bulan: string // YYYY-MM
  harga_rata: number | null
  harga_min: number | null
  harga_max: number | null
  volume: number
  jumlah_transaksi: number
}

export interface HargaBulananSeries {
  key: string
  komoditi: string
  material: string
  satuan: string
  points: HargaBulananPoint[]
}

export interface HargaTransaksi {
  tanggal: string
  bulan: string
  komoditi: string
  material: string
  satuan: string
  harga_satuan: number
  volume: number
  sumber: 'Kontrak' | 'BA'
  referensi: string
  no_kontrak: string
  pembeli: string
}

export interface HargaBulananResponse {
  months: string[]
  series: HargaBulananSeries[]
  transaksi: HargaTransaksi[]
}

export type StatusUsulanClaude = 'menunggu' | 'disetujui' | 'ditolak' | 'kedaluwarsa'

export type NilaiUsulan = string | number | boolean | null | undefined | Record<string, string | number | null>[]

export interface UsulanClaude {
  id: string
  jenis: string
  label: string
  mode: 'baru' | 'koreksi'
  nomor: string | null
  alasan: string
  pengusul: string
  status: StatusUsulanClaude
  perubahan: { kolom: string; sebelum: NilaiUsulan; sesudah: NilaiUsulan; diusulkan: boolean }[]
  dampak_lain: string[]
  peringatan: string[]
  diputuskan_oleh: string | null
  diputuskan_at: string | null
  created_at: string
  expires_at: string
}
