import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Check, Copy, RefreshCw, ShieldCheck, TriangleAlert, X } from 'lucide-react'
import { FilterToolbar, ListPanel, PageHeader, PageShell, StatPills, StatusPill } from '@/components/patterns'
import type { StatusPillTone } from '@/components/patterns/StatusPill'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { client } from '@/lib/client'
import { formatDate, formatNumberDec } from '@/lib/utils'
import { useAppStore } from '@/store/appStore'
import type { NilaiUsulan, StatusUsulanClaude, UsulanClaude } from '@/types'

const STATUS: Record<StatusUsulanClaude, { label: string; tone: StatusPillTone }> = {
  menunggu: { label: 'Menunggu', tone: 'warning' },
  disetujui: { label: 'Tersimpan', tone: 'success' },
  ditolak: { label: 'Ditolak', tone: 'danger' },
  kedaluwarsa: { label: 'Kedaluwarsa', tone: 'neutral' },
}

const SINGKATAN = new Set(['do', 'ba', 'sap', 'so', 'ppn', 'pph', 'pic'])

const LABEL: Record<string, string> = { is_ppn: 'Kena PPN', is_pph: 'Kena PPh', is_pph_disetor: 'PPh sudah disetor', units: 'Unit' }

function namaKolom(kolom: string): string {
  if (LABEL[kolom]) return LABEL[kolom]
  const teks = kolom
    .split('_')
    .map((kata) => (SINGKATAN.has(kata) ? kata.toUpperCase() : kata))
    .join(' ')
  return teks.charAt(0).toUpperCase() + teks.slice(1)
}

function nilaiTeks(nilai: NilaiUsulan): string {
  if (nilai === null || nilai === undefined || nilai === '') return '—'
  if (nilai === true || nilai === 'true') return 'Ya'
  if (nilai === false || nilai === 'false') return 'Tidak'
  if (typeof nilai === 'number') return formatNumberDec(nilai)
  if (Array.isArray(nilai)) {
    if (!nilai.length) return '—'
    return nilai
      .map((baris) => Object.values(baris).filter((v) => v !== null && v !== '').map(nilaiTeks).join(' · '))
      .join('\n')
  }
  if (typeof nilai === 'object') return JSON.stringify(nilai)
  return /^\d{4}-\d{2}-\d{2}$/.test(nilai) ? formatDate(nilai) : nilai
}

function waktu(iso: string): string {
  return new Date(iso).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })
}

