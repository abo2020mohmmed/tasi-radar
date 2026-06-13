import os
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from app.database import get_subscribers
from app.scanner import run_market_scan, get_filtered_stocks
from app.email_service import send_alert_email
from dotenv import load_dotenv

load_dotenv()

# Initialize APScheduler
scheduler = BackgroundScheduler()

def daily_market_scan_job():
    """Daily market close job: Scrapes TASI, evaluates user filters, and sends emails."""
    print("[SCHEDULER] Initiating daily TASI market close scan...")
    try:
        # 1. Fetch fresh stock scanner metrics (forcing refresh)
        scan_results = run_market_scan(force_refresh=True)
        if not scan_results:
            print("[SCHEDULER] Daily scan completed, but no stock data was retrieved. Skipping email alerts.")
            return

        # 2. Get active subscribers
        subscribers = get_subscribers()
        print(f"[SCHEDULER] Found {len(subscribers)} active subscribers to alert.")

        # 3. Match filters and distribute custom reports
        sent_count = 0
        for sub in subscribers:
            email = sub["email"]
            filters = {
                "sector_filter": sub["sector_filter"],
                "min_liquidity": sub["min_liquidity"],
                "min_rvol": sub["min_rvol"],
                "min_score": sub["min_score"],
                "force_bullish": sub["force_bullish"],
                "enable_rvol_filter": sub["enable_rvol_filter"],
                "enable_st_filter": sub["enable_st_filter"]
            }

            # Filter stocks based on subscriber settings
            matched_stocks = get_filtered_stocks(
                scan_results=scan_results,
                sector=sub["sector_filter"],
                min_liquidity_m=sub["min_liquidity"],
                min_rvol=sub["min_rvol"],
                min_score=sub["min_score"],
                force_bullish=bool(sub["force_bullish"]),
                enable_rvol_filter=bool(sub["enable_rvol_filter"]),
                enable_st_filter=bool(sub["enable_st_filter"])
            )

            # Send the email report
            success = send_alert_email(email, matched_stocks, filters)
            if success:
                sent_count += 1

        print(f"[SCHEDULER] Daily alerts distribution completed successfully. Sent: {sent_count}/{len(subscribers)}.")
    except Exception as e:
        print(f"[SCHEDULER] Critical error in daily scan job: {e}")

def start_scheduler():
    """Starts the background worker scheduler."""
    scan_time = os.getenv("SCAN_TIME_AST", "15:30")
    try:
        hour, minute = map(int, scan_time.split(":"))
    except ValueError:
        hour, minute = 15, 30

    # Saudi Market (TASI) operates Sunday-Thursday.
    trigger = CronTrigger(
        day_of_week='sun,mon,tue,wed,thu',
        hour=hour,
        minute=minute,
        timezone='Asia/Riyadh'
    )
    
    scheduler.add_job(
        id='daily_market_scan',
        func=daily_market_scan_job,
        trigger=trigger,
        replace_existing=True
    )
    
    scheduler.start()
    print(f"[SCHEDULER] Background worker successfully started. Scheduled daily scan for Sunday-Thursday at {hour:02d}:{minute:02d} AST.")

def trigger_daily_scan_now():
    """Utility function to manually trigger a daily scan and alert sequence for testing."""
    print("[SCHEDULER] Manually triggering daily scan job now for testing...")
    daily_market_scan_job()
