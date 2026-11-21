import sys
import os
import time

# Ensure adk-backend directory is on sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi.testclient import TestClient
from app.main import app
from app.services.rate_limiter import rate_limiter

client = TestClient(app)

print("\n" + "=" * 60)
print("🧪 TESTING REDIS RATE LIMITING & IP BAN SUITE")
print("=" * 60)

# Reset any pre-existing bans
rate_limiter.reset_all()

# -------------------------------------------------------------
# Test 1: Rate Limiter Status Endpoint
# -------------------------------------------------------------
print("\n--- Test 1: Rate Limiter Status ---")
res = client.get("/rate_limit/status")
assert res.status_code == 200, f"Expected 200, got {res.status_code}"
status_data = res.json()
print(f"  Backend: {status_data['backend']} (Redis connected: {status_data['redis_connected']})")
print(f"  Auth Rule: {status_data['rules']['auth_route']}")
print(f"  General Rule: {status_data['rules']['general_route']}")
assert status_data["rules"]["auth_route"]["limit_per_second"] == 3
assert status_data["rules"]["auth_route"]["ban_duration_seconds"] == 3600
assert status_data["rules"]["general_route"]["burst_limit_per_second"] == 5
assert status_data["rules"]["general_route"]["sustained_limit_per_minute"] == 250
assert status_data["rules"]["general_route"]["ban_duration_seconds"] == 1800
print("  ✅ PASS: /rate_limit/status accurately reports rules and backend state")

# -------------------------------------------------------------
# Test 2: Auth Route Rate Limiting (3 req/sec -> Ban for 1 hour)
# -------------------------------------------------------------
print("\n--- Test 2: Auth Route: 3 req/sec -> Ban 1 Hour (3600s) ---")
test_auth_ip = "192.168.1.101"
headers = {"X-Forwarded-For": test_auth_ip}

# Request 1: Allowed
res1 = client.post("/login", json={"username": "admin", "password": "password123"}, headers=headers)
assert res1.status_code in (200, 401), f"Unexpected code {res1.status_code}"
assert res1.headers.get("X-RateLimit-Limit") == "3"
assert res1.headers.get("X-RateLimit-Banned") == "false"
print(f"  Req 1 on /login: Status {res1.status_code} (Remaining: {res1.headers.get('X-RateLimit-Remaining')})")

# Request 2: Allowed
res2 = client.post("/login", json={"username": "admin", "password": "password123"}, headers=headers)
assert res2.status_code in (200, 401)
print(f"  Req 2 on /login: Status {res2.status_code} (Remaining: {res2.headers.get('X-RateLimit-Remaining')})")

# Request 3: Allowed (at limit)
res3 = client.post("/login", json={"username": "admin", "password": "password123"}, headers=headers)
assert res3.status_code in (200, 401)
print(f"  Req 3 on /login: Status {res3.status_code} (Remaining: {res3.headers.get('X-RateLimit-Remaining')})")

# Request 4: Exceeded! Should be banned for 1 hour (3600s) with 429
res4 = client.post("/login", json={"username": "admin", "password": "password123"}, headers=headers)
assert res4.status_code == 429, f"Expected 429, got {res4.status_code}: {res4.text}"
data4 = res4.json()
assert data4["error"] == "rate_limit_banned"
assert data4["ban_duration_seconds"] == 3600
assert int(res4.headers.get("Retry-After", 0)) > 3500
assert res4.headers.get("X-RateLimit-Banned") == "true"
print(f"  Req 4 on /login: Status 429 - BANNED! Retry-After: {res4.headers.get('Retry-After')}s")
print(f"  Detail: {data4['detail']}")

# Request 5: Active Ban Rejection! Subsequent request is rejected immediately
res5 = client.post("/login", json={"username": "admin", "password": "password123"}, headers=headers)
assert res5.status_code == 429
assert res5.json()["ban_duration_seconds"] == 3600
print(f"  Req 5 on /login: Status 429 - Still Banned! Retry-After: {res5.headers.get('Retry-After')}s")
print("  ✅ PASS: Auth route strictly enforces 3 req/sec and bans for 1 hour")

# -------------------------------------------------------------
# Test 3: Unban Endpoint
# -------------------------------------------------------------
print("\n--- Test 3: Manual IP Unban ---")
unban_res = client.post("/rate_limit/unban", json={"ip": test_auth_ip})
assert unban_res.status_code == 200
assert unban_res.json()["unbanned"] is True
print(f"  Unbanned IP: {unban_res.json()}")