function KartuUsulan({ usulan, sibuk, onPutuskan }: {
  usulan: UsulanClaude
  sibuk: boolean
  onPutuskan: (usulan: UsulanClaude, setuju: boolean) => void
}) {
  const status = STATUS[usulan.status]
  const koreksi = usulan.mode === 'koreksi'
  const perubahan = usulan.perubahan
    .filter((p) => koreksi || (p.sesudah !== null && p.sesudah !== ''))
    .sort((a, b) => Number(b.diusulkan) - Number(a.diusulkan))

  return (
    <article className="space-y-3 p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-sm font-semibold text-foreground">
              {koreksi ? 'Koreksi' : 'Baru:'} {usulan.label}
            </h2>
            {usulan.nomor && <span className="break-all text-sm text-foreground">{usulan.nomor}</span>}
            <StatusPill tone={status.tone}>{status.label}</StatusPill>
          </div>
          <p className="text-sm text-foreground">{usulan.alasan}</p>
          <p className="text-xs text-muted-foreground">
            Diajukan lewat Claude oleh {usulan.pengusul}, {waktu(usulan.created_at)}
            {usulan.status === 'menunggu' && ` · berlaku sampai ${waktu(usulan.expires_at)}`}
            {usulan.diputuskan_at && ` · ${status.label.toLowerCase()} oleh ${usulan.diputuskan_oleh}, ${waktu(usulan.diputuskan_at)}`}
          </p>
        </div>
        {usulan.status === 'menunggu' && (
          <div className="flex shrink-0 gap-2">
            <Button variant="outline" size="sm" disabled={sibuk} onClick={() => onPutuskan(usulan, false)}>
              <X size={14} /> Tolak
            </Button>
            <Button size="sm" disabled={sibuk} onClick={() => onPutuskan(usulan, true)}>
              <Check size={14} /> Setujui
            </Button>
          </div>
        )}
      </div>

      {usulan.peringatan.map((teks) => (
        <p key={teks} className="flex items-start gap-2 rounded-md bg-amber-100 p-2 text-xs text-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
          <TriangleAlert size={14} className="mt-0.5 shrink-0" /> {teks}
        </p>
      ))}

      <div className="overflow-x-auto rounded-md border border-border">
        <table className="w-full text-xs">
          <thead className="bg-muted/50 text-left text-muted-foreground">
            <tr>
              <th className="w-48 px-3 py-2 font-medium">Kolom</th>
              {koreksi && <th className="px-3 py-2 font-medium">Data sekarang</th>}
              <th className="px-3 py-2 font-medium">{koreksi ? 'Menjadi' : 'Isi'}</th>
            </tr>
          </thead>
          <tbody>
            {perubahan.map((p) => (
              <tr key={p.kolom} className="border-t border-border align-top">
                <td className="px-3 py-2 text-muted-foreground">
                  {namaKolom(p.kolom)}
                  {!p.diusulkan && <span className="block text-[11px]">diisi sistem</span>}
                </td>
                {koreksi && <td className="whitespace-pre-line break-words px-3 py-2 text-muted-foreground line-through">{nilaiTeks(p.sebelum)}</td>}
                <td className="whitespace-pre-line break-words px-3 py-2 font-medium tabular-nums text-foreground">{nilaiTeks(p.sesudah)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {usulan.dampak_lain.length > 0 && (
        <p className="text-xs text-muted-foreground">Data lain yang ikut berubah: {usulan.dampak_lain.join('; ')}.</p>
      )}
    </article>
  )
}

export default function PersetujuanPage() {
  const { id } = useParams()
  const addNotification = useAppStore((s) => s.addNotification)
  const [usulan, setUsulan] = useState<UsulanClaude[]>([])
  const [loading, setLoading] = useState(true)
  const [gagal, setGagal] = useState('')
  const [semua, setSemua] = useState(false)
  const [pilihan, setPilihan] = useState<{ usulan: UsulanClaude; setuju: boolean } | null>(null)
  const [sibuk, setSibuk] = useState(false)
  const alamat = `${window.location.origin}/api/mcp`

  const muat = useCallback(async () => {
    setLoading(true)
    setGagal('')
    try {
      setUsulan(id
        ? [await client.get<UsulanClaude>(`/api/usulan-claude/${encodeURIComponent(id)}`)]
        : await client.get<UsulanClaude[]>('/api/usulan-claude'))
    } catch (err) {
      setUsulan([])
      setGagal(err instanceof Error ? err.message : 'Usulan gagal dimuat')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => { void muat() }, [muat])

  const putuskan = async () => {
    if (!pilihan) return
    setSibuk(true)
    try {
      const hasil = await client.post<UsulanClaude>(
        `/api/usulan-claude/${encodeURIComponent(pilihan.usulan.id)}/${pilihan.setuju ? 'setujui' : 'tolak'}`)
      setUsulan((lama) => lama.map((u) => (u.id === hasil.id ? hasil : u)))
      addNotification(pilihan.setuju ? `${hasil.label} ${hasil.nomor ?? ''} tersimpan` : 'Usulan ditolak', 'success')
    } catch (err) {
      addNotification(err instanceof Error ? err.message : 'Keputusan gagal disimpan', 'error')
      void muat()
    } finally {
      setSibuk(false)
      setPilihan(null)
    }
  }

  const salin = async () => {
    try {
      await navigator.clipboard.writeText(alamat)
      addNotification('Alamat konektor disalin', 'success')
    } catch {
      addNotification('Alamat tidak bisa disalin otomatis; salin manual dari layar', 'error')
    }
  }

  const menunggu = usulan.filter((u) => u.status === 'menunggu').length
  const tampil = id || semua ? usulan : usulan.filter((u) => u.status === 'menunggu')

  return (
    <PageShell width="narrow" density="compact">
      <PageHeader
        title="Persetujuan Claude"
        description="Usulan perubahan data yang dibuat lewat Claude. Data baru tersimpan setelah Anda menyetujuinya."
        actions={
          <Button variant="outline" size="sm" onClick={() => void muat()} disabled={loading}>
            <RefreshCw size={14} /> Muat ulang
          </Button>
        }
      />

      {id ? (
        <Link to="/persetujuan" className="inline-block text-sm text-primary hover:underline">Lihat semua usulan</Link>
      ) : (
        <FilterToolbar end={<StatPills items={[{ label: 'Menunggu', value: menunggu, tone: menunggu ? 'warning' : 'default' }]} />}>
          <Button size="sm" variant={semua ? 'outline' : 'default'} aria-pressed={!semua} onClick={() => setSemua(false)}>Menunggu</Button>
          <Button size="sm" variant={semua ? 'default' : 'outline'} aria-pressed={semua} onClick={() => setSemua(true)}>Semua</Button>
        </FilterToolbar>
      )}

      <ListPanel
        loading={loading}
        empty={!tampil.length}
        emptyIcon={ShieldCheck}
        emptyTitle={gagal || 'Tidak ada usulan yang menunggu'}
        emptyDescription={gagal ? undefined : 'Usulan muncul di sini saat Anda meminta Claude mengubah data.'}
      >
        <div className="divide-y divide-border">
          {tampil.map((u) => (
            <KartuUsulan key={u.id} usulan={u} sibuk={sibuk} onPutuskan={(usul, setuju) => setPilihan({ usulan: usul, setuju })} />
          ))}
        </div>
      </ListPanel>

      {!id && (
        <section className="space-y-2 rounded-lg border border-border bg-card p-4 text-sm">
          <h2 className="font-semibold text-foreground">Menyambungkan Claude</h2>
          <p className="text-muted-foreground">
            Di Claude, buka Pengaturan, Konektor, lalu tambahkan konektor khusus dengan alamat ini. Masuk memakai akun Admin atau Staff aplikasi ini.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <code className="break-all rounded bg-muted px-2 py-1 text-xs">{alamat}</code>
            <Button variant="outline" size="sm" onClick={() => void salin()}><Copy size={14} /> Salin</Button>
          </div>
        </section>
      )}

      <ConfirmDialog
        open={!!pilihan}
        onOpenChange={(open) => { if (!open && !sibuk) setPilihan(null) }}
        title={pilihan?.setuju ? 'Simpan perubahan ini?' : 'Tolak usulan ini?'}
        description={pilihan
          ? `${pilihan.usulan.label} ${pilihan.usulan.nomor ?? 'baru'}. ${pilihan.setuju ? 'Data langsung tersimpan di aplikasi.' : 'Tidak ada data yang berubah.'}`
          : undefined}
        confirmLabel={pilihan?.setuju ? 'Setujui dan simpan' : 'Tolak'}
        isDestructive={!pilihan?.setuju}
        isLoading={sibuk}
        onConfirm={() => void putuskan()}
      />
    </PageShell>
  )
}
