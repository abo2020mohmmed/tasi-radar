import datetime
import time
import pandas as pd
import numpy as np
import yfinance as yf
from typing import List, Dict, Any

# Curated list of major TASI stocks with symbols, names, and sectors
TASI_STOCKS = [
    {"symbol": "2222.SR", "name": "Saudi Aramco", "sector": "Energy"},
    {"symbol": "1120.SR", "name": "Al Rajhi Bank", "sector": "Financials"},
    {"symbol": "1180.SR", "name": "Saudi National Bank (SNB)", "sector": "Financials"},
    {"symbol": "2010.SR", "name": "SABIC", "sector": "Materials"},
    {"symbol": "7010.SR", "name": "stc", "sector": "Telecommunication Services"},
    {"symbol": "1150.SR", "name": "Alinma Bank", "sector": "Financials"},
    {"symbol": "5110.SR", "name": "Saudi Electricity Company", "sector": "Utilities"},
    {"symbol": "2280.SR", "name": "Almarai Company", "sector": "Consumer Staples"},
    {"symbol": "1211.SR", "name": "Ma'aden", "sector": "Materials"},
    {"symbol": "4003.SR", "name": "Extra", "sector": "Consumer Discretionary"},
    {"symbol": "1010.SR", "name": "Riyad Bank", "sector": "Financials"},
    {"symbol": "4300.SR", "name": "Dar Al Arkan", "sector": "Real Estate"},
    {"symbol": "4009.SR", "name": "Dr. Sulaiman Al Habib Medical Group", "sector": "Healthcare"},
    {"symbol": "7020.SR", "name": "Mobily", "sector": "Telecommunication Services"},
    {"symbol": "7030.SR", "name": "Zain Saudi", "sector": "Telecommunication Services"},
    {"symbol": "8010.SR", "name": "Tawuniya", "sector": "Insurance"},
    {"symbol": "8210.SR", "name": "Bupa Arabia", "sector": "Insurance"},
    {"symbol": "1140.SR", "name": "Bank AlBilad", "sector": "Financials"},
    {"symbol": "1060.SR", "name": "SAB (Saudi Awwal Bank)", "sector": "Financials"},
    {"symbol": "1050.SR", "name": "Banque Saudi Fransi", "sector": "Financials"},
    {"symbol": "1020.SR", "name": "Bank AlJazira", "sector": "Financials"},
    {"symbol": "1080.SR", "name": "Arab National Bank", "sector": "Financials"},
    {"symbol": "2290.SR", "name": "Herfy Food Services", "sector": "Consumer Discretionary"},
    {"symbol": "3020.SR", "name": "Yamama Cement", "sector": "Materials"},
    {"symbol": "3030.SR", "name": "Saudi Cement", "sector": "Materials"},
    {"symbol": "3060.SR", "name": "Yanbu Cement", "sector": "Materials"},
    {"symbol": "4001.SR", "name": "Abdullah Al Othaim Markets", "sector": "Consumer Staples"},
    {"symbol": "4002.SR", "name": "Mouwasat Medical Services", "sector": "Healthcare"},
    {"symbol": "4004.SR", "name": "Dallah Healthcare", "sector": "Healthcare"},
    {"symbol": "2020.SR", "name": "SABIC Agri-Nutrients", "sector": "Materials"},
    {"symbol": "2330.SR", "name": "Advanced Petrochemical Company", "sector": "Materials"},
    {"symbol": "2350.SR", "name": "Saudi Kayan", "sector": "Materials"},
    {"symbol": "2080.SR", "name": "Tasnee", "sector": "Materials"},
    {"symbol": "4090.SR", "name": "Taiba Investments", "sector": "Real Estate"},
    {"symbol": "4100.SR", "name": "Makkah Construction", "sector": "Real Estate"},
    {"symbol": "4040.SR", "name": "SAPTCO", "sector": "Industrials"},
    {"symbol": "4030.SR", "name": "Bahri", "sector": "Industrials"},
    {"symbol": "4190.SR", "name": "Jarir Marketing Company", "sector": "Consumer Discretionary"},
    {"symbol": "1810.SR", "name": "Seera Group Holding", "sector": "Consumer Discretionary"},
    {"symbol": "4250.SR", "name": "Jabal Omar Development Company", "sector": "Real Estate"},
    {"symbol": "2050.SR", "name": "Savola Group", "sector": "Consumer Staples"},
    {"symbol": "6001.SR", "name": "Halwani Bros", "sector": "Consumer Staples"},
    {"symbol": "2170.SR", "name": "Alujain Corporation", "sector": "Materials"},
    {"symbol": "2310.SR", "name": "SIPCHEM", "sector": "Materials"},
    {"symbol": "2060.SR", "name": "Nama Chemicals", "sector": "Materials"},
    {"symbol": "4140.SR", "name": "SADAFCO", "sector": "Consumer Staples"},
    {"symbol": "2190.SR", "name": "SISCO", "sector": "Industrials"},
    {"symbol": "4050.SR", "name": "SASCO", "sector": "Consumer Discretionary"},
    {"symbol": "4200.SR", "name": "Aldrees Petroleum", "sector": "Energy"},
    {"symbol": "4220.SR", "name": "Emaar Economic City", "sector": "Real Estate"},
    {"symbol": "4230.SR", "name": "Red Sea International", "sector": "Industrials"},
    {"symbol": "4240.SR", "name": "Fawaz Alhokair (Cenomi Retail)", "sector": "Consumer Discretionary"},
    {"symbol": "4290.SR", "name": "Al Khaleej Training", "sector": "Consumer Discretionary"},
    {"symbol": "1831.SR", "name": "Maharah Human Resources", "sector": "Industrials"},
    {"symbol": "1830.SR", "name": "L'Azurde", "sector": "Consumer Discretionary"}
]

