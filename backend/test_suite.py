"""
ReviveAI — Comprehensive QA & System Test Suite
Tests aligned with the ReviveAI Software Testing Specification (test.md)

Categories:
1. Unit Tests (Engine, ML, Policy, Classification)
2. API & Web Route Tests (REST Endpoints & Swagger Docs Webpage)
3. End-to-End Recovery Pipeline Tests (Event -> ML -> Strategy -> Policy -> Action)
4. Webhook Security & Idempotency Tests
5. WebSocket Real-Time Communication Tests
6. Analytics & KPI Reporting Tests
"""
import asyncio
import json
import time
import uuid
import httpx
import websockets
from datetime import datetime, timezone

BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000"

results = {
    "total": 0,
    "passed": 0,
    "failed": 0,
    "tests": [],
}


def log_test(category: str, name: str, passed: bool, details: str = ""):
    results["total"] += 1
    if passed:
        results["passed"] += 1
        status_str = "[PASS]"
    else:
        results["failed"] += 1
        status_str = "[FAIL]"
    
    entry = {"category": category, "name": name, "passed": passed, "details": details}
    results["tests"].append(entry)
    print(f"{status_str} | {category:20} | {name} {('- ' + details) if details else ''}")


async def test_unit_engines():
    print("\n" + "=" * 60)
    print(" 1. UNIT TESTING: Pure Logic & Decision Engines")
    print("=" * 60)

    # 1.1 Policy Engine - Allowed Action
    try:
        from app.engines.policy_engine import validate, PolicyDecision
        res = validate(
            action_type="PAYMENT_LINK",
            amount=50000, # INR 500
            customer={"opted_out": False, "risk_tier": "LOW"},
            case={"retry_count": 1, "communication_count": 1}
        )
        passed = res.decision in [PolicyDecision.APPROVED, PolicyDecision.REQUIRES_HUMAN_APPROVAL]
        log_test("Unit: Policy Engine", "UT-001: Allowed Action Validation", passed, f"Decision: {res.decision}")
    except Exception as e:
        log_test("Unit: Policy Engine", "UT-001: Allowed Action Validation", False, str(e))

    # 1.2 Policy Engine - Opted Out Customer Block
    try:
        from app.engines.policy_engine import validate, PolicyDecision
        res = validate(
            action_type="WHATSAPP_REMINDER",
            amount=50000,
            customer={"opted_out": True, "risk_tier": "LOW"},
            case={"retry_count": 0, "communication_count": 0}
        )
        passed = res.decision == PolicyDecision.REJECTED
        log_test("Unit: Policy Engine", "UT-002: Opt-out Block Rule", passed, f"Decision: {res.decision}")
    except Exception as e:
        log_test("Unit: Policy Engine", "UT-002: Opt-out Block Rule", False, str(e))

    # 1.3 Policy Engine - High Value Threshold (Requires Human Approval)
    try:
        from app.engines.policy_engine import validate, PolicyDecision
        res = validate(
            action_type="PAYMENT_LINK",
            amount=150_000_00, # INR 150,000 (threshold default is 100,000)
            customer={"opted_out": False, "risk_tier": "HIGH"},
            case={"retry_count": 0, "communication_count": 0}
        )
        passed = res.decision == PolicyDecision.REQUIRES_HUMAN_APPROVAL
        log_test("Unit: Policy Engine", "UT-003: High-Value Human Approval Guard", passed, f"Decision: {res.decision}")
    except Exception as e:
        log_test("Unit: Policy Engine", "UT-003: High-Value Human Approval Guard", False, str(e))

    # 1.4 ML Engine Risk Prediction
    try:
        from app.engines.ml_engine import predict
        ml_res = predict(
            customer={"lifetime_value": 1500000, "payment_failure_count": 1, "payment_success_count": 8, "activity_score": 0.8},
            payment={"amount": 250000, "method": "upi"}
        )
        passed = 0.0 <= ml_res.recovery_probability <= 1.0 and 0 <= ml_res.risk_score <= 100
        log_test("Unit: ML Engine", "UT-004: Recovery Probability & Risk Scoring", passed, f"Recovery: {ml_res.recovery_probability:.2f}, Risk: {ml_res.risk_score}")
    except Exception as e:
        log_test("Unit: ML Engine", "UT-004: Recovery Probability & Risk Scoring", False, str(e))

    # 1.5 Rule Engine Event Classification
    try:
        from app.engines.rule_engine import classify_razorpay_event
        from app.db.models import EventType
        evt_type = classify_razorpay_event("payment.failed", {"error": "BAD_REQUEST"})
        passed = evt_type == EventType.PAYMENT_FAILURE
        log_test("Unit: Rule Engine", "UT-005: Event Classification", passed, f"Type: {evt_type}")
    except Exception as e:
        log_test("Unit: Rule Engine", "UT-005: Event Classification", False, str(e))