# Request after unban (in a fresh second window to avoid leftover 1s window)
time.sleep(1.1)
res_after_unban = client.post("/login", json={"username": "admin", "password": "password123"}, headers=headers)
assert res_after_unban.status_code in (200, 401)
print(f"  Req after unban on /login: Status {res_after_unban.status_code} (Allowed again!)")
print("  ✅ PASS: Unban removes ban immediately")

# -------------------------------------------------------------
# Test 4: General Route Rate Limiting (5 req/sec burst -> Ban 30 Minutes)
# -------------------------------------------------------------
print("\n--- Test 4: General Route: 5 req/sec burst -> Ban 30 Minutes (1800s) ---")
test_gen_ip = "192.168.1.102"
gen_headers = {"X-Forwarded-For": test_gen_ip}

# 5 allowed requests
for i in range(1, 6):
    r = client.get("/info", headers=gen_headers)
    assert r.status_code == 200, f"Req {i} failed: {r.status_code}"
    print(f"  Req {i} on /info: Status 200 (Remaining: {r.headers.get('X-RateLimit-Remaining')})")

# Request 6: Exceeded burst limit! Should ban for 30 minutes (1800s)
r6 = client.get("/info", headers=gen_headers)
assert r6.status_code == 429, f"Expected 429, got {r6.status_code}: {r6.text}"
data6 = r6.json()
assert data6["ban_duration_seconds"] == 1800
assert int(r6.headers.get("Retry-After", 0)) > 1700
assert r6.headers.get("X-RateLimit-Banned") == "true"
print(f"  Req 6 on /info: Status 429 - BANNED! Retry-After: {r6.headers.get('Retry-After')}s")
print(f"  Detail: {data6['detail']}")

# Request 7: Still banned
r7 = client.get("/info", headers=gen_headers)
assert r7.status_code == 429
print(f"  Req 7 on /info: Status 429 - Still Banned! Retry-After: {r7.headers.get('Retry-After')}s")
print("  ✅ PASS: General route strictly enforces 5 req/sec burst and bans for 30 minutes")

# -------------------------------------------------------------
# Test 5: General Route Sustained Limit (250 req/min -> Ban 30 Minutes)
# -------------------------------------------------------------
print("\n--- Test 5: General Route Sustained Limit (250 req/min) ---")
test_min_ip = "192.168.1.103"
min_headers = {"X-Forwarded-For": test_min_ip}

rate_limiter.reset_all()
# Pre-populate 250 requests within the past 30 seconds for test_min_ip in the minute window
now = time.time()
min_key = f"rate:general:min:{test_min_ip}"

if rate_limiter._is_redis_connected and rate_limiter._redis_client:
    pipe = rate_limiter._redis_client.pipeline()
    for i in range(250):
        pipe.zadd(min_key, {f"{now - 30 + i * 0.1}:{i}": now - 30 + i * 0.1})
    pipe.expire(min_key, 120)
    pipe.execute()
else:
    with rate_limiter._lock:
        rate_limiter._mem_windows[min_key] = [now - 30 + (i * 0.1) for i in range(250)]

# The next request makes count = 251 > 250!
r_min_trigger = client.get("/info", headers=min_headers)
assert r_min_trigger.status_code == 429, f"Expected 429, got {r_min_trigger.status_code}"
assert r_min_trigger.json()["ban_duration_seconds"] == 1800
print(f"  Req 251 on /info: Status 429 - BANNED for 30 minutes due to 250 req/min limit!")
print("  ✅ PASS: Sustained limit (250 req/min) triggers 30-minute ban")

# -------------------------------------------------------------
# Test 6: Metrics & Observability
# -------------------------------------------------------------
print("\n--- Test 6: Metrics & Observability Verification ---")
metrics_res = client.get("/metrics")
assert metrics_res.status_code == 200
metrics_text = metrics_res.text
assert "rate_limit_exceeded_total" in metrics_text
assert "rate_limit_bans_total" in metrics_text
print("  ✅ PASS: Prometheus /metrics contains rate limiting and ban counters")

# Dashboard summary verification
dashboard_res = client.get("/observability/metrics")
assert dashboard_res.status_code == 200
dash_data = dashboard_res.json()
assert "rate_limiting" in dash_data
print(f"  Dashboard rate limiting telemetry: {dash_data['rate_limiting']}")
assert dash_data["rate_limiting"]["bans_total"] >= 2
print("  ✅ PASS: Telemetry dashboard summary exposes rate limiting and ban statistics")

print("\n" + "=" * 60)
print("🎉 ALL REDIS RATE LIMITING & BAN TESTS PASSED (6/6)!")
print("=" * 60 + "\n")
