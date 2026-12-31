import { lazy, Suspense } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { AppLayout } from '@/components/layout/AppLayout'
import { LoadingSkeleton } from '@/components/common/LoadingSkeleton'
import { Toast } from '@/components/common/Toast'
import { CommandPalette } from '@/components/common/CommandPalette'
import { ProtectedRoute } from '@/components/auth/ProtectedRoute'

const LoginPage = lazy(() => import('@/pages/LoginPage'))
const Dashboard = lazy(() => import('@/pages/Dashboard'))
const KontrakPage = lazy(() => import('@/pages/KontrakPage'))
const InvoicePage = lazy(() => import('@/pages/InvoicePage'))
const PembayaranPage = lazy(() => import('@/pages/PembayaranPage'))
const DOPage = lazy(() => import('@/pages/DOPage'))
const LaporanPage = lazy(() => import('@/pages/LaporanPage'))
const HargaPage = lazy(() => import('@/pages/HargaPage'))
const PiutangPage = lazy(() => import('@/pages/PiutangPage'))
const BypassPage = lazy(() => import('@/pages/BypassPage'))
const BAPage = lazy(() => import('@/pages/BAPage'))
const RepoKontrak = lazy(() => import('@/pages/RepoKontrak'))
const RepoInvoice = lazy(() => import('@/pages/RepoInvoice'))
const RepoPembayaran = lazy(() => import('@/pages/RepoPembayaran'))
const RepoDO = lazy(() => import('@/pages/RepoDO'))
const TraceKontrak = lazy(() => import('@/pages/TraceKontrak'))
const DocMonitorPage = lazy(() => import('@/pages/DocMonitorPage'))
const UnitDocPage = lazy(() => import('@/pages/UnitDocPage'))
const StokPage = lazy(() => import('@/pages/StokPage'))
const PersetujuanPage = lazy(() => import('@/pages/PersetujuanPage'))
const UsersPage = lazy(() => import('@/pages/UsersPage'))

export default function App() {
  return (
    <Suspense fallback={<div className="p-5"><LoadingSkeleton rows={4} /></div>}>
      <Routes>
        {/* Publik */}
        <Route path="/login" element={<LoginPage />} />

        {/* Semua user yang sudah login */}
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/kontrak" element={<KontrakPage />} />
            <Route path="/invoice" element={<InvoicePage />} />
            <Route path="/pembayaran" element={<PembayaranPage />} />
            <Route path="/delivery-order" element={<DOPage />} />
            <Route path="/laporan" element={<LaporanPage />} />
            <Route path="/tren-harga" element={<HargaPage />} />
            <Route path="/pajak" element={<Navigate to="/kontrak" replace />} />
            <Route path="/piutang" element={<PiutangPage />} />
            <Route path="/bypass" element={<BypassPage />} />
            <Route path="/berita-acara" element={<BAPage />} />
            {/* Satu menu Dokumen: pantau rantai + upload (alias path lama tetap jalan) */}
            <Route path="/upload" element={<DocMonitorPage />} />
            <Route path="/pantau-dokumen" element={<DocMonitorPage />} />
            <Route path="/dokumen-unit" element={<UnitDocPage />} />
            <Route path="/stok" element={<StokPage />} />
            <Route path="/repo/kontrak" element={<RepoKontrak />} />
            <Route path="/repo/invoice" element={<RepoInvoice />} />
            <Route path="/repo/pembayaran" element={<RepoPembayaran />} />
            <Route path="/repo/do" element={<RepoDO />} />
            <Route path="/kontrak-trace" element={<TraceKontrak />} />

            <Route path="/persetujuan" element={<PersetujuanPage />} />
            <Route path="/persetujuan/:id" element={<PersetujuanPage />} />

            {/* Admin only */}
            <Route element={<ProtectedRoute requireAdmin />}>
              <Route path="/users" element={<UsersPage />} />
            </Route>
          </Route>
        </Route>
      </Routes>
      <Toast />
      <CommandPalette />
    </Suspense>
  )
}
