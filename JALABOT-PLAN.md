# JalaBot  — Revisi Konsep Tiers & Monetisasi

> File ini adalah versi lanjutan dari `jalabot-plan.md`.  
> Berisi refinement konsep setelah diskusi dengan Arya (21 Mei 2026).

---

## 📐 Prinsip Dasar (Revisi)

1. **Semua user dalam 1 pool.** Tidak ada pemisahan basic/premium. Premium dan basic bisa saling match.
2. **Semua koneksi < 10 detik.** Tidak boleh ada queue/waktu tunggu yang bikin server berat atau idle.
3. **Bio panjang untuk semua tier.** Tidak ada limitasi penulisan profil.
4. **Reveal atas kemauan sendiri.** Tidak ada pemaksaan reveal — user yang mutusin kapan mau membuka identitas.
5. **Insight pake algorithm, bukan AI.** Breakdown score murni perhitungan matematis.

---

## 👤 Basic (Gratis)

> *"Database hidup JalaBot"*

Peran: User basic mengisi database profil. Premium user bisa match dengan mereka — sama-sama untung.

| Benefit | Detail |
|---------|--------|
| Isi profil lengkap | Hobi, usia, bio, minat, pekerjaan, dll |
| Bio panjang | ✅ Tidak dibatasi karakter |
| Random pairing | Langsung dapet partner — **< 10 detik** |
| Match dengan siapa saja | Termasuk premium user |
| Mutual Reveal (Co-op Quest) | Lewat quest sinkron AI |
| Chat | Teks, foto, video, sticker, voice |
| Report & block | ✅ |
| Smart Match Algorithm | ❌ — Random pairing |

---

## 💎 Premium — Monthly Subscription

| Benefit | Detail |
|---------|--------|
| Semua fitur Basic | ✅ |
| **Smart Match Algorithm** | Weighted scoring cocokin profil (hobi 30%, usia 15%, pekerjaan 10%, minat 20%, bio 15%, lokasi 10%) |
| Tetap connect | Walaupun nggak ada yang mirip, algoritma cari yang **paling mendekati**. Tidak ada "maaf tidak ada" |
| **Insight "Kenapa Cocok"** | Breakdown score algorithm: *"Match 73% — Hobi sama (+30), Usia dekat (+15), Minat coding (+20), Bio (+8)"* |
| **Verified Badge** | Centang hijau di profil — sinyal user real & aman (syarat: profil 100%, aktif >7 hari tanpa report) |
| Akses fitur AI | Dengan daily quota tertentu |

**Harga:**
| Periode | Harga | per Hari |
|---------|-------|----------|
| 1 bulan | Rp 30.000 | Rp 1.000 |

---

## ⚡ Premium — Daily Pass

Sama seperti Premium Monthly, tapi terbatas hari. Cocok buat user yang pengen coba dulu.

| Paket | Harga | per Hari |
|-------|-------|----------|
| 1 hari | Rp 3.000 | Rp 3.000 |
| 2 hari | Rp 5.000 | Rp 2.500 |
| 3 hari | Rp 7.000 | Rp 2.333 |

**Model bayar:**
- Telegram Stars / QRIS via bot
- Harian = dorong user ambil monthly (lebih murah per hari)

---

## 🆚 Perbandingan Tiers

| Fitur | Basic (Gratis) | Premium Monthly | Premium Daily |
|-------|----------------|-----------------|---------------|
| Matching | Random | **Smart Algorithm** | **Smart Algorithm** |
| Koneksi < 10 detik | ✅ | ✅ | ✅ |
| Bio panjang | ✅ | ✅ | ✅ |
| Mutual Reveal (Co-op Quest) | ✅ | ✅ | ✅ |
| Insight breakdown | ❌ | ✅ Algorithm | ✅ Algorithm |
| Verified Badge | ❌ | ✅ | ✅ |
| AI Wingman & Icebreaker | ❌ | ✅ (quota) | ✅ (quota) |
| AI Analyzer & Ghosting Insurance | ❌ | ✅ (quota) | ✅ (quota) |
| Smart Reply | ❌ | ✅ (quota) | ✅ (quota) |
| **Harga** | **Gratis** | **Rp 30.000/bln** | **Rp 3.000/hr** |