# Cache configuration (Fast 2 minutes cache for active day trading)
CACHE_DURATION = 120
_scanner_cache = None
_last_fetch_time = 0

def compute_adx(df: pd.DataFrame, period: int = 14) -> float:
    """
    Computes ADX (Average Directional Index) for a daily DataFrame.
    """
    if len(df) < period * 2:
        return 15.0  # Safe default if historical data is insufficient

    high = df['High']
    low = df['Low']
    close = df['Close']

    delta_high = high.diff()
    delta_low = -low.diff()

    plus_dm = np.where((delta_high > delta_low) & (delta_high > 0), delta_high, 0.0)
    minus_dm = np.where((delta_low > delta_high) & (delta_low > 0), delta_low, 0.0)

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    tr_smooth = tr.ewm(alpha=1/period, adjust=False).mean()
    plus_dm_smooth = pd.Series(plus_dm, index=df.index).ewm(alpha=1/period, adjust=False).mean()
    minus_dm_smooth = pd.Series(minus_dm, index=df.index).ewm(alpha=1/period, adjust=False).mean()

    plus_di = 100 * (plus_dm_smooth / (tr_smooth + 1e-8))
    minus_di = 100 * (minus_dm_smooth / (tr_smooth + 1e-8))

    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di + 1e-8)
    adx = dx.ewm(alpha=1/period, adjust=False).mean()

    return float(adx.iloc[-1])

def compute_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    """
    Computes SuperTrend indicator for a DataFrame containing High, Low, and Close columns.
    Returns the DataFrame with additional columns: 'supertrend' and 'supertrend_dir' (1 for bullish, -1 for bearish).
    """
    if len(df) < period:
        # Fallback if too few rows
        df_res = df.copy()
        df_res['supertrend'] = df_res['Close']
        df_res['supertrend_dir'] = 1
        return df_res

    high = df['High']
    low = df['Low']
    close = df['Close']

    # Calculate ATR (Average True Range)
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    # Wilder's smoothing ATR
    atr = tr.ewm(alpha=1/period, adjust=False).mean()

    hl2 = (high + low) / 2
    basic_upper = hl2 + (multiplier * atr)
    basic_lower = hl2 - (multiplier * atr)

    final_upper = np.zeros(len(df))
    final_lower = np.zeros(len(df))
    supertrend = np.zeros(len(df))
    trend_dir = np.zeros(len(df))

    # Initialize first row values
    final_upper[0] = basic_upper.iloc[0]
    final_lower[0] = basic_lower.iloc[0]
    supertrend[0] = basic_upper.iloc[0]
    trend_dir[0] = -1

    for i in range(1, len(df)):
        # Calculate Upper Band
        if basic_upper.iloc[i] < final_upper[i-1] or close.iloc[i-1] > final_upper[i-1]:
            final_upper[i] = basic_upper.iloc[i]
        else:
            final_upper[i] = final_upper[i-1]

        # Calculate Lower Band
        if basic_lower.iloc[i] > final_lower[i-1] or close.iloc[i-1] < final_lower[i-1]:
            final_lower[i] = basic_lower.iloc[i]
        else:
            final_lower[i] = final_lower[i-1]

        # Calculate SuperTrend line value and direction
        if supertrend[i-1] == final_upper[i-1]:
            if close.iloc[i] > final_upper[i]:
                trend_dir[i] = 1
                supertrend[i] = final_lower[i]
            else:
                trend_dir[i] = -1
                supertrend[i] = final_upper[i]
        else:
            if close.iloc[i] < final_lower[i]:
                trend_dir[i] = -1
                supertrend[i] = final_upper[i]
            else:
                trend_dir[i] = 1
                supertrend[i] = final_lower[i]

    df_res = df.copy()
    df_res['supertrend'] = supertrend
    df_res['supertrend_dir'] = trend_dir
    return df_res

