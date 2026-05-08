# GYES — Gym-Yield-Empire (FastAPI + Mongo migration)

## Original problem statement
"please unzip this file and run for me" — user uploaded `GYESSSS-main.zip`. After deploy, login was blocked because the bundled Firebase project `gyes-7b908` had its Firestore daily quota exhausted (`resource-exhausted`). User chose option **(c) Migrate auth + game save to the local FastAPI/Mongo backend (no Firebase)**.

## Architecture (current)
- Frontend: vanilla JS PWA at `/app/frontend/public/index.html` — Firebase replaced by an inline Firestore-shaped shim that calls `/api/*` with `credentials:'include'`.
- Backend: FastAPI (`/app/backend/server.py`), Motor + MongoDB.
- Auth: JWT (HS256) in httpOnly `access_token` cookie, 7-day TTL. Bearer header also accepted.
- Mongo: db `test_database`, collection `users` (single doc per user, mixes auth + game fields). Unique indexes on `email` and `id`.

## What's been implemented (2026-05-08 · Penthouse + 3 Vice-City businesses)
- **Sky Penthouse → premium real-money home** (replaces Trophy Room).
  - Per-character ownership tracked in `userData.penthouseOwned = ['chris','sofia',...]` (mirrors `premiumOwned` pattern).
  - Lv 3 Map POI unlock; inside, the modal shows either the OWNED scene (active char in Vice-City sunset penthouse: magenta sky, sun behind neon skyline silhouette, palm trees, character image center stage, neon "PENTHOUSE" sign + name tag) OR the BUY CTA dimmed lock overlay at $9.99.
  - `buyPenthouse(charKey)` mirrors `buyPremiumChar()` — uses `TEST_PAYMENTS=true` test checkout for now; real Stripe/IAP wiring stays at `startCheckout()` (existing backlog).
  - Per-char re-buy: switch active character → re-open POI → buy that character's home separately.
- **3 new businesses** (all `offSite: true`, BIZ shop only — no iso-world rendering needed):
  - 🍕 **Ricci's Pizzeria** — $60K, $120/hr/oven, unlock Lv 1
  - 💈 **Chrome & Clippers** (barbershop) — $80K, $150/hr/chair, unlock Lv 2
  - 🍹 **Coral Cocktail Saloon** (beachfront bar) — $120K, $220/hr/bartender, unlock Lv 3
  - All obey the same NPC-gated income formula as gym/juice/hotel/grocery/casino. Total business catalog: 8 types.

## What's been implemented (2026-05-08 · Mini-games)
- **Royal Casino** (Lv 5 POI + 5th business in BIZ shop): owning slot machines pays passive $/hr like other businesses ($600/hr/unit, NPC-gated). `BUSINESSES.casino` has `unlockLevel: 5` + `offSite: true` (no iso-world rendering, lives at the casino district). Visiting via Map opens **Live Slots** mini-game (3 reels, 6 symbols, daily cap 10 spins, $1K bet, 7-7-7 = 50× payout, ~7% house edge).
- **Sky Penthouse** (Lv 3 POI): **Trophy Room** modal — 8 stat tiles (tier, lifetime cash, peak $/hr, current $/hr, business units, NPC/cap, characters, days played) + cash on hand. Pure vanity, no daily cap.
- **Yacht Club** (Lv 7 POI): **VIP High-Card Poker** mini-game — daily cap 5 hands, $5K bet, 1.9× payout on win (5% house edge), push returns bet. Animated reveal.
- **Daily caps** stored server-side on `userData.dailyMiniGames = { date, slotsLeft, pokerLeft }`; auto-resets per UTC day. Persisted via PATCH /api/users/me.
- **Map fastTravel** updated: Casino → openSlotsModal, Penthouse → openTrophyRoom, Yacht → openPokerModal (dispatched on POI's `action` field).
- **Economy rule preserved**: mini-games are pure cash sinks (-EV); only NPCs × Businesses produce passive $/hr. Casino slot-machine units obey the same NPC-gated formula as gym/juice/hotel/grocery.

## What's been implemented (2026-05-08)
- **Interactive World Map + Fast Travel** (`index.html`): full-screen overlay with `MAP` button on level strip.
  - 8 static POIs in 2 categories (Districts: Central Plaza, Gym Hall, Neon Bazaar, Crew HQ, Hall of Fame; Locked: Sky Penthouse Lv 3, Royal Casino Lv 5, Yacht Club Lv 7) + dynamic "My Properties" POIs from `userData.businesses`.
  - Canvas-rendered top-down map with grid avenues, owned-business footprints, POI pins, smooth camera pan + zoom-in to selected pin (`requestAnimationFrame` lerp), pulsing "YOU ARE HERE" pin at `playerPos`.
  - Collapsible legend categories, click pin OR legend entry to select, info card slides up with Travel button.
  - `fastTravel(id)` switches game screen for district POIs, teleports `playerPos = {x,y}` for property POIs. Locked POIs disable Travel button & show "Unlock at Level N".
  - `inCombat()` placeholder hook + confirm() dialog if true (game has no combat yet).
  - All elements have `data-testid` (open-map-button, map-overlay, map-canvas, map-close-button, map-legend-{id}, map-travel-button, map-travel-locked, map-cat-{name}).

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
