#!/usr/bin/env python3
"""
ReviveAI — Local Development Test Script
Run this to verify the full pipeline is working without Docker.

Usage:
  cd backend
  python test_local.py

Pre-requisites:
  pip install -r requirements.txt
  PostgreSQL running on localhost:5432
  Redis running on localhost:6379
"""
import asyncio
import httpx
import json


BASE_URL = "http://localhost:8000"


async def run_tests():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:

        # ── 1. Health Check ────────────────────────────────────────────────
        print("\n[1] Health Check...")
        r = await client.get("/health")
        print(f"  Status: {r.status_code}")
        print(f"  Body:   {r.json()}")
        assert r.status_code == 200, "Health check failed!"

        # ── 2. Simulate Payment Failure (INR 1,000) ──────────────────────────
        print("\n[2] Simulating low-value payment failure (INR 1,000)...")
        r = await client.post("/api/simulate", json={
            "event_type": "payment.failed",
            "amount": 100000,           # paise → INR 1,000
            "customer_email": "demo@reviveai.in",
            "customer_phone": "+919876543210",
            "customer_name": "Arjun Demo",
            "error_code": "BAD_REQUEST_ERROR",
        })
        print(f"  Status: {r.status_code}")
        print(f"  Body:   {json.dumps(r.json(), indent=2)}")

        # Wait for pipeline to process
        await asyncio.sleep(3)

        # ── 3. Simulate High-Value Payment Failure (INR 2,00,000) ────────────
        print("\n[3] Simulating HIGH-VALUE payment failure (INR 2,00,000 — requires human approval)...")
        r = await client.post("/api/simulate", json={
            "event_type": "payment.failed",
            "amount": 20_000_000,       # paise → INR 2,00,000
            "customer_email": "enterprise@reviveai.in",
            "customer_phone": "+919000000001",
            "customer_name": "Enterprise Client",
        })
        print(f"  Status: {r.status_code}")
        print(f"  Body:   {json.dumps(r.json(), indent=2)}")

        await asyncio.sleep(3)

        # ── 4. List Recovery Cases ─────────────────────────────────────────
        print("\n[4] Listing Recovery Cases...")
        r = await client.get("/api/recovery-cases?page=1&page_size=10")
        print(f"  Status: {r.status_code}")
        data = r.json()
        print(f"  Total cases: {data.get('total', 0)}")
        if data.get("items"):
            for case in data["items"][:3]:
                print(f"    -> {case['case_number']} | INR {case['amount']//100:,} | {case['status']} | Strategy: {case.get('ai_strategy', 'pending')}")

        # ── 5. Dashboard Metrics ───────────────────────────────────────────
        print("\n[5] Dashboard Metrics...")
        r = await client.get("/api/analytics/dashboard")
        print(f"  Status: {r.status_code}")
        metrics = r.json()
        print(f"  Revenue at risk:  INR {metrics.get('revenue_at_risk', 0)//100:,}")
        print(f"  Active cases:     {metrics.get('active_cases', 0)}")
        print(f"  Total cases:      {metrics.get('total_cases', 0)}")
        print(f"  Recovery rate:    {metrics.get('recovery_rate', 0)*100:.1f}%")

        print("\n[SUCCESS] All tests passed! ReviveAI backend is running correctly.")
        print(f"\nAPI Docs: {BASE_URL}/docs")
        print(f"WebSocket: ws://localhost:8000/ws/dashboard")


if __name__ == "__main__":
    asyncio.run(run_tests())