def fetch_data() -> List[Dict[str, Any]]:
    """
    Fetches live Saudi stock data from the Massive API.
    Sends the API key in the Authorization header and maps the fields.
    """
    import urllib.request
    import json
    import os
    
    api_key = os.getenv("MASSIVE_API_KEY", "BpHl4YpM2k8zBm8xK1M7S1KcjFs5Glmc")
    api_url = os.getenv("MASSIVE_API_URL", "https://api.massive.platform/v1/saudi/quotes")
    
    print(f"[SCANNER] Fetching live data from Massive API: {api_url}")
    
    req = urllib.request.Request(api_url)
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "Mozilla/5.0")
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        with urllib.request.urlopen(req, timeout=8) as response:
            if response.status == 200:
                raw_data = response.read().decode("utf-8")
                parsed = json.loads(raw_data)
                
                quotes = parsed.get("data", parsed) if isinstance(parsed, dict) else parsed
                
                if not isinstance(quotes, list):
                    print(f"[SCANNER WARNING] Massive API response data is not a list: {quotes}")
                    return []
                
                mapped_data = []
                for item in quotes:
                    try:
                        symbol = item.get("symbol") or item.get("ticker") or item.get("stockCode") or ""
                        if not symbol:
                            continue
                            
                        symbol_str = str(symbol).strip()
                        if symbol_str.isdigit() and len(symbol_str) == 4:
                            symbol_str = f"{symbol_str}.SR"
                            
                        price = item.get("price") or item.get("currentPrice") or item.get("lastPrice") or item.get("close") or 0.0
                        change_percent = item.get("changePercent") or item.get("change_percent") or item.get("percentChange") or item.get("change") or 0.0
                        rvol = item.get("rvol") or item.get("relativeVolume") or item.get("relative_volume") or 1.0
                        volume = item.get("volume") or item.get("dailyVolume") or item.get("vol") or 0.0
                        daily_value = item.get("dailyValue") or item.get("value") or item.get("turnover") or (float(price) * float(volume))
                        
                        adx = item.get("adx") or 15.0
                        score = item.get("score") or 50
                        status = item.get("status") or "تحت المراقبة"
                        
                        daily_trend = item.get("dailyTrend") or item.get("daily_trend") or True
                        hourly_trend = item.get("hourlyTrend") or item.get("hourly_trend") or True
                        m5_trend = item.get("m5Trend") or item.get("m5_trend") or False
                        signal_min_ago = item.get("signalMinAgo") or item.get("signal_min_ago") or -1
                        trend_strength = item.get("trendStrength") or item.get("trend_strength") or "ضعيف"
                        
                        name = ""
                        sector = "Financials"
                        for s in TASI_STOCKS:
                            if s["symbol"] == symbol_str or s["symbol"].replace(".SR", "") == symbol_str:
                                name = s["name"]
                                sector = s["sector"]
                                break
                                
                        if not name:
                            name = item.get("name") or symbol_str
                            sector = item.get("sector") or "Financials"
                        
                        mapped_data.append({
                            "symbol": symbol_str,
                            "name": name,
                            "sector": sector,
                            "price": float(price),
                            "change_percent": float(change_percent),
                            "daily_value": float(daily_value),
                            "rvol": float(rvol),
                            "score": int(score),
                            "status": status,
                            "daily_trend": bool(daily_trend),
                            "hourly_trend": bool(hourly_trend),
                            "m5_trend": bool(m5_trend),
                            "signal_min_ago": int(signal_min_ago),
                            "adx": float(adx),
                            "trend_strength": trend_strength
                        })
                    except Exception as e_item:
                        print(f"[SCANNER ERROR] Failed to parse item: {item}. Error: {e_item}")
                        continue
                return mapped_data
            else:
                print(f"[SCANNER ERROR] Massive API responded with status: {response.status}")
                return []
    except Exception as e:
        print(f"[SCANNER ERROR] Failed to fetch data from Massive API: {e}")
        return []

