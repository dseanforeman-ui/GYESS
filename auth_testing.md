# GYES Auth Testing Playbook

## Environment
- Backend: FastAPI on `:8001`, mounted at `/api/*` via Kubernetes ingress
- Mongo: local, db = `test_database`, collection = `users`
- JWT secret in `/app/backend/.env` as `JWT_SECRET`
- Cookies: `access_token` httpOnly, secure, samesite=lax, max_age 7 days

## MongoDB Verification
```
mongosh
use test_database
db.users.findOne({role: "admin"}, {password_hash: 1, email: 1, role: 1})
db.users.getIndexes()
```
Expected:
- bcrypt hash starts with `$2b$`
- unique index on `email`
- unique index on `id`

## Cookie / API tests
```bash
API="https://extract-execute-12.preview.emergentagent.com"

# Sign up (real domain — pydantic blocks .test/.example tlds)
curl -c c.txt -X POST $API/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"player1@example.com","password":"pass1234"}'

# Get my user doc using the cookie
curl -b c.txt $API/api/users/me

# Patch a field
curl -b c.txt -X PATCH $API/api/users/me \
  -H "Content-Type: application/json" \
  -d '{"cash":250000,"weeklyCash":500}'

# Leaderboard (auth required)
curl -b c.txt $API/api/leaderboard

# Login again to confirm cookies
curl -X POST $API/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"player1@example.com","password":"pass1234"}' -i
```

## Frontend smoke
1. Open the preview URL.
2. Enter email + 8+ char password → `Sign Up`.
3. The "Pick Your First Business" modal should open with $100K starting cash.
4. Refresh — session persists via cookie.
5. `Logout` from the dashboard → returns to login screen.
