# Konektor Claude (MCP)

Alamat: `https://pemasaranreg8.my.id/api/mcp`. Aktif bila `PUBLIC_URL` terisi (lihat `docker-compose.yml`); kosongkan untuk mematikan.

## Menyambungkan

1. Di Claude: Pengaturan → Konektor → tambahkan konektor khusus dengan alamat di atas.
2. Masuk memakai akun **Admin** atau **Staff** aplikasi ini. Akun Tamu dan Integrasi ditolak.
3. Hilangkan centang "Izinkan juga mengusulkan perubahan" bila sambungan hanya untuk membaca.

Sambungan putus bila akun dinonaktifkan, role-nya dicabut, atau password-nya diganti. Token akses berlaku 1 jam,
token penyegar 30 hari dan diganti setiap kali dipakai.

## Izin menulis

Claude tidak bisa menyimpan data transaksi. Alat `usul_*` menyimulasikan perubahan dengan fungsi simpan milik endpoint
aplikasi di dalam transaksi yang dibatalkan, lalu mencatat usulan di tabel `mcp_usulan`. Pengguna menyetujuinya di menu
**Persetujuan Claude** (`/persetujuan`). Saat disetujui, prosesnya diulang; bila hasilnya berbeda dari yang ditampilkan
karena data sudah berubah, penyimpanan dibatalkan.

- Pengusul hanya melihat dan memutuskan usulannya sendiri; Admin melihat semuanya.
- Usulan kedaluwarsa setelah 3 hari. Riwayat pengusul, penyetuju, waktu, serta data lama dan baru tetap tersimpan.
- Token MCP tidak diterima oleh API biasa, termasuk endpoint persetujuan.

Tersedia: kontrak, invoice, pembayaran, DO, BA, persediaan, nomor SAP. Tidak tersedia: hapus data, deklarasi Superman,
kelola pengguna.

## Kode

| Berkas | Isi |
|--------|-----|
| `api/r_mcp.py` | Alat MCP, halaman login OAuth, pemasangan rute |
| `services/mcp_oauth.py` | Token dan pendaftaran klien OAuth |
| `services/usulan_claude.py` | Simulasi, persetujuan, dan jenis data yang boleh diusulkan |
| `api/r_usulan_claude.py` | Endpoint persetujuan (token sesi aplikasi) |
| `tests/test_usulan_claude.py` | Tes; butuh database terisolasi `tax_preview` |

Alat usulan baru: tambahkan entri di `JENIS`, lalu metode `usul_*` di `Alat`. Fungsi simpannya harus memakai sesi `db` yang
diberikan; bila membuka sesi sendiri, simulasi akan benar-benar menyimpan data.