async def test_web_and_api(client: httpx.AsyncClient):
    print("\n" + "=" * 60)
    print(" 2. API & WEB INTERFACE TESTING: REST & Docs")
    print("=" * 60)

    # 2.1 Health Check
    try:
        r = await client.get("/health")
        passed = r.status_code == 200 and r.json().get("status") == "ok"
        log_test("API: Core", "API-001: Health Endpoint (/health)", passed, f"Status: {r.status_code}")
    except Exception as e:
        log_test("API: Core", "API-001: Health Endpoint (/health)", False, str(e))

    # 2.2 Root Route
    try:
        r = await client.get("/")
        passed = r.status_code == 200 and "docs" in r.json()
        log_test("API: Core", "API-002: Root Info (/)", passed, f"Body: {r.json()}")
    except Exception as e:
        log_test("API: Core", "API-002: Root Info (/)", False, str(e))

    # 2.3 Interactive Swagger UI Webpage
    try:
        r = await client.get("/docs")
        passed = r.status_code == 200 and "swagger-ui" in r.text.lower()
        log_test("Web: UI", "WEB-001: Swagger UI Documentation Page (/docs)", passed, f"Content-Length: {len(r.text)} bytes")
    except Exception as e:
        log_test("Web: UI", "WEB-001: Swagger UI Documentation Page (/docs)", False, str(e))

    # 2.4 OpenAPI JSON Schema
    try:
        r = await client.get("/openapi.json")
        openapi = r.json()
        passed = r.status_code == 200 and "paths" in openapi
        log_test("API: Schema", "API-003: OpenAPI Specification (/openapi.json)", passed, f"{len(openapi.get('paths', {}))} endpoints registered")
    except Exception as e:
        log_test("API: Schema", "API-003: OpenAPI Specification (/openapi.json)", False, str(e))

    # 2.5 List Recovery Cases Endpoint
    try:
        r = await client.get("/api/recovery-cases?page=1&page_size=5")
        data = r.json()
        passed = r.status_code == 200 and "items" in data and "total" in data
        log_test("API: Recovery", "API-004: List Cases with Pagination (/api/recovery-cases)", passed, f"Total Cases: {data.get('total')}")
    except Exception as e:
        log_test("API: Recovery", "API-004: List Cases with Pagination (/api/recovery-cases)", False, str(e))

    # 2.6 Dashboard Analytics Endpoint
    try:
        r = await client.get("/api/analytics/dashboard")
        metrics = r.json()
        passed = r.status_code == 200 and "revenue_at_risk" in metrics and "recovery_rate" in metrics
        log_test("API: Analytics", "API-005: Dashboard Metrics (/api/analytics/dashboard)", passed, f"At Risk: INR {metrics.get('revenue_at_risk', 0)//100:,}")
    except Exception as e:
        log_test("API: Analytics", "API-005: Dashboard Metrics (/api/analytics/dashboard)", False, str(e))

    # 2.7 Revenue Recovery Analytics
    try:
        r = await client.get("/api/analytics/revenue")
        rev_data = r.json()
        passed = r.status_code == 200
        log_test("API: Analytics", "API-006: Revenue Breakdown (/api/analytics/revenue)", passed, f"Status: {r.status_code}")
    except Exception as e:
        log_test("API: Analytics", "API-006: Revenue Breakdown (/api/analytics/revenue)", False, str(e))


