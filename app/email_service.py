import os
import smtplib
import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "")

# Directory to save mock emails for local debugging
DEBUG_EMAIL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "debug_emails")

def is_smtp_configured() -> bool:
    """Returns True if SMTP is fully configured and not using default placeholders."""
    if not SMTP_USERNAME or not SMTP_PASSWORD or not EMAIL_FROM:
        return False
    if "your_email" in SMTP_USERNAME or "your_app_password" in SMTP_PASSWORD:
        return False
    return True

def generate_report_html(email: str, matched_stocks: List[Dict[str, Any]], filters: Dict[str, Any]) -> str:
    """Generates a professional, localized, dark-themed responsive HTML trading report for TASI RADAR."""
    
    # Format filters readable text in Arabic
    sector_val = filters.get("sector_filter", "All")
    arabic_sectors = {
        "All": "جميع القطاعات",
        "Energy": "الطاقة",
        "Materials": "المواد الأساسية",
        "Financials": "البنوك والخدمات المالية",
        "Telecommunication Services": "الاتصالات",
        "Utilities": "المرافق العامة",
        "Consumer Staples": "السلع الاستهلاكية الأساسية",
        "Consumer Discretionary": "السلع الاستهلاكية الكمالية",
        "Healthcare": "الرعاية الصحية",
        "Real Estate": "التطوير العقاري",
        "Industrials": "الصناعات",
        "Insurance": "التأمين"
    }
    sector_text = arabic_sectors.get(sector_val, sector_val)
    min_liq = filters.get("min_liquidity", 0.0)
    min_rvol = filters.get("min_rvol", 1.2)
    min_score = filters.get("min_score", 0)
    
    extra_filters = []
    if filters.get("force_bullish", 0) == 1:
        extra_filters.append("الاتجاه اليومي صاعد فقط")
    if filters.get("enable_rvol_filter", 0) == 1:
        extra_filters.append("فلتر حجم تداول RVOL")
    if filters.get("enable_st_filter", 0) == 1:
        extra_filters.append("إشارة SuperTrend 5m نشطة")
    
    extra_filters_text = "، ".join(extra_filters) if extra_filters else "لا يوجد"
    
    # Rows for stock table
    table_rows = ""
    if not matched_stocks:
        table_rows = """
        <tr>
            <td colspan="7" style="padding: 24px; text-align: center; color: #94a3b8; font-style: italic;">
                لا توجد أسهم تطابق المعايير والمؤشرات المحددة في هذا الفحص اليومي.
            </td>
        </tr>
        """
    else:
        # Highlight top 5 matches
        for idx, stock in enumerate(matched_stocks):
            symbol = stock["symbol"].replace(".SR", "")
            change = stock["change_percent"]
            change_color = "#10b981" if change >= 0 else "#f43f5e"
            change_sign = "+" if change >= 0 else ""
            
            # Highlight top 5 rows with a distinct styling background
            row_bg = "rgba(16, 185, 129, 0.04)" if idx < 5 else "transparent"
            border_left = "3px solid #10b981" if idx < 5 else "none"

            # Localized Status Badges
            status_colors = {
                "دخول قوي": ("rgba(16, 185, 129, 0.15)", "#10b981"),
                "اختراق جديد": ("rgba(5, 255, 209, 0.15)", "#05ffd1"),
                "جاهز للدخول": ("rgba(16, 185, 129, 0.1)", "rgba(16, 185, 129, 0.8)"),
                "سيولة مرتفعة": ("rgba(245, 158, 11, 0.15)", "#f59e0b"),
                "جاهز للمراقبة": ("rgba(245, 158, 11, 0.1)", "rgba(245, 158, 11, 0.8)"),
                "ترقب": ("rgba(148, 163, 184, 0.15)", "#94a3b8")
            }
            bg_badge, fg_badge = status_colors.get(stock["status"], ("rgba(148, 163, 184, 0.1)", "#94a3b8"))
            status_badge = f'<span style="padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; background-color: {bg_badge}; color: {fg_badge}; border: 1px solid {fg_badge}22;">{stock["status"]}</span>'

            table_rows += f"""
            <tr style="border-bottom: 1px solid #1f2a40; background-color: {row_bg};">
                <td style="padding: 12px 8px; font-weight: bold; color: #f8fafc; border-left: {border_left};">{symbol}</td>
                <td style="padding: 12px 8px; color: #cbd5e1; font-size: 13px;">{stock["name"]}</td>
                <td style="padding: 12px 8px; color: #f8fafc; text-align: left;" dir="ltr">{stock["price"]:.2f}</td>
                <td style="padding: 12px 8px; color: {change_color}; font-weight: bold; text-align: left;" dir="ltr">{change_sign}{change:.2f}%</td>
                <td style="padding: 12px 8px; color: #cbd5e1; text-align: center;">{stock["rvol"]:.2f}</td>
                <td style="padding: 12px 8px; color: #05ffd1; font-weight: bold; text-align: center;">{stock["score"]}</td>
                <td style="padding: 12px 8px; text-align: center;">{status_badge}</td>
            </tr>
            """

    host_url = "http://localhost:8000"
    unsubscribe_url = f"{host_url}/api/unsubscribe?email={email}"

    html = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>تنبيه رادار تاسي للمضاربة</title>
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #080c14; color: #f8fafc; text-align: right;">
        <table align="center" border="0" cellpadding="0" cellspacing="0" width="100%" style="max-width: 680px; margin: 20px auto; background-color: #0f1624; border-radius: 12px; overflow: hidden; border: 1px solid #1f2a40; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.5);">
            <!-- Header -->
            <tr>
                <td style="padding: 30px 20px; text-align: center; background: linear-gradient(135deg, #0f1624, #080c14); border-bottom: 2px solid #05ffd1;">
                    <h1 style="margin: 0; color: #05ffd1; font-size: 24px; letter-spacing: 1px; font-weight: 800; font-family: sans-serif;">TASI RADAR</h1>
                    <p style="margin: 5px 0 0 0; color: #94a3b8; font-size: 14px;">رادار المضارب اليومي الذكي للأسهم السعودية</p>
                </td>
            </tr>
            <!-- Content -->
            <tr>
                <td style="padding: 24px 20px;">
                    <p style="font-size: 16px; color: #f8fafc; margin-top: 0;">مرحباً،</p>
                    <p style="font-size: 14px; color: #cbd5e1; line-height: 1.6;">إليك التقرير اليومي لرادار الأسهم السعودية (TASI RADAR) عند إغلاق السوق، والذي يوضح الأسهم الأكثر جاهزية للمضاربة اليومية بناءً على معايير الفلترة الخاصة بك:</p>
                    
                    <!-- Filters summary badge -->
                    <div style="background-color: #080c14; border-radius: 8px; padding: 14px 16px; margin: 18px 0; border-right: 4px solid #05ffd1;">
                        <h4 style="margin: 0 0 8px 0; color: #05ffd1; font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px;">معايير التصفية والفرص النشطة</h4>
                        <table width="100%" style="font-size: 12px; color: #94a3b8; text-align: right;">
                            <tr>
                                <td width="50%" style="padding: 3px 0;"><strong>القطاع:</strong> <span style="color: #cbd5e1;">{sector_text}</span></td>
                                <td width="50%" style="padding: 3px 0;"><strong>الحد الأدنى للنقاط (Score):</strong> <span style="color: #cbd5e1;">{min_score} نقطة</span></td>
                            </tr>
                            <tr>
                                <td style="padding: 3px 0;"><strong>السيولة الدنيا:</strong> <span style="color: #cbd5e1;">{min_liq} مليون ريال</span></td>
                                <td style="padding: 3px 0;"><strong>الحد الأدنى لـ RVOL:</strong> <span style="color: #cbd5e1;">{min_rvol}</span></td>
                            </tr>
                            <tr>
                                <td colspan="2" style="padding: 3px 0;"><strong>فلاتر إضافية:</strong> <span style="color: #cbd5e1;">{extra_filters_text}</span></td>
                            </tr>
                        </table>
                    </div>

                    <!-- Table -->
                    <div style="overflow-x: auto; margin-top: 20px;">
                        <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse: collapse; text-align: right; font-size: 13px;">
                            <thead>
                                <tr style="border-bottom: 2px solid #1f2a40; color: #94a3b8;">
                                    <th style="padding: 10px 8px; font-weight: 600;">الرمز</th>
                                    <th style="padding: 10px 8px; font-weight: 600;">اسم الشركة</th>
                                    <th style="padding: 10px 8px; font-weight: 600; text-align: left;">السعر</th>
                                    <th style="padding: 10px 8px; font-weight: 600; text-align: left;">التغير %</th>
                                    <th style="padding: 10px 8px; font-weight: 600; text-align: center;">RVOL</th>
                                    <th style="padding: 10px 8px; font-weight: 600; text-align: center;">النقاط</th>
                                    <th style="padding: 10px 8px; font-weight: 600; text-align: center;">الحالة</th>
                                </tr>
                            </thead>
                            <tbody>
                                {table_rows}
                            </tbody>
                        </table>
                    </div>
                </td>
            </tr>
            <!-- Footer -->
            <tr>
                <td style="padding: 20px; background-color: #080c14; text-align: center; border-top: 1px solid #1f2a40; font-size: 12px; color: #64748b;">
                    <p style="margin: 0 0 8px 0;">هذا التنبيه مرسل تلقائياً من نظام رادار المضارب للأسهم السعودية (TASI RADAR).</p>
                    <p style="margin: 0;">
                        <a href="{unsubscribe_url}" style="color: #05ffd1; text-decoration: none; font-weight: 600;">إلغاء الاشتراك في التنبيهات</a>
                    </p>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    return html

def send_alert_email(email: str, matched_stocks: List[Dict[str, Any]], filters: Dict[str, Any]) -> bool:
    """
    Formulate and send the HTML stock alert email.
    If SMTP credentials are not configured, prints the email structure locally as a HTML file
    to ease developer verification.
    """
    html_content = generate_report_html(email, matched_stocks, filters)
    
    if not is_smtp_configured():
        # Dry Run Mode: Write mock emails to directory for inspection
        os.makedirs(DEBUG_EMAIL_DIR, exist_ok=True)
        safe_email_name = email.replace("@", "_at_").replace(".", "_")
        filename = f"report_{safe_email_name}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        filepath = os.path.join(DEBUG_EMAIL_DIR, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
        
        print(f"\n[DEMO MODE] SMTP not configured. Outputting email alert for {email} to: {filepath}\n")
        return True

    # Real SMTP Mode
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"تقرير رادار المضارب اليومي للأسهم السعودية - {datetime.date.today().strftime('%Y-%m-%d')}"
        msg["From"] = EMAIL_FROM
        msg["To"] = email
        
        # Attach HTML content
        part_html = MIMEText(html_content, "html")
        msg.attach(part_html)
        
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(EMAIL_FROM, email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"Failed to send email to {email}: {e}")
        return False
