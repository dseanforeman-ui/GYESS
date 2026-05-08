# GYES — Gym-Yield-Empire (FastAPI + Mongo migration)

## Original problem statement
"please unzip this file and run for me" — user uploaded `GYESSSS-main.zip`. After deploy, login was blocked because the bundled Firebase project `gyes-7b908` had its Firestore daily quota exhausted (`resource-exhausted`). User chose option **(c) Migrate auth + game save to the local FastAPI/Mongo backend (no Firebase)**.

## Architecture (current)
- Frontend: vanilla JS PWA at `/app/frontend/public/index.html` — Firebase replaced by an inline Firestore-shaped shim that calls `/api/*` with `credentials:'include'`.
- Backend: FastAPI (`/app/backend/server.py`), Motor + MongoDB.
- Auth: JWT (HS256) in httpOnly `access_token` cookie, 7-day TTL. Bearer header also accepted.
- Mongo: db `test_database`, collection `users` (single doc per user, mixes auth + game fields). Unique indexes on `email` and `id`.

## What's been implemented (2026-05-07)
- Unzipped GYESSSS-main into `/app` and restored services (FE 200 / API 200).
- Diagnosed login failure → Firestore quota exceeded on `gyes-7b908`.
- Replaced Firebase Auth + Firestore with local FastAPI/Mongo:
  - `POST /api/auth/signup` (sets cookie, returns full fresh user doc with $100K starting cash, schemaVersion=4)
  - `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
  - `GET /api/users/me`, `PATCH /api/users/me`, `PUT /api/users/me` (forbidden keys stripped)
  - `GET /api/leaderboard` (top 100 by `weeklyCash`)
  - bcrypt password hash, `JWT_SECRET` in `.env`, admin auto-seeded on startup (`admin@gyes.app`/`admin123`)
- Added Firestore-shaped JS shim in `index.html` so existing client code (~1900 lines) works unchanged: `auth`, `onAuthStateChanged`, `signInWithEmailAndPassword`, `createUserWithEmailAndPassword`, `signOut`, `doc`, `getDoc`, `setDoc`, `updateDoc`, `collection`, `query`, `orderBy`, `limit`, `getDocs`.
- Backend tested: 24/24 pytest cases pass (`/app/backend/tests/backend_test.py`).
- Frontend smoke-tested: signup → dashboard → "Pick Your First Business" modal renders with $100K cash.
- Hardened logout `delete_cookie` to match `secure`/`samesite`/`path` set attributes.

## Test credentials
See `/app/memory/test_credentials.md`.

## Backlog / next action items
- **Sofia/Fabio/Nora regen** in matching iso style (run `gen_chris.py` per character).
- **NPC pathfinding** into buildings + transaction particles.
- **Real Stripe / Apple / Google IAP** wiring at `startCheckout()` (currently `TEST_PAYMENTS=true`).
- **More businesses** (smoke shop, recording studio, car wash).
- **Push notifications** when build completes.
- **CORS hardening** — replace `CORS_ORIGINS='*'` with explicit preview/prod origin(s) since `allow_credentials=True`.
- **Rate-limit / brute-force lockout** on `/api/auth/login` (5 fails → 15-min lockout per `{ip}:{email}`).
- **Game-field type validation** on PATCH/PUT (e.g., `cash` must be `int|float >= 0`).

## Forever rule (kept from v9 PRD)
ALL char/building PNGs go through both server-side Pillow keying AND browser-side canvas keying (white + black + green + halos).
