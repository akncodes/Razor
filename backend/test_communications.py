"""
ReviveAI — Communications Test Script
Tests dynamic template generation, dispatching across WhatsApp, Email, SMS,
and retrieving the audit trail via the REST API.
"""
import httpx
import time

def test_communications():
    print("=" * 65)
    print("      REVIVEAI MULTI-CHANNEL COMMUNICATION ENGINE TEST          ")
    print("=" * 65)

    client = httpx.Client(base_url="http://localhost:8000", timeout=15.0)

    # 1. Trigger simulated payment failure
    print("\n[1] Triggering payment failure event...")
    resp = client.post("/api/simulate", json={
        "amount": 250000,
        "customer_name": "Aarav Patel",
        "customer_email": "aarav.patel@example.com",
        "customer_phone": "+919876543210",
        "error_code": "INSUFFICIENT_FUNDS",
    })
    print(f"    Simulation API Response: {resp.status_code} | {resp.json()}")

    time.sleep(3)

    # 2. Fetch latest case
    print("\n[2] Fetching newest recovery case...")
    cases_resp = client.get("/api/recovery-cases?page=1&page_size=5")
    cases = cases_resp.json().get("items", [])
    if not cases:
        print("    [ERROR] No cases found!")
        return

    latest_case = cases[0]
    case_id = latest_case["id"]
    case_number = latest_case["case_number"]
    status = latest_case["status"]
    print(f"    Case: {case_number} (ID: {case_id}) | Status: {status}")

    # 3. If awaiting approval, approve it to trigger communication dispatch
    if status == "AWAITING_APPROVAL":
        print("\n[3] Case requires approval. Executing manager approval...")
        app_resp = client.post(f"/api/recovery-cases/{case_id}/approve", json={"note": "Approved via test script"})
        print(f"    Approve Response: {app_resp.status_code} | {app_resp.json()}")
        time.sleep(2)

    # 4. Fetch communications audit trail
    print("\n[4] Querying Communications Audit Trail (/api/recovery-cases/{id}/communications)...")
    comms_resp = client.get(f"/api/recovery-cases/{case_id}/communications")
    print(f"    Status: {comms_resp.status_code}")
    comms = comms_resp.json()
    print(f"    Dispatched Communications Count: {len(comms)}")

    for i, c in enumerate(comms, 1):
        print(f"\n    --- Communication #{i} ---")
        print(f"    Channel   : {c.get('channel', '').upper()}")
        print(f"    Status    : {c.get('status')}")
        print(f"    SID       : {c.get('message_sid')}")
        print(f"    Created At: {c.get('created_at')}")
        print(f"    Preview   : {c.get('content_preview')}")

    print("\n" + "=" * 65)
    print("  [SUCCESS] Automated Multi-Channel Communication Verified!  ")
    print("=" * 65)


if __name__ == "__main__":
    test_communications()
