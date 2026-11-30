# Manual API test checklist

1. GET `/api/health` returns `{"status":"ok",...}`.
2. Register a passenger; repeat same email and expect HTTP 409.
3. Login passenger and copy `access_token`.
4. GET `/api/users/me` with bearer token; verify passenger profile.
5. Login using admin credentials from `.env`.
6. POST `/api/admin/trains` with admin bearer token and a future date.
7. Try POST `/api/admin/trains` using passenger token; expect HTTP 403.
8. GET `/api/trains?source=Delhi&destination=Jaipur&journey_date=YYYY-MM-DD`.
9. POST `/api/bookings` with passenger token and train ID; verify PNR and seat decrement.
10. GET `/api/users/me/bookings`; verify booking appears.
11. GET `/api/bookings/{PNR}`; verify ownership check.
12. POST `/api/bookings/{PNR}/cancel`; verify seat count is restored.
13. Try booking more seats than available; expect HTTP 409.
14. Try invalid credentials; expect HTTP 401.
15. Restart server; verify SQLite data persists.

Use a future date in train creation and search.