def run_market_scan(force_refresh: bool = False) -> List[Dict[str, Any]]:
    """
    Downloads Daily, Hourly, and 5-Minute historical data in bulk,
    runs technical calculations for day trading signals, scores them,
    and returns ranked stock indicators.
    """
    global _scanner_cache, _last_fetch_time
    import os

    current_time = time.time()
    
    api_key = os.getenv("MASSIVE_API_KEY")
    duration = 5 if api_key else CACHE_DURATION
    
    if not force_refresh and _scanner_cache is not None and (current_time - _last_fetch_time) < duration:
        return _scanner_cache

    if api_key:
        live_data = fetch_data()
        if live_data:
            print(f"[SCANNER] Successfully loaded {len(live_data)} stocks from Massive API.")
            live_data.sort(key=lambda x: x["score"], reverse=True)
            _scanner_cache = live_data
            _last_fetch_time = current_time
            return live_data
        else:
            print("[SCANNER WARNING] Massive API call failed or returned empty list. Falling back to yfinance...")

    tickers = [s["symbol"] for s in TASI_STOCKS]

    try:
        # Fetch multi-timeframe historical candles in bulk
        df_d = yf.download(tickers, period="1y", interval="1d", group_by="ticker", progress=False)
        df_h = yf.download(tickers, period="60d", interval="1h", group_by="ticker", progress=False)
        df_m = yf.download(tickers, period="5d", interval="5m", group_by="ticker", progress=False)
    except Exception as e:
        print(f"[SCANNER ERROR] Bulk data retrieval failed: {e}")
        if _scanner_cache is not None:
            return _scanner_cache
        return []

    results = []

    for stock in TASI_STOCKS:
        sym = stock["symbol"]
        
        try:
            # Check availability of stock data across all 3 dataframes
            has_d = sym in df_d.columns.levels[0] if isinstance(df_d.columns, pd.MultiIndex) else sym in df_d.columns
            has_h = sym in df_h.columns.levels[0] if isinstance(df_h.columns, pd.MultiIndex) else sym in df_h.columns
            has_m = sym in df_m.columns.levels[0] if isinstance(df_m.columns, pd.MultiIndex) else sym in df_m.columns

            if not (has_d and has_h and has_m):
                continue

            # 1. Daily Calculations
            stock_d = df_d[sym].dropna(subset=['Close']) if isinstance(df_d.columns, pd.MultiIndex) else df_d
            if len(stock_d) < 50:
                continue
            
            close_d = stock_d['Close']
            volume_d = stock_d['Volume']
            latest_price = float(close_d.iloc[-1])
            prev_price = float(close_d.iloc[-2]) if len(close_d) >= 2 else latest_price
            change_percent = ((latest_price - prev_price) / prev_price) * 100 if prev_price != 0 else 0.0

            # Daily SMAs
            sma_50_d = float(close_d.rolling(window=50).mean().iloc[-1])
            sma_200_d = float(close_d.rolling(window=min(200, len(close_d))).mean().iloc[-1])
            daily_trend_bullish = latest_price > sma_50_d and latest_price > sma_200_d
            
            # Daily ADX(14)
            adx_val = compute_adx(stock_d, 14)
            if adx_val > 30:
                trend_strength = "قوي"
            elif adx_val >= 20:
                trend_strength = "متوسط"
            else:
                trend_strength = "ضعيف"
            
            # Daily Turnover & RVOL
            latest_volume = float(volume_d.iloc[-1])
            avg_volume_20d = float(volume_d.rolling(window=20).mean().iloc[-1])
            rvol = latest_volume / avg_volume_20d if avg_volume_20d != 0 else 1.0
            daily_value_sar = latest_price * latest_volume

            # 2. Hourly Calculations
            stock_h = df_h[sym].dropna(subset=['Close']) if isinstance(df_h.columns, pd.MultiIndex) else df_h
            if len(stock_h) < 10:
                continue
            
            # Hourly SuperTrend (10, 3) & SMA 50
            stock_h_st = compute_supertrend(stock_h, 10, 3.0)
            hourly_st_bullish = stock_h_st['supertrend_dir'].iloc[-1] == 1
            sma_50_h = float(stock_h['Close'].rolling(window=min(50, len(stock_h))).mean().iloc[-1])
            hourly_trend_bullish = hourly_st_bullish or float(stock_h['Close'].iloc[-1]) > sma_50_h

            # 3. 5-Minute Calculations
            stock_m = df_m[sym].dropna(subset=['Close']) if isinstance(df_m.columns, pd.MultiIndex) else df_m
            if len(stock_m) < 10:
                continue
            
            stock_m_st = compute_supertrend(stock_m, 10, 3.0)
            m5_st_dir = stock_m_st['supertrend_dir']
            m5_st_bullish = m5_st_dir.iloc[-1] == 1

            # Determine consecutive bullish bars on 5m to find signal minutes offset
            consecutive_bullish_bars = 0
            if m5_st_bullish:
                for val in reversed(m5_st_dir.values):
                    if val == 1:
                        consecutive_bullish_bars += 1
                    else:
                        break
                signal_min_ago = (consecutive_bullish_bars - 1) * 5
            else:
                signal_min_ago = -1

            # 4. Smart Ranking Engine V2 (100 Points Score)
            score = 0
            
            # Daily Trend (30 points)
            if daily_trend_bullish:
                score += 30

            # Hourly Trend (25 points)
            if hourly_trend_bullish:
                score += 25

            # 5m Entry Trigger (25 points)
            if m5_st_bullish:
                score += 25

            # RVOL dynamic points
            if rvol >= 3.0:
                score += 10
            elif rvol >= 2.0:
                score += 8
            elif rvol >= 1.5:
                score += 6
            elif rvol >= 1.2:
                score += 4

            # Liquidity dynamic points
            if daily_value_sar > 500000000: # > 500M SAR
                score += 10
            elif daily_value_sar > 200000000: # > 200M SAR
                score += 8
            elif daily_value_sar > 100000000: # > 100M SAR
                score += 6
            elif daily_value_sar > 50000000: # > 50M SAR
                score += 4

            # 5. Status Mapping V2
            if score >= 90:
                status = "فرصة قوية جداً"
            elif score >= 80:
                status = "جاهز للدخول"
            elif score >= 70:
                status = "تحت المراقبة"
            elif score >= 60:
                status = "فرصة متوسطة"
            else:
                status = "ضعيف"

            results.append({
                "symbol": stock["symbol"],
                "name": stock["name"],
                "sector": stock["sector"],
                "price": float(round(latest_price, 2)),
                "change_percent": float(round(change_percent, 2)),
                "daily_value": float(round(daily_value_sar, 0)),
                "rvol": float(round(rvol, 2)),
                "score": int(score),
                "status": status,
                "daily_trend": bool(daily_trend_bullish),
                "hourly_trend": bool(hourly_trend_bullish),
                "m5_trend": bool(m5_st_bullish),
                "signal_min_ago": int(signal_min_ago),
                "adx": float(round(adx_val, 2)),
                "trend_strength": trend_strength
            })
        except Exception as ex:
            print(f"[SCANNER ERROR] Processing failed for {sym}: {ex}")
            continue

    # Sort results from highest score to lowest by default
    results.sort(key=lambda x: x["score"], reverse=True)

    _scanner_cache = results
    _last_fetch_time = current_time
    return results

