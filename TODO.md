# JalaBot TODO List

## 📋 Infrastructure & Setup
- [x] Setup Redis on Upstash (Singapore, free tier, TLS enabled) — *Note: The old Koyeb Docker container plan is no longer applicable.*
- [x] Setup Python virtual environment & install dependencies (`aiogram`, `redis`, `libsql-client`, `google-generativeai`).
- [x] Initialize aiogram 3.x bot instance.

## 📋 Database & Cache
- [x] Connect to Turso database.
- [x] Create DB schema in Turso (Users, Sessions_History, Reports).
- [x] Connect to external Redis.
- [x] Build Redis helper functions (Queue Push/Pop, Session Set/Get, Update Timestamp).

## 📋 Features (Core)
- [x] `/start` command and Profile Onboarding (Bio, Hobbies, Age) with Gemini JSON extraction.
- [x] Queue Matching Worker (Basic: Random, Premium: Weighted Scoring).
- [x] Anonymous message routing logic (Read Redis state, forward message).
- [x] `/next` and `/stop` features.
- [x] `/report` and `/block` features.

## 📋 Features (AI & Premium)
- [x] Background worker for AI Wingman (Trigger: 1 min silence).
- [x] Integrate Gemini API for AI Wingman prompt generation.
- [x] Integrate Co-op Quest (Mutual Reveal).
- [x] Ghosting Insurance (AI Chat Analyzer).
- [-] Integrate payment system / Telegram Stars for Premium features (Deferred).


## 📋 Testing
- [ ] Write a manual test checklist for the full user journey (register → find partner → chat → `/stop`).
- [ ] Test Redis connection failure scenario (ensure bot survives and notifies users).
- [ ] Test what happens when Gemini API quota is exceeded or the API times out.
- [ ] Test the `/report` flow end-to-end to ensure data logs correctly to Turso.

## ✅ Done
- [x] Concept Planning and Architecture (Tiers, Monetization, Infrastructure Split).
- [x] Support files generation (AGENTS.md, README.md, ARCHITECTURE.md, etc).
