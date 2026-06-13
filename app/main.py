import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from app.database import init_db, add_subscriber, remove_subscriber
from app.scanner import run_market_scan, fetch_stock_news, run_manual_scan
from app.scheduler import start_scheduler, trigger_daily_scan_now

# Lifespan events to set up DB and Scheduler
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    print("[BACKEND] Initializing SQLite database...")
    init_db()
    print("[BACKEND] Starting background scheduler...")
    start_scheduler()
    yield
    # Shutdown actions (if any)
    print("[BACKEND] Shutting down application...")

app = FastAPI(
    title="TASI RADAR API",
    description="Backend services for scanning Saudi Market (TASI) stock indicators and managing subscriber alerts.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for local testing/deployment flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic data schemas for API requests
class SubscriptionRequest(BaseModel):
    email: EmailStr
    sector_filter: str = "All"
    min_liquidity: float = 5.0
    min_rvol: float = 1.2
    min_score: int = 0
    force_bullish: int = 0
    enable_rvol_filter: int = 0
    enable_st_filter: int = 0

@app.get("/api/scan")
def get_stock_scan(
    force: bool = False,
    mode: str = "radar",
    timeframe: str = "Daily",
    sma_period: int = 50,
    rsi_threshold: float = 30.0,
    adx_threshold: float = 20.0,
    min_volume: float = 50000.0
):
    """Retrieve computed stock statistics and indicators for TASI list."""
    print(f"[BACKEND] /api/scan endpoint request started. Mode: {mode}")
    try:
        if mode == "manual":
            results = run_manual_scan(
                timeframe=timeframe,
                sma_period=sma_period,
                rsi_threshold=rsi_threshold,
                adx_threshold=adx_threshold,
                min_volume=min_volume
            )
        else:
            results = run_market_scan(force_refresh=force)
        print(f"[BACKEND] /api/scan successfully processed. Stocks count: {len(results)}")
        return {"success": True, "count": len(results), "data": results}
    except Exception as e:
        print(f"[BACKEND ERROR] /api/scan failed: {e}")
        raise HTTPException(status_code=500, detail=f"Scanner execution error: {str(e)}")

@app.get("/api/news")
def get_stock_news(symbol: str = Query(..., description="TASI Stock Symbol (e.g. 1150.SR)")):
    """Retrieve Google News headlines for a specific TASI stock symbol."""
    print(f"[BACKEND] /api/news request for symbol: {symbol}")
    try:
        news_items = fetch_stock_news(symbol)
        print(f"[BACKEND] /api/news returned {len(news_items)} articles for symbol: {symbol}")
        return {"success": True, "count": len(news_items), "data": news_items}
    except Exception as e:
        print(f"[BACKEND ERROR] /api/news failed for symbol {symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch stock news: {str(e)}")

@app.get("/api/ticker-price")
def get_ticker_price(symbol: str = Query(..., description="Ticker symbol e.g. 1150.SR or AAPL")):
    """Fetch real-time stock price and percentage change using yfinance."""
    print(f"[BACKEND] /api/ticker-price request for symbol: {symbol}")
    try:
        import yfinance as yf
        target_symbol = symbol.strip()
        if target_symbol.isdigit() and len(target_symbol) == 4:
            target_symbol = f"{target_symbol}.SR"
        
        ticker = yf.Ticker(target_symbol)
        info = ticker.fast_info
        price = info.get('lastPrice')
        change = info.get('regularMarketChangePercent') or 0.0
        
        if price is None:
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = float(hist['Close'].iloc[-1])
                open_p = float(hist['Open'].iloc[-1])
                if open_p != 0:
                    change = ((price - open_p) / open_p) * 100
                else:
                    change = 0.0
        
        if price is not None:
            return {
                "success": True,
                "symbol": target_symbol,
                "price": float(price),
                "change": float(change)
            }
        else:
            from app.scanner import _scanner_cache
            if _scanner_cache:
                for s in _scanner_cache:
                    if s["symbol"] == target_symbol or s["symbol"].replace(".SR", "") == target_symbol:
                        return {
                            "success": True,
                            "symbol": s["symbol"],
                            "price": s["price"],
                            "change": s["change_percent"]
                        }
            raise HTTPException(status_code=404, detail="Price not found for the ticker")
    except Exception as e:
        print(f"[BACKEND ERROR] /api/ticker-price failed for symbol {symbol}: {e}")
        try:
            from app.scanner import _scanner_cache
            target_symbol = symbol.strip()
            if target_symbol.isdigit() and len(target_symbol) == 4:
                target_symbol = f"{target_symbol}.SR"
            if _scanner_cache:
                for s in _scanner_cache:
                    if s["symbol"] == target_symbol or s["symbol"].replace(".SR", "") == target_symbol:
                        return {
                            "success": True,
                            "symbol": s["symbol"],
                            "price": s["price"],
                            "change": s["change_percent"]
                        }
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/subscribe")
def subscribe_alerts(req: SubscriptionRequest):
    """Subscribe a user's email address with specified alert filters."""
    success = add_subscriber(
        email=req.email,
        sector_filter=req.sector_filter,
        min_liquidity=req.min_liquidity,
        min_rvol=req.min_rvol,
        min_score=req.min_score,
        force_bullish=req.force_bullish,
        enable_rvol_filter=req.enable_rvol_filter,
        enable_st_filter=req.enable_st_filter
    )
    if success:
        return {"success": True, "message": "Successfully subscribed to daily alerts."}
    else:
        raise HTTPException(status_code=400, detail="Failed to register subscription.")

@app.get("/api/unsubscribe", response_class=HTMLResponse)
def unsubscribe_user(email: str = Query(..., description="Email to unsubscribe")):
    """Handles unsubscribe requests via direct links in emails."""
    removed = remove_subscriber(email)
    
    # Render a modern, dark-themed confirmation page
    accent_color = "#10b981" if removed else "#ef4444"
    status_title = "Unsubscribed Successfully" if removed else "Unsubscription Failed"
    status_desc = (
        f"The email address <strong>{email}</strong> has been successfully removed from our alert mailing list."
        if removed
        else f"The email address <strong>{email}</strong> was not found in our database or could not be removed."
    )

    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{status_title} - Saudi Stock Scanner</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background-color: #0f172a;
                color: #f1f5f9;
                margin: 0;
                padding: 0;
                display: flex;
                align-items: center;
                justify-content: center;
                min-height: 100vh;
            }}
            .card {{
                background-color: #1e293b;
                border-radius: 12px;
                border: 1px solid #334155;
                padding: 40px;
                max-width: 500px;
                text-align: center;
                box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
            }}
            h1 {{
                color: {accent_color};
                font-size: 24px;
                margin-top: 0;
                margin-bottom: 20px;
            }}
            p {{
                color: #cbd5e1;
                font-size: 15px;
                line-height: 1.6;
                margin-bottom: 30px;
            }}
            .btn {{
                display: inline-block;
                background-color: #10b981;
                color: #ffffff;
                text-decoration: none;
                padding: 10px 24px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 14px;
                transition: background-color 0.2s;
            }}
            .btn:hover {{
                background-color: #059669;
            }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1>{status_title}</h1>
            <p>{status_desc}</p>
            <a href="/" class="btn">Return to TASI RADAR Dashboard</a>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.post("/api/test-trigger")
def test_trigger_alerts(background_tasks: BackgroundTasks):
    """Endpoint to trigger the daily scan and distribution engine instantly (runs in background)."""
    background_tasks.add_task(trigger_daily_scan_now)
    return {"success": True, "message": "Daily scan job triggered in the background. Check logs or debug_emails/ folder."}

# Serve Frontend SPA
# We serve index.html at root, and mount other static assets under /static
@app.get("/")
def get_home():
    static_index = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")
    if os.path.exists(static_index):
        return FileResponse(static_index)
    else:
        return HTMLResponse("<h1>TASI RADAR Dashboard</h1><p>Frontend static files are missing. Place them in app/static.</p>", status_code=404)

# Mount the static directory to serve styles.css, app.js, and static assets
static_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(static_path, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_path), name="static")