---

## 🤖 Fitur AI — Pay via Stars / Kredit

**Tidak termasuk premium.** Dibeli terpisah via Telegram Stars.

| Fitur | Cara Kerja | Teknologi |
|-------|-----------|-----------|
| **AI Wingman & Icebreaker** | Generate 5 pertanyaan seru sesuai interest lawan bicara | Gemini |
| **AI Conversation Analyzer** | Seberapa nyambung obrolan? Insight topik yang dibahas, saran improve | Gemini |
| **Smart Reply Suggestions** | AI bantu generate balasan biar chat nggak mati | Gemini |
| ~~AI Companion Mode~~ | ❌ **Skip.** Orang main anon buat nyari teman beneran | — |

---

## 🏗️ Arsitektur Teknis (Free Stack)

| Layer | Stack | Biaya |
|-------|-------|-------|
| Bot Framework | Python + aiogram 3.x | Gratis |
| Database | **Turso** (existing) | Gratis 9GB |
| Queue/State | Redis (Upstash / Self-hosted) | Scale-ready (ribuan/detik) |
| Algorithm | Weighted scoring — backend logic | Gratis (sekali coding) |
| AI | Gemini API (key Arya) | **Satu-satunya berbayar** |
| Hosting | VM / server sendiri | Udah punya |
| Payment | Telegram Stars + QRIS | Potongan Telegram |

---

## 🎯 Prioritas Development (v1)

| Priority | Fitur | Monetisasi |
|----------|-------|------------|
| P0 | Random pairing < 10 detik | Free |
| P0 | Profil onboarding (AI-assisted) | Free |
| P0 | Report & block | Free |
| P1 | **Smart Match Algorithm** | **Premium** 🔑 |
| P1 | Insight breakdown | Premium |
| P1 | Daily pass system | Premium |
| P2 | Verified Badge | Premium |
| P2 | AI Wingman & Icebreaker | Stars |
| P3 | AI Analyzer & Ghosting Insurance | Stars |
| P3 | Smart Reply | Stars |

---

## 🔄 Alur User

```
/start → Isi Profil (dibantu AI parse ke JSON)
     ↓
   Cari Partner
     ↓
┌─ Basic ─────────────┐  ┌─ Premium ───────────────┐
│ Random match < 10s  │  │ Smart Match < 10s       │
│                      │  │ + Insight breakdown     │
│ Chat → /next → ulang│  │ Chat → /next → ulang    │
└──────────────────────┘  └─────────────────────────┘
     ↓                          ↓
   Reveal (sukarela) ←──────────┘
     ↓
   Lanjut chat / selesai
```


---

## 📊 Riset Langsung — AnonChatBot (@chatbot)
> 21 Mei 2026 — 6 partner, ±15 menit riset live

### Hasil Percobaan

| # | Partner | Respon | Durasi | Gaya Sapaan |
|---|---------|--------|--------|-------------|
| 1 | ? | ❌ langsung pergi | < 1 detik | "halo" ❌ |
| 2 | "cowo" | ❌ gak bales | 30 detik | "halo, lagi ngapain?" ❌ |
| 3 | ? | ❌ langsung pergi | < 1 detik | "halo, lagi apa?" ❌ |
| 4 | "co" | ❌ langsung pergi | 2 detik | "halo, selamat siang" ❌ |
| 5 | ? | ❌ langsung pergi | < 1 detik | "oi lg ngapain euy" ✅ |
| 6 | "hi" → "sulawesi" | ✅ **ngobrol** | aktif | "oi gimana kabarnya?" ✅ |