def get_filtered_stocks(
    scan_results: List[Dict[str, Any]],
    sector: str,
    min_liquidity_m: float,
    min_rvol: float = 1.2,
    min_score: int = 0,
    force_bullish: bool = True,
    enable_rvol_filter: bool = True,
    enable_st_filter: bool = True
) -> List[Dict[str, Any]]:
    """Filters market scan results according to active Day-Trading widget parameters using strict 5-stage exclusions."""
    filtered = []
    for s in scan_results:
        # Sector Filter
        if sector != "All" and s["sector"] != sector:
            continue

        # Stage 1: Daily Trend (Strict Exclusion)
        if not s["daily_trend"]:
            continue

        # Stage 2: Hourly Trend (Strict Exclusion)
        if not s["hourly_trend"]:
            continue

        # Stage 3: Liquidity Filter (Strict Exclusion)
        liquidity_m = s["daily_value"] / 1000000.0
        if liquidity_m < min_liquidity_m:
            continue

        # Stage 4: RVOL Filter (Strict Exclusion)
        if s["rvol"] < min_rvol:
            continue

        # Stage 5: 5m SuperTrend Filter (Strict Exclusion on Signal Age if bullish, or ST filter check)
        if s["m5_trend"]:
            if s["signal_min_ago"] > 60:
                continue
        else:
            if enable_st_filter:
                continue

        # Score Filter (optional backup filter)
        if min_score > 0 and s["score"] < min_score:
            continue

        filtered.append(s)
    return filtered

