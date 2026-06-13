import os
import sys
from dotenv import load_dotenv

# Ensure the root folder is on path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import init_db, add_subscriber, get_subscribers, remove_subscriber
from app.scanner import run_market_scan, get_filtered_stocks
from app.email_service import generate_report_html, send_alert_email, DEBUG_EMAIL_DIR

def run_verification():
    print("==================================================")
    print(" VERIFYING SMART TRADER RADAR PIPELINE (TASI)")
    print("==================================================")
    
    # Load Environment
    load_dotenv()
    
    # 1. Initialize DB
    print("\n[STEP 1] Initializing SQLite Subscriber DB...")
    init_db()
    print("[OK] SQLite DB Initialized.")

    # 2. Add Test Subscriber
    print("\n[STEP 2] Adding a test subscriber with custom day-trading filters...")
    test_email = "verify_test@example.com"
    # Filter for Materials and Financials, min liquidity 1M SAR, min score 60, force bullish daily, rvol filter, st filter
    add_success = add_subscriber(
        email=test_email,
        sector_filter="Materials, Financials",
        min_liquidity=1.0,
        min_score=60,
        force_bullish=1,
        enable_rvol_filter=1,
        enable_st_filter=1
    )
    if add_success:
        print(f"[OK] Successfully added test subscriber: {test_email}")
    else:
        print("[ERROR] Failed to add subscriber.")
        sys.exit(1)

    # 3. Retrieve subscribers
    print("\n[STEP 3] Fetching subscriber list from database...")
    subs = get_subscribers()
    print(f"Active Subscribers in DB: {len(subs)}")
    for s in subs:
        print(f" - Email: {s['email']}, Sectors: {s['sector_filter']}, MinLiq: {s['min_liquidity']}M, MinScore: {s['min_score']}, ForceBullish: {s['force_bullish']}, RVOLFilter: {s['enable_rvol_filter']}, STFilter: {s['enable_st_filter']}")
    
    # Verify our test subscriber is present
    emails = [s['email'] for s in subs]
    if test_email not in emails:
        print("[ERROR] Test subscriber not found in database records!")
        sys.exit(1)
    
    # 4. Fetch market data & compute indicators
    print("\n[STEP 4] Fetching TASI market data and calculating technical indicators (this might take a few seconds)...")
    results = run_market_scan(force_refresh=True)
    print(f"[OK] Fetched and processed data for {len(results)} TASI stocks.")
    
    # Print sample stocks
    print("\nFirst 3 processed stocks:")
    for stock in results[:3]:
        print(f" - {stock['symbol']} ({stock['name']}): Price={stock['price']} SAR, Change={stock['change_percent']}%, RVOL={stock['rvol']}, Score={stock['score']}, Status={stock['status']}, Value={(stock['daily_value']/1000000.0):.1f}M SAR")

    # 5. Apply User Filters
    print("\n[STEP 5] Matching stocks against the test subscriber's filters...")
    target_sub = next(s for s in subs if s['email'] == test_email)
    matched = get_filtered_stocks(
        scan_results=results,
        sector=target_sub['sector_filter'],
        min_liquidity_m=target_sub['min_liquidity'],
        min_rvol=target_sub['min_rvol'],
        min_score=target_sub['min_score'],
        force_bullish=bool(target_sub['force_bullish']),
        enable_rvol_filter=bool(target_sub['enable_rvol_filter']),
        enable_st_filter=bool(target_sub['enable_st_filter'])
    )
    print(f"[OK] Found {len(matched)} matching stocks for filters (Sector: Materials/Financials, MinLiq >= 1.0M, MinScore >= 60, ForceBullish, RVOL > 1.0, ST Bullish).")
    for m in matched:
        print(f"   [MATCH] {m['symbol']} ({m['name']}) -> Price: {m['price']} SAR, Change: {m['change_percent']}%, RVOL: {m['rvol']}, Score: {m['score']}, Status: {m['status']}")

    # 6. Generate and send mock HTML email report
    print("\n[STEP 6] Generating HTML report email...")
    filters = {
        "sector_filter": target_sub['sector_filter'],
        "min_liquidity": target_sub['min_liquidity'],
        "min_rvol": target_sub['min_rvol'],
        "min_score": target_sub['min_score'],
        "force_bullish": target_sub['force_bullish'],
        "enable_rvol_filter": target_sub['enable_rvol_filter'],
        "enable_st_filter": target_sub['enable_st_filter']
    }
    
    # Run send_alert_email in debug/demo mode
    print("Delivering report (local demo mode output)...")
    email_success = send_alert_email(test_email, matched, filters)
    if email_success:
        print("[OK] Mock alert email successfully written to local disk.")
        # Find latest file in debug_emails
        files = os.listdir(DEBUG_EMAIL_DIR)
        latest_file = max([os.path.join(DEBUG_EMAIL_DIR, f) for f in files if f.endswith('.html')], key=os.path.getmtime)
        print(f"   Mock Email Location: {latest_file}")
    else:
        print("[ERROR] Failed to write mock email.")
        sys.exit(1)

    # Clean up test subscriber
    print("\n[STEP 7] Cleaning up test subscriber records from DB...")
    removed = remove_subscriber(test_email)
    if removed:
        print("[OK] Test subscriber unsubscribed and cleaned up successfully.")
    else:
        print("[ERROR] Cleanup failed.")

    print("\n==================================================")
    print(" VERIFICATION SUCCESSFUL: ALL MODULES WORKING")
    print("==================================================")

if __name__ == "__main__":
    run_verification()