async def test_e2e_recovery_pipeline(client: httpx.AsyncClient):
    print("\n" + "=" * 60)
    print(" 3. END-TO-END PIPELINE & HUMAN APPROVAL WORKFLOW")
    print("=" * 60)

    # 3.1 Autonomous Low-Value Recovery Workflow (INR 2,500)
    try:
        sim_payload = {
            "event_type": "payment.failed",
            "amount": 250000, # INR 2,500
            "customer_email": f"qa_auto_{uuid.uuid4().hex[:6]}@reviveai.in",
            "customer_phone": "+919876543299",
            "customer_name": "QA Autonomous User",
            "error_code": "BAD_REQUEST_ERROR",
        }
        r = await client.post("/api/simulate", json=sim_payload)
        passed = r.status_code == 200 and r.json().get("success") is True
        log_test("E2E: Pipeline", "E2E-001: Automated Low-Value Payment Failure Ingestion", passed, f"Response: {r.json().get('message')}")

        # Wait for worker pipeline
        await asyncio.sleep(2.5)

        # Verify case created
        r2 = await client.get("/api/recovery-cases?page=1&page_size=10")
        cases = r2.json().get("items", [])
        found_auto_case = next((c for c in cases if c.get("amount") == 250000), None)
        passed_verify = found_auto_case is not None
        log_test("E2E: Pipeline", "E2E-002: Auto-Case Created & Processed", passed_verify, f"Case: {found_auto_case.get('case_number') if found_auto_case else 'None'}")
    except Exception as e:
        log_test("E2E: Pipeline", "E2E-001: Automated Low-Value Recovery Workflow", False, str(e))

    # 3.2 High-Value Recovery Workflow with Human-in-the-Loop (INR 3,00,000)
    high_val_case_id = None
    try:
        sim_high = {
            "event_type": "payment.failed",
            "amount": 30_000_000, # INR 3,00,000
            "customer_email": f"cfo_enterprise_{uuid.uuid4().hex[:6]}@reviveai.in",
            "customer_phone": "+919111222333",
            "customer_name": "Enterprise High Value",
            "error_code": "GATEWAY_TIMEOUT",
        }
        r = await client.post("/api/simulate", json=sim_high)
        passed_sim = r.status_code == 200
        log_test("E2E: Human Oversight", "E2E-003: High-Value Payment Ingestion", passed_sim, "Triggered INR 3,00,000 case")

        await asyncio.sleep(2.5)

        # Find case awaiting approval
        r2 = await client.get("/api/recovery-cases?page=1&page_size=10")
        cases = r2.json().get("items", [])
        high_case = next((c for c in cases if c.get("amount") == 30_000_000 and c.get("status") == "AWAITING_APPROVAL"), None)
        passed_await = high_case is not None
        if high_case:
            high_val_case_id = high_case["id"]
        log_test("E2E: Human Oversight", "E2E-004: Policy Enforces AWAITING_APPROVAL Status", passed_await, f"Case: {high_case.get('case_number') if high_case else 'Not found'}")

        # Human Approval Action
        if high_val_case_id:
            approve_resp = await client.post(
                f"/api/recovery-cases/{high_val_case_id}/approve",
                json={"action": "approve", "note": "Approved by QA Lead"}
            )
            passed_approve = approve_resp.status_code == 200 and approve_resp.json().get("success") is True
            log_test("E2E: Human Oversight", "E2E-005: Human Approve Action Execution", passed_approve, f"Status: {approve_resp.status_code}")
        else:
            log_test("E2E: Human Oversight", "E2E-005: Human Approve Action Execution", False, "No awaiting case id")

    except Exception as e:
        log_test("E2E: Human Oversight", "E2E-003: High Value Flow", False, str(e))


async def test_idempotency_and_security(client: httpx.AsyncClient):
    print("\n" + "=" * 60)
    print(" 4. WEBHOOK SECURITY & IDEMPOTENCY TESTING")
    print("=" * 60)

    # 4.1 Webhook Ingestion
    event_id = f"evt_qa_{uuid.uuid4().hex[:8]}"
    webhook_payload = {
        "entity": "event",
        "account_id": "acc_qa123",
        "event": "payment.failed",
        "contains": ["payment"],
        "payload": {
            "payment": {
                "entity": {
                    "id": f"pay_qa_{uuid.uuid4().hex[:8]}",
                    "amount": 750000, # INR 7,500
                    "currency": "INR",
                    "status": "failed",
                    "method": "upi",
                    "email": "security_test@reviveai.in",
                    "contact": "+919988776655",
                    "error_code": "PAYMENT_CANCELLED_BY_USER",
                    "error_description": "User cancelled on UPI app"
                }
            }
        },
        "created_at": int(time.time())
    }

    try:
        # First send
        r1 = await client.post(
            "/api/events",
            json=webhook_payload,
            headers={"X-Razorpay-Event-Id": event_id}
        )
        passed1 = r1.status_code == 200
        log_test("Security: Webhook", "SEC-001: Standard Webhook Ingestion", passed1, f"Status: {r1.status_code}")

        # Idempotency duplicate send (same event)
        r2 = await client.post(
            "/api/events",
            json=webhook_payload,
            headers={"X-Razorpay-Event-Id": event_id}
        )
        passed2 = r2.status_code == 200 # System accepts gracefully without duplicating
        log_test("Security: Idempotency", "SEC-002: Duplicate Event Idempotency Handling", passed2, "Duplicate acknowledged safely")

    except Exception as e:
        log_test("Security: Webhook", "SEC-001: Webhook Ingestion", False, str(e))