def fetch_stock_news(symbol: str) -> List[Dict[str, Any]]:
    """
    Fetches the latest news items for a given TASI stock symbol from Google News RSS.
    Matches symbol to TASI_STOCKS name to generate a targeted search query.
    """
    import urllib.request
    import urllib.parse
    import xml.etree.ElementTree as ET
    
    # 1. Look up the company name from TASI_STOCKS
    company_name = ""
    for stock in TASI_STOCKS:
        if stock["symbol"] == symbol:
            company_name = stock["name"]
            break
            
    if not company_name:
        # Fallback if symbol is not found in TASI_STOCKS list
        company_name = symbol
        
    # Clean the symbol (e.g. 1150.SR -> 1150) for standard search queries
    clean_symbol = symbol.replace(".SR", "")
    
    # Build search query: symbol OR "Company Name"
    query = f'{clean_symbol} OR {symbol} OR "{company_name}"'
    encoded_query = urllib.parse.quote(query)
    
    # Fetch Arabic Saudi Arabia feed
    url = f"https://news.google.com/rss/search?q={encoded_query}&hl=ar&gl=SA&ceid=SA:ar"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            xml_data = response.read()
            
        root = ET.fromstring(xml_data)
        news_items = []
        for item in root.findall('.//item'):
            title = item.find('title').text if item.find('title') is not None else ""
            link = item.find('link').text if item.find('link') is not None else ""
            pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ""
            
            source_el = item.find('source')
            source = source_el.text if source_el is not None else ""
            
            # Clean headline format "Headline - Source" from Google News title
            title_clean = title
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                title_clean = parts[0]
                if not source and len(parts) > 1:
                    source = parts[1]
            
            if not source:
                source = "Google News"
                
            # Clean pubDate format (e.g., "Wed, 13 May 2026 07:00:00 GMT" -> "Wed, 13 May 2026")
            date_clean = pub_date
            try:
                parts = pub_date.split(" ")
                if len(parts) >= 4:
                    date_clean = f"{parts[0]} {parts[1]} {parts[2]} {parts[3]}"
            except Exception:
                pass
                
            news_items.append({
                "title": title_clean,
                "link": link,
                "published": date_clean,
                "source": source
            })
            
            # Limit to top 10 articles
            if len(news_items) >= 10:
                break
        return news_items
    except Exception as e:
        print(f"[BACKEND ERROR] fetch_stock_news failed: {e}")
        return []

def compute_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """
    Computes Wilder's RSI (Relative Strength Index) for a series of Close prices.
    """
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0.0)).copy()
    loss = (-delta.where(delta < 0, 0.0)).copy()
    
    avg_gain = gain.ewm(alpha=1/period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, adjust=False).mean()
    
    rs = avg_gain / (avg_loss + 1e-8)
    rsi = 100 - (100 / (1 + rs))
    return rsi