### Key Findings

1. **Random pairing churn rate: 83%** — 5 dari 6 partner pergi < 30 detik
2. **Gender is the first filter** — 2 dari 6 partner langsung ngirim "cowo/co". Tanpa info profil, orang cuma modal gender.
3. **No interest matching** — percakapan mulai dari nol, gada hook buat nyambung
4. **Casual tone works better** — gaya "oi" + lowercase + humor bikin #6 bales, sedangkan "halo" formal gak digubris
5. **Speed is good** — pairing < 3 detik, ini hal positif dari bot mereka
6. **Report system lengkap** — 👍/👎/VCS Spam/Vulgar/Underage

### Celah untuk JalaBot

| Problem di AnonChatBot | Solusi JalaBot |
|------------------------|----------------|
| Random pairing → churn tinggi | **Smart Match** based on interest + profil |
| Gak ada info partner → bingung mulai ngobrol | **Profil lengkap** + interest tags |
| Cuma modal "cowo/cewe" | **Weighted matching** (hobi, usia, minat, bio) |
| Match doank abis itu bingung | **AI Wingman & Icebreaker** + match insight |
| Partner pergi, gak bisa balik | **Reconnect** feature? |


---

## 📊 Riset Kompetitor — @chatbot (AnonChatBot by Stivisto Inc.)
> 21 Mei 2026 — Riset langsung via Telegram Web + anonchatbot.com

### Fitur Bot
| Command | Fungsi | Gratis? |
|---------|--------|---------|
| /search | Cari partner random | ✅ |
| /next | Stop & cari baru | ✅ |
| /stop | Stop chat | ✅ |
| /help | Panduan | ✅ |
| /settings | Set gender, usia | ✅ |
| /link | Kirim profile TG | ✅ |
| /rules | Aturan | ✅ |
| /terms | T&C | ✅ |
| /myid | Lihat ID TG | ✅ |
| /pay | **Search by gender** | ❌ Premium |
| /vip | VIP priority matching | ❌ 1000⭐ |

### Harga Premium (Telegram Stars)
| Paket | Stars | Rupiah | Durasi |
|-------|-------|--------|--------|
| Basic | 50⭐ | Rp12rb | Minggu |
| Standar | 75⭐ | Rp21rb | Bulan |
| Tahun (🎁) | 150⭐ | Rp49rb | Tahun |
| Tahun+ | 250⭐ | Rp87rb | Tahun |
| VIP | 1000⭐ | Rp349rb | 12 bulan |

### Metode Pembayaran
- Telegram Stars
- Kartu Kredit/Visa/Mastercard
- Crypto: Bitcoin (BTC), Ethereum (ETH), Tether (USDT)

### Premium Benefits
- Search by gender **(ini USP utama mereka)**
- Prioritas cocok dengan partner aktif/terpercaya
- Kualitas obrolan lebih tinggi

### Website
- anonchatbot.com
- Dark theme, simple landing page
- Owned by **Stivisto Inc.**
- Target keywords: talk to strangers, anonymous chat, random chat, make friends
- Target countries: US, UK, IN, PK, NG, PH, CA, AU, IE, NZ, ID

### User Report System
- 👍/👎 feedback
- 📱 VCS Spam
- ❌ Vulgar / Sange
- 🔞 Pengguna di bawah umur
- ⚠️ Laporkan

### Insights for JalaBot
1. Kompetitor **cuma punya search by gender** sebagai premium feature — tidak ada interest matching
2. **Ini celah besar**: JalaBot bisa kasih smart match by interest/hobi sebagai USP
3. Churn rate tinggi (>60%) karena random pairing = JalaBot solves this with matchmaking
4. Premium competitor mahal (Rp349rb/th) — JalaBot bisa lebih murah dengan koin model
5. Report system mereka basic — JalaBot bisa pakai AI buat moderasi otomatis


---