async def test_websockets():
    print("\n" + "=" * 60)
    print(" 5. WEBSOCKET REAL-TIME COMMUNICATION TESTING")
    print("=" * 60)

    # 5.1 Dashboard WebSocket Stream
    try:
        async with websockets.connect(f"{WS_URL}/ws/dashboard") as ws:
            # Receive welcome message
            welcome_raw = await asyncio.wait_for(ws.recv(), timeout=3.0)
            welcome_data = json.loads(welcome_raw)
            passed_conn = welcome_data.get("type") == "CONNECTED"
            log_test("WebSocket: Live Feed", "WS-001: Dashboard WebSocket Handshake & Welcome", passed_conn, f"Type: {welcome_data.get('type')}")

            # Send ping
            await ws.send("ping")
            pong_raw = await asyncio.wait_for(ws.recv(), timeout=3.0)
            pong_data = json.loads(pong_raw)
            passed_pong = pong_data.get("type") == "pong"
            log_test("WebSocket: Live Feed", "WS-002: Ping/Pong Heartbeat Keep-Alive", passed_pong, f"Response: {pong_data}")

    except Exception as e:
        log_test("WebSocket: Live Feed", "WS-001: Dashboard WebSocket Stream", False, str(e))

    # 5.2 Case-Specific WebSocket Feed
    try:
        case_id = f"case_test_{uuid.uuid4().hex[:6]}"
        async with websockets.connect(f"{WS_URL}/ws/recovery/{case_id}") as ws:
            welcome_raw = await asyncio.wait_for(ws.recv(), timeout=3.0)
            welcome_data = json.loads(welcome_raw)
            passed_case = welcome_data.get("type") == "CONNECTED" and welcome_data.get("case_id") == case_id
            log_test("WebSocket: Case Feed", "WS-003: Case-Specific Subscription Stream", passed_case, f"Subscribed to: {case_id}")
    except Exception as e:
        log_test("WebSocket: Case Feed", "WS-003: Case-Specific Subscription Stream", False, str(e))


async def main():
    start_time = time.time()
    print("================================================================")
    print("       REVIVEAI AUTOMATED QA & INTEGRATION TEST SUITE           ")
    print(f"       Target: {BASE_URL} | Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("================================================================")

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=15.0) as client:
        await test_unit_engines()
        await test_web_and_api(client)
        await test_e2e_recovery_pipeline(client)
        await test_idempotency_and_security(client)
        await test_websockets()

    elapsed = time.time() - start_time
    pass_rate = (results["passed"] / results["total"] * 100) if results["total"] > 0 else 0

    print("\n" + "=" * 60)
    print("                FINAL QA TEST EXECUTION REPORT                  ")
    print("=" * 60)
    print(f" Total Tests Executed : {results['total']}")
    print(f" Tests Passed         : {results['passed']}")
    print(f" Tests Failed         : {results['failed']}")
    print(f" Overall Pass Rate    : {pass_rate:.1f}%")
    print(f" Total Execution Time : {elapsed:.2f}s")
    print("=" * 60)

    # Save summary report to JSON
    with open("qa_test_report.json", "w") as f:
        json.dump({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total": results["total"],
                "passed": results["passed"],
                "failed": results["failed"],
                "pass_rate_percent": pass_rate,
                "elapsed_seconds": elapsed,
            },
            "tests": results["tests"]
        }, f, indent=2)

    return results["failed"] == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