def resample_to_4h(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregates 1-hour candle data into 4-hour candles.
    """
    resampled = df.resample('4h').agg({
        'Open': 'first',
        'High': 'max',
        'Low': 'min',
        'Close': 'last',
        'Volume': 'sum'
    }).dropna()
    return resampled

def run_manual_scan(
    timeframe: str = "Daily",
    sma_period: int = 50,
    rsi_threshold: float = 30.0,
    adx_threshold: float = 20.0,
    min_volume: float = 50000.0
) -> List[Dict[str, Any]]:
    """
    Downloads custom timeframe data, computes technical indicators, and filters TASI stocks
    based on custom SMA, RSI, ADX, and Minimum Volume parameters.
    """
    interval = "1d"
    period = "1y"
    resample_4h = False
    
    t_lower = timeframe.lower()
    if t_lower == "5m":
        period = "5d"
        interval = "5m"
    elif t_lower == "15m":
        period = "14d"
        interval = "15m"
    elif t_lower == "1h":
        period = "60d"
        interval = "1h"
    elif t_lower == "4h":
        period = "60d"
        interval = "1h"
        resample_4h = True
    elif t_lower == "daily" or t_lower == "1d":
        period = "1y"
        interval = "1d"
    elif t_lower == "weekly":
        period = "2y"
        interval = "1wk"
    elif t_lower == "monthly":
        period = "5y"
        interval = "1mo"

    tickers = [s["symbol"] for s in TASI_STOCKS]
    try:
        df_data = yf.download(tickers, period=period, interval=interval, group_by="ticker", progress=False)
    except Exception as e:
        print(f"[SCANNER ERROR] Manual scan download failed: {e}")
        return []

    results = []
    for stock in TASI_STOCKS:
        sym = stock["symbol"]
        try:
            has_stock = sym in df_data.columns.levels[0] if isinstance(df_data.columns, pd.MultiIndex) else sym in df_data.columns
            if not has_stock:
                continue
            
            df_s = df_data[sym].dropna(subset=['Close']) if isinstance(df_data.columns, pd.MultiIndex) else df_data
            if len(df_s) < max(sma_period + 2, 30):
                continue
                
            if resample_4h:
                df_s = resample_to_4h(df_s)
                if len(df_s) < max(sma_period + 2, 30):
                    continue

            close_s = df_s['Close']
            volume_s = df_s['Volume']
            
            latest_price = float(close_s.iloc[-1])
            latest_volume = float(volume_s.iloc[-1])
            daily_value_sar = latest_price * latest_volume
            
            # 1. Custom SMA calculation
            sma_series = close_s.rolling(window=sma_period).mean()
            latest_sma = float(sma_series.iloc[-1])
            
            # 2. Custom RSI calculation
            rsi_series = compute_rsi(close_s, 14)
            latest_rsi = float(rsi_series.iloc[-1])
            
            # 3. Custom ADX calculation
            latest_adx = compute_adx(df_s, 14)
            
            # 4. Standard RVOL (relative to 20 period average on that timeframe)
            avg_vol = float(volume_s.rolling(window=min(20, len(volume_s))).mean().iloc[-1])
            rvol = latest_volume / avg_vol if avg_vol != 0 else 1.0
            
            # Calculate price change percent (1 candle ago)
            prev_price = float(close_s.iloc[-2]) if len(close_s) >= 2 else latest_price
            change_percent = ((latest_price - prev_price) / prev_price) * 100 if prev_price != 0 else 0.0
            
            status = "مطابق للشروط" if latest_price > latest_sma else "خارج الشروط"
            
            # Apply filters strictly
            if latest_price <= latest_sma:
                continue
            if latest_rsi < rsi_threshold:
                continue
            if latest_adx < adx_threshold:
                continue
            if latest_volume < min_volume:
                continue
                
            results.append({
                "symbol": sym,
                "name": stock["name"],
                "sector": stock["sector"],
                "price": float(round(latest_price, 2)),
                "change_percent": float(round(change_percent, 2)),
                "daily_value": float(round(daily_value_sar, 0)),
                "rvol": float(round(rvol, 2)),
                "score": int(round(latest_rsi)),  # Score is mapped to RSI in manual search
                "status": status,
                "daily_trend": latest_price > latest_sma,
                "hourly_trend": True,
                "m5_trend": True,
                "signal_min_ago": 0,
                "adx": float(round(latest_adx, 2)),
                "trend_strength": "قوي" if latest_adx > 30 else ("متوسط" if latest_adx >= 20 else "ضعيف"),
                "custom_rsi": float(round(latest_rsi, 2)),
                "custom_sma": float(round(latest_sma, 2))
            })
        except Exception as ex:
            print(f"[SCANNER ERROR] Manual scan processing failed for {sym}: {ex}")
            continue

    # Sort results
    results.sort(key=lambda x: x["score"], reverse=True)
    return results
