// Global Speculator Application State (Ranking Engine V2)
let allStocks = [];
let filteredStocks = [];
let sortColumn = 'score';  // Default sort by Score descending
let sortDirection = 'desc';
let searchMode = 'radar'; // 'radar' or 'manual'

// DOM Elements
const tbody = document.getElementById('scanner-tbody');
const resultsCount = document.getElementById('results-count');
const searchInput = document.getElementById('search-symbol-name');
const selectSector = document.getElementById('filter-sector');

// Speculator Sidebar Filters
const sliderLiquidity = document.getElementById('filter-liquidity');
const liqLabel = document.getElementById('liq-val-label');
const sliderRvol = document.getElementById('filter-rvol');
const rvolLabel = document.getElementById('rvol-val-label');
const checkSTActive = document.getElementById('filter-st-active');

// Subscription Summary Badges
const sumSector = document.getElementById('sum-sector');
const sumLiquidity = document.getElementById('sum-liquidity');
const sumRvol = document.getElementById('sum-rvol');
const sumST = document.getElementById('sum-st');

// Buttons and Forms
const btnReset = document.getElementById('btn-reset-filters');
const btnRefresh = document.getElementById('btn-refresh-data');
const btnSearchOpportunities = document.getElementById('btn-search-opportunities');
const devFeedback = document.getElementById('developer-feedback');
const subscribeForm = document.getElementById('subscribe-form');
const subscriberEmail = document.getElementById('subscriber-email');
const btnSubscribe = document.getElementById('btn-subscribe');

// Modal Elements
const reasonModal = document.getElementById('reason-modal');
const modalTitle = document.getElementById('modal-title');
const modalBody = document.getElementById('modal-reasons-body');
const btnCloseModal = document.getElementById('btn-close-modal');

// Widgets
const topOpportunitiesDeck = document.getElementById('top-opportunities-deck');
const alertsBox = document.getElementById('radar-alerts-box');

// News Panel Elements
const newsSidebar = document.getElementById('news-sidebar');
const newsStockName = document.getElementById('news-stock-name');
const newsListBox = document.getElementById('news-list-box');
const btnCloseNews = document.getElementById('btn-close-news');
const mainWorkspace = document.querySelector('.main-workspace');

// Manual Search Elements
const manualTimeframe = document.getElementById('manual-timeframe');
const manualSma = document.getElementById('manual-sma');
const manualRsi = document.getElementById('manual-rsi');
const manualAdx = document.getElementById('manual-adx');
const manualVolume = document.getElementById('manual-volume');

// Clocks and Timers
const liveClock = document.getElementById('live-clock');
const lastUpdateTimeLabel = document.getElementById('last-update-time');
let lastFetchTimestamp = null;

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    startClocks();
    showEmptyState();
    setupEventListeners();
    syncSubscriptionSummary();
    initLiveStockTracker();
});

// Initialize Theme from localStorage
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'dark';
    const body = document.body;
    console.log("[THEME] Initializing theme. Saved theme =", savedTheme);
    
    if (savedTheme === 'light') {
        body.classList.add('light-theme');
    } else {
        body.classList.remove('light-theme');
    }
}

// Setup Live Clock
function startClocks() {
    setInterval(() => {
        const now = new Date();
        const options = {
            timeZone: 'Asia/Riyadh',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        };
        const formatter = new Intl.DateTimeFormat('en-US', options);
        liveClock.textContent = formatter.format(now) + ' AST';

        if (lastFetchTimestamp) {
            const elapsedSec = Math.floor((new Date() - lastFetchTimestamp) / 1000);
            if (elapsedSec < 60) {
                lastUpdateTimeLabel.textContent = 'الآن';
            } else {
                const minutes = Math.floor(elapsedSec / 60);
                lastUpdateTimeLabel.textContent = `منذ ${minutes} د`;
            }
        }
    }, 1000);
}

// Show Empty State on Load
function showEmptyState() {
    tbody.innerHTML = `
        <tr>
            <td colspan="13" class="table-placeholder">
                <div class="no-records">
                    <i class="fa-solid fa-gauge-high" style="color: var(--accent-teal); font-size: 48px; margin-bottom: 16px; opacity: 0.8;"></i>
                    <h3>رادار تاسي جاهز للعمل (النسخة الثانية V2)</h3>
                    <p>انقر على زر "بحث عن فرص" لبدء الفحص والتحليل اللحظي لبيانات السوق السعودي واكتشاف الفرص.</p>
                </div>
            </td>
        </tr>
    `;
    
    topOpportunitiesDeck.innerHTML = `
        <div class="no-opportunities-card">
            اضغط على زر "بحث عن فرص" لبدء الفحص وعرض أفضل 5 فرص حالية.
        </div>
    `;
    
    resultsCount.textContent = "بانتظار الفحص...";
    alertsBox.innerHTML = `<div class="alert-empty">لا توجد إشارات دخول 5د نشطة حالياً.</div>`;
}

// Fetch Speculator Radar Data
async function fetchScannerData(forceRefresh = false) {
    showTableLoading();
    try {
        const url = forceRefresh ? '/api/scan?force=true' : '/api/scan';
        const response = await fetch(url);
        
        console.log("[FRONTEND] API Response:", response);
        
        if (!response.ok) {
            console.error(`[FRONTEND] HTTP Error! Status: ${response.status}`);
            if (response.status === 500) {
                showTableError("فشل فحص السوق الداخلي (خطأ 500). يرجى مراجعة سجلات الخادم الخلفي.");
            } else {
                showTableError(`خطأ في استجابة الخادم: (رمز الحالة ${response.status})`);
            }
            return;
        }
        
        const result = await response.json();
        console.log("[FRONTEND] API Parsed Data:", result);
        
        if (result.success && result.data) {
            searchMode = "radar";
            updateTableHeaders("radar");
            allStocks = result.data;
            lastFetchTimestamp = new Date();
            lastUpdateTimeLabel.textContent = 'الآن';
            
            applyFilters();
            startLiveRefreshPool();
        } else {
            showTableError("تنسيق استجابة رادار تاسي غير صالحة.");
        }
    } catch (error) {
        console.error("[FRONTEND ERROR] Fetch failed:", error);
        if (error.name === 'TypeError' || error.message.toLowerCase().includes('failed to fetch')) {
            showTableError("الخادم متوقف أو غير متاح. يرجى التأكد من تشغيل ملف Launch.bat لتشغيل الخادم.");
        } else {
            showTableError(`تعذر تحميل البيانات: ${error.message}`);
        }
    }
}

let liveRefreshInterval = null;

function startLiveRefreshPool() {
    if (liveRefreshInterval) return;
    
    console.log("[FRONTEND] Starting 5-second live refresh pool...");
    liveRefreshInterval = setInterval(async () => {
        if (searchMode === 'radar' && allStocks.length > 0) {
            try {
                const response = await fetch('/api/scan');
                if (response.ok) {
                    const result = await response.json();
                    if (result.success && result.data) {
                        allStocks = result.data;
                        lastFetchTimestamp = new Date();
                        applyFilters();
                    }
                }
            } catch (error) {
                console.warn("[FRONTEND] Live refresh poll error:", error);
            }
        }
    }, 5000);
}

// Event Listeners setup
function setupEventListeners() {
    // Dropdowns
    selectSector.addEventListener('change', () => { 
        applyFilters(); 
        syncSubscriptionSummary(); 
    });
    
    // Sliders
    sliderLiquidity.addEventListener('input', () => {
        liqLabel.textContent = sliderLiquidity.value;
        applyFilters();
        syncSubscriptionSummary();
    });
    
    sliderRvol.addEventListener('input', () => {
        rvolLabel.textContent = sliderRvol.value;
        applyFilters();
        syncSubscriptionSummary();
    });

    // Checkboxes
    checkSTActive.addEventListener('change', () => { 
        applyFilters(); 
        syncSubscriptionSummary(); 
    });

    // Search input
    searchInput.addEventListener('input', applyFilters);

    // Buttons
    btnReset.addEventListener('click', resetFilters);
    btnRefresh.addEventListener('click', () => fetchScannerData(true));
    btnSearchOpportunities.addEventListener('click', () => fetchScannerData(true));
    
    // Developer Trigger removed

    // Subscription Form
    subscribeForm.addEventListener('submit', handleSubscriptionSubmit);

    // Table Headers Sorting
    document.querySelectorAll('.scanner-table th.sortable').forEach(th => {
        th.addEventListener('click', () => {
            const col = th.getAttribute('data-sort');
            handleSort(col);
        });
    });

    // Close Modal Events
    btnCloseModal.addEventListener('click', closeReasonModal);
    reasonModal.addEventListener('click', (e) => {
        if (e.target === reasonModal) {
            closeReasonModal();
        }
    });

    // Theme Switcher Toggle Click Handler (Gear Icon)
    const themeToggleBtn = document.getElementById('theme-toggle');
    themeToggleBtn.addEventListener('click', () => {
        console.log("[THEME] Click event fired on theme toggle button.");
        const body = document.body;
        const isLight = body.classList.toggle('light-theme');
        console.log("[THEME] Toggled light-theme class. New state (isLight) =", isLight);
        
        if (isLight) {
            localStorage.setItem('theme', 'light');
            showToast("المظهر الفاتح", "تم تفعيل المظهر الفاتح بنجاح.", false);
        } else {
            localStorage.setItem('theme', 'dark');
            showToast("المظهر الداكن", "تم تفعيل المظهر الداكن بنجاح.", false);
        }
    });

    // Close News Sidebar Event
    if (btnCloseNews) {
        btnCloseNews.addEventListener('click', closeNewsSidebar);
    }

    // Advanced Manual Search Click Handler
    const manualSearchBtn = document.getElementById('manual-search-btn');
    if (manualSearchBtn) {
        manualSearchBtn.addEventListener('click', function() {
            console.log('Fetching manual search data...');
            fetchManualSearchData();
        });
    }
}

// Reset Filters to Speculator Defaults
function resetFilters() {
    selectSector.value = 'All';
    sliderLiquidity.value = 5;
    liqLabel.textContent = '5';
    sliderRvol.value = 1.2;
    rvolLabel.textContent = '1.2';
    checkSTActive.checked = true;
    searchInput.value = '';
    
    applyFilters();
    syncSubscriptionSummary();
}

// Synchronize sub widget preview details
function syncSubscriptionSummary() {
    sumSector.textContent = selectSector.options[selectSector.selectedIndex].text;
    sumLiquidity.textContent = `${sliderLiquidity.value} مليون ريال`;
    sumRvol.textContent = `${sliderRvol.value}`;
    sumST.textContent = checkSTActive.checked ? "نشطة" : "الكل";
}

// Core Speculator filtering algorithm
function applyFilters() {
    if (allStocks.length === 0) return;

    const searchVal = searchInput.value.trim().toLowerCase();
    const sectorVal = selectSector.value;
    const minLiq = parseFloat(sliderLiquidity.value);
    const minRvol = parseFloat(sliderRvol.value);
    const filterST = checkSTActive.checked;

    if (searchMode === 'manual') {
        filteredStocks = allStocks.filter(stock => {
            // Search Filter
            if (searchVal) {
                const cleanSym = stock.symbol.replace('.SR', '').toLowerCase();
                const name = stock.name.toLowerCase();
                if (!cleanSym.includes(searchVal) && !name.includes(searchVal)) {
                    return false;
                }
            }

            // Sector Filter
            if (sectorVal !== 'All' && stock.sector !== sectorVal) {
                return false;
            }

            return true;
        });
        
        resultsCount.textContent = `تم العثور على ${filteredStocks.length} شركة (بحث يدوي)`;
    } else {
        filteredStocks = allStocks.filter(stock => {
            // Search Filter
            if (searchVal) {
                const cleanSym = stock.symbol.replace('.SR', '').toLowerCase();
                const name = stock.name.toLowerCase();
                if (!cleanSym.includes(searchVal) && !name.includes(searchVal)) {
                    return false;
                }
            }

            // Sector Filter
            if (sectorVal !== 'All' && stock.sector !== sectorVal) {
                return false;
            }

            // Stage 1 & 2: Daily and Hourly Trend (Strict Exclusions)
            if (!stock.daily_trend || !stock.hourly_trend) {
                return false;
            }

            // Stage 3: Liquidity Filter (Strict Exclusion, value in Millions)
            const stockLiqM = stock.daily_value / 1000000.0;
            if (stockLiqM < minLiq) {
                return false;
            }

            // Stage 4: RVOL Filter (Strict Exclusion)
            if (stock.rvol < minRvol) {
                return false;
            }

            // Stage 5: 5m SuperTrend Filter (Conditional Exclusion based on checkbox)
            if (stock.m5_trend) {
                // Signal Age must be <= 60 minutes
                if (stock.signal_min_ago > 60) {
                    return false;
                }
            } else {
                if (filterST) {
                    return false;
                }
            }

            return true;
        });
        
        resultsCount.textContent = `تم العثور على ${filteredStocks.length} شركة`;
    }

    // Sort and Render using the unified dashboard functions
    sortStocks(sortColumn, false);
    renderTable();
    
    if (searchMode === 'manual') {
        topOpportunitiesDeck.innerHTML = `
            <div class="no-opportunities-card">
                وضع البحث اليدوي نشط حالياً. لا يتم عرض إشارات المضاربة التلقائية 5م.
            </div>
        `;
    } else {
        renderTopOpportunities();
        renderAlertsTicker();
    }
}

// Handle Sorting column trigger
function handleSort(col) {
    if (sortColumn === col) {
        sortDirection = sortDirection === 'asc' ? 'desc' : 'asc';
    } else {
        sortColumn = col;
        sortDirection = col === 'score' || col === 'rvol' || col === 'daily_value' || col === 'change_percent' || col === 'signal_min_ago' || col === 'adx' || col === 'custom_rsi' || col === 'custom_sma' ? 'desc' : 'asc';
    }
    
    document.querySelectorAll('.scanner-table th.sortable').forEach(th => {
        const colName = th.getAttribute('data-sort');
        const icon = th.querySelector('i');
        if (colName === sortColumn) {
            icon.className = sortDirection === 'asc' ? 'fa-solid fa-sort-up' : 'fa-solid fa-sort-down';
            th.classList.add('active-sort');
        } else {
            icon.className = 'fa-solid fa-sort';
            th.classList.remove('active-sort');
        }
    });

    sortStocks(sortColumn, true);
}

// Sort stock objects
function sortStocks(col, shouldRender) {
    filteredStocks.sort((a, b) => {
        let valA = a[col];
        let valB = b[col];
        
        if (col === 'symbol') {
            valA = parseInt(a.symbol.replace('.SR', ''));
            valB = parseInt(b.symbol.replace('.SR', ''));
        }

        if (typeof valA === 'string') {
            valA = valA.toLowerCase();
            valB = valB.toLowerCase();
        }

        // Default descending for numeric spec metrics
        if (col === 'score' || col === 'rvol' || col === 'daily_value' || col === 'change_percent' || col === 'signal_min_ago' || col === 'adx' || col === 'custom_rsi' || col === 'custom_sma') {
            if (sortDirection === 'desc') {
                return valB - valA;
            } else {
                return valA - valB;
            }
        }

        if (valA < valB) return sortDirection === 'asc' ? -1 : 1;
        if (valA > valB) return sortDirection === 'asc' ? 1 : -1;
        return 0;
    });

    if (shouldRender) {
        renderTable();
    }
}

// Show Reason Modal
function showReasonModal(stock) {
    const cleanSymbol = stock.symbol.replace('.SR', '');
    modalTitle.textContent = `${stock.name} (${cleanSymbol}) - سبب الظهور في الرادار`;
    
    const dailyValM = stock.daily_value / 1000000.0;
    const dailyText = stock.daily_trend ? "صاعد (سعر أعلى من متوسط 50 و 200 يوم)" : "هابط";
    const hourlyText = stock.hourly_trend ? "صاعد (سعر أعلى من متوسط 50 ساعة أو SuperTrend ساعة صاعد)" : "هابط";
    const m5Text = stock.m5_trend ? `شراء (SuperTrend 5م صاعد منذ ${stock.signal_min_ago} دقيقة)` : "انتظار (SuperTrend 5م هابط)";
    
    // Dynamic RVOL Explanation
    let rvolPoints = 0;
    if (stock.rvol >= 3.0) rvolPoints = 10;
    else if (stock.rvol >= 2.0) rvolPoints = 8;
    else if (stock.rvol >= 1.5) rvolPoints = 6;
    else if (stock.rvol >= 1.2) rvolPoints = 4;
    const rvolCheck = stock.rvol >= 1.2 ? "check" : "cross";
    const rvolIcon = stock.rvol >= 1.2 ? "fa-circle-check" : "fa-circle-xmark";

    // Dynamic Liquidity Explanation
    let liqPoints = 0;
    if (stock.daily_value > 500000000) liqPoints = 10;
    else if (stock.daily_value > 200000000) liqPoints = 8;
    else if (stock.daily_value > 100000000) liqPoints = 6;
    else if (stock.daily_value > 50000000) liqPoints = 4;
    const liqCheck = stock.daily_value >= 5000000 ? "check" : "cross";
    const liqIcon = stock.daily_value >= 5000000 ? "fa-circle-check" : "fa-circle-xmark";

    modalBody.innerHTML = `
        <div class="reason-item check">
            <i class="fa-solid fa-circle-check"></i>
            <div><strong>الاتجاه اليومي:</strong> ${dailyText} <span class="range-display">(+30 نقطة)</span></div>
        </div>
        <div class="reason-item check">
            <i class="fa-solid fa-circle-check"></i>
            <div><strong>الاتجاه على الساعة:</strong> ${hourlyText} <span class="range-display">(+25 نقطة)</span></div>
        </div>
        <div class="reason-item ${stock.m5_trend ? 'check' : 'cross'}">
            <i class="fa-solid ${stock.m5_trend ? 'fa-circle-check' : 'fa-circle-xmark'}"></i>
            <div><strong>إشارة 5 دقائق:</strong> ${m5Text} <span class="range-display">(+${stock.m5_trend ? 25 : 0} نقطة)</span></div>
        </div>
        <div class="reason-item ${rvolCheck}">
            <i class="fa-solid ${rvolIcon}"></i>
            <div><strong>حجم التداول النسبي RVOL:</strong> ${stock.rvol.toFixed(2)} <span class="range-display">(+${rvolPoints} نقاط)</span></div>
        </div>
        <div class="reason-item ${liqCheck}">
            <i class="fa-solid ${liqIcon}"></i>
            <div><strong>السيولة اليومية:</strong> ${dailyValM.toFixed(1)} مليون ريال <span class="range-display">(+${liqPoints} نقاط)</span></div>
        </div>
        <div class="reason-item check" style="border-top: 2px solid var(--border-color); padding-top: 12px; margin-top: 8px;">
            <i class="fa-solid fa-chart-line" style="color: var(--accent-teal);"></i>
            <div><strong>قوة الاتجاه ADX(14):</strong> ${stock.trend_strength} (القيمة: ${stock.adx})</div>
        </div>
        <div class="reason-item check" style="background-color: rgba(5, 255, 209, 0.05); padding: 10px; border-radius: 6px;">
            <i class="fa-solid fa-award" style="color: var(--accent-teal); font-size: 20px;"></i>
            <div><strong>النقاط الإجمالية (Score):</strong> <span style="font-size: 18px; font-weight: 800; color: var(--accent-teal);">${stock.score} / 100</span> (${stock.status})</div>
        </div>
    `;
    
    reasonModal.classList.remove('hidden');
}

// Close Reason Modal
function closeReasonModal() {
    reasonModal.classList.add('hidden');
}

// Render stock items into the table
function renderTable() {
    tbody.innerHTML = '';

    if (filteredStocks.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="13" class="table-placeholder">
                    <div class="no-records">
                        <i class="fa-solid fa-magnifying-glass-chart"></i>
                        <h3>لا توجد أسهم تطابق معايير رادار المضاربة</h3>
                        <p>تأكد من اختيار فلاتر أقل تقييداً أو انتظر تحديثاً جديداً للبيانات.</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    filteredStocks.forEach((stock, idx) => {
        const cleanSymbol = stock.symbol.replace('.SR', '');
        const changeVal = stock.change_percent;
        const changeClass = changeVal >= 0 ? 'trend-up' : 'trend-down';
        const changeSign = changeVal >= 0 ? '+' : '';

        // Daily/Hourly/5m Localized
        const dailyTrendAr = stock.daily_trend ? "صاعد" : "هابط";
        const hourlyTrendAr = stock.hourly_trend ? "صاعد" : "هابط";
        const m5TrendAr = stock.m5_trend ? "شراء" : "انتظار";
        const m5Class = stock.m5_trend ? 'trend-up' : 'trend-down';
        
        // Signal Age Formatted
        const signalAgeText = stock.m5_trend 
            ? (stock.signal_min_ago === 0 ? "الآن" : `قبل ${stock.signal_min_ago} د`)
            : "انتظار";

        // ADX Badge Color
        let adxClass = 'trend-up';
        if (stock.trend_strength === 'متوسط') adxClass = 'badge-warning';
        else if (stock.trend_strength === 'ضعيف') adxClass = 'trend-down';

        // Score coloring class
        let scoreClass = 'score-low';
        if (stock.score >= 90) scoreClass = 'score-high';
        else if (stock.score >= 80) scoreClass = 'score-med';

        // Localized Status Badges
        let statusBadge = '';
        if (stock.status === 'فرصة قوية جداً') {
            statusBadge = `<span class="badge badge-bullish" style="box-shadow: 0 0 8px rgba(16, 185, 129, 0.2);"><i class="fa-solid fa-fire"></i> فرصة قوية جداً</span>`;
        } else if (stock.status === 'جاهز للدخول') {
            statusBadge = `<span class="badge badge-bullish"><i class="fa-solid fa-circle-check"></i> جاهز للدخول</span>`;
        } else if (stock.status === 'تحت المراقبة') {
            statusBadge = `<span class="badge badge-warning"><i class="fa-solid fa-eye"></i> تحت المراقبة</span>`;
        } else if (stock.status === 'فرصة متوسطة') {
            statusBadge = `<span class="badge badge-warning" style="background-color: rgba(245, 158, 11, 0.05); border-color: rgba(245, 158, 11, 0.2);"><i class="fa-solid fa-chart-line"></i> فرصة متوسطة</span>`;
        } else {
            statusBadge = `<span class="badge" style="background-color: rgba(148, 163, 184, 0.12); color: var(--text-secondary); border: 1px solid var(--border-color);">${stock.status}</span>`;
        }

        const dailyValM = stock.daily_value / 1000000.0;
        const tr = document.createElement('tr');
        
        // Highlight top 5 opportunities in list
        if (idx < 5) {
            tr.classList.add('top-opportunity');
        }

        if (searchMode === 'manual') {
            const rsiVal = stock.custom_rsi;
            const smaVal = stock.custom_sma;
            const trendText = stock.price > smaVal ? "صاعد" : "هابط";
            const trendClass = stock.price > smaVal ? "badge-bullish" : "badge-bearish";
            
            let rsiClass = "badge-warning";
            if (rsiVal >= 70) rsiClass = "badge-bearish";
            else if (rsiVal <= 30) rsiClass = "badge-bullish";
            
            let adxClass = "trend-up";
            if (stock.adx < 20) adxClass = "trend-down";
            
            tr.innerHTML = `
                <td class="symbol-col">${cleanSymbol}</td>
                <td>
                    <div class="name-col" style="font-weight: 600; color: var(--text-primary);">${stock.name}</div>
                </td>
                <td class="text-right font-heading" dir="ltr">${stock.price.toFixed(2)}</td>
                <td class="text-right ${changeClass} font-heading font-weight-bold" dir="ltr">${changeSign}${changeVal.toFixed(2)}%</td>
                <td class="text-center"><span class="badge ${trendClass}">${trendText}</span></td>
                <td class="text-center"><span class="badge ${rsiClass}">${rsiVal.toFixed(1)}</span></td>
                <td class="text-center font-weight-bold">${stock.adx.toFixed(1)}</td>
                <td class="text-center font-heading">${stock.rvol.toLocaleString()}</td>
                <td class="text-center font-heading">${dailyValM.toFixed(1)}M</td>
                <td class="text-center font-heading">${smaVal.toFixed(2)}</td>
                <td class="text-center font-weight-bold ${adxClass}">${stock.adx >= 25 ? 'قوي' : 'ضعيف'}</td>
                <td class="text-center"><span class="score-badge score-high">${stock.score}</span></td>
                <td class="text-center"><span class="badge badge-bullish">${stock.status}</span></td>
            `;
        } else {
            tr.innerHTML = `
                <td class="symbol-col">${cleanSymbol}</td>
                <td>
                    <div class="name-col" style="font-weight: 600; color: var(--text-primary);">${stock.name}</div>
                </td>
                <td class="text-right font-heading" dir="ltr">${stock.price.toFixed(2)}</td>
                <td class="text-right ${changeClass} font-heading font-weight-bold" dir="ltr">${changeSign}${changeVal.toFixed(2)}%</td>
                <td class="text-center"><span class="badge badge-bullish">${dailyTrendAr}</span></td>
                <td class="text-center"><span class="badge badge-bullish">${hourlyTrendAr}</span></td>
                <td class="text-center font-weight-bold ${m5Class}">${m5TrendAr}</td>
                <td class="text-center font-heading" style="color: ${stock.rvol >= 1.2 ? 'var(--accent-teal)' : 'var(--text-secondary)'}; font-weight: ${stock.rvol >= 1.2 ? '700' : 'normal'};">${stock.rvol.toFixed(2)}</td>
                <td class="text-center font-heading">${dailyValM.toFixed(1)}M</td>
                <td class="text-center" style="font-weight: 500; color: ${stock.m5_trend ? 'var(--accent-teal)' : 'var(--text-muted)'};">${signalAgeText}</td>
                <td class="text-center font-weight-bold ${adxClass}">${stock.trend_strength}</td>
                <td class="text-center"><span class="score-badge ${scoreClass}">${stock.score}</span></td>
                <td class="text-center">${statusBadge}</td>
            `;
        }
        
        // Click on symbol cell specifically to open news
        const symbolCell = tr.querySelector('.symbol-col');
        symbolCell.style.cursor = 'pointer';
        symbolCell.style.color = 'var(--accent-teal)';
        symbolCell.style.textDecoration = 'underline';
        symbolCell.title = "اضغط لعرض أخبار السهم";
        symbolCell.addEventListener('click', (e) => {
            e.stopPropagation(); // Stop row click modal from opening
            loadStockNews(stock);
        });
        
        // Modal popup click trigger
        tr.addEventListener('click', () => showReasonModal(stock));
        
        tbody.appendChild(tr);
    });
}

// Render Speculator Opportunities Deck
function renderTopOpportunities() {
    topOpportunitiesDeck.innerHTML = '';
    
    // Top 5 opportunities: only include stocks with active signals (m5_trend === true) and age <= 60
    const activeOpportunities = filteredStocks
        .filter(s => s.m5_trend && s.signal_min_ago >= 0 && s.signal_min_ago <= 60);

    if (activeOpportunities.length === 0) {
        topOpportunitiesDeck.innerHTML = `
            <div class="no-opportunities-card">
                لا توجد فرص دخول نشطة حالياً تطابق المعايير. في انتظار إشارة SuperTrend 5 دقائق.
            </div>
        `;
        return;
    }

    // Rank V2 Sorting: 1. Score DESC, 2. RVOL DESC, 3. Signal Age ASC
    activeOpportunities.sort((a, b) => {
        if (b.score !== a.score) {
            return b.score - a.score;
        }
        if (b.rvol !== a.rvol) {
            return b.rvol - a.rvol;
        }
        return a.signal_min_ago - b.signal_min_ago;
    });

    const displayDeck = activeOpportunities.slice(0, 5);
    
    displayDeck.forEach(stock => {
        const cleanSymbol = stock.symbol.replace('.SR', '');
        const cleanName = stock.name.split(" ")[0] + " " + (stock.name.split(" ")[1] || "");
        
        // Calculate Signal Time
        let timeString = '--:--';
        if (lastFetchTimestamp && stock.signal_min_ago >= 0) {
            const sigDate = new Date(lastFetchTimestamp.getTime() - stock.signal_min_ago * 60 * 1000);
            timeString = sigDate.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
                hour12: false
            });
        }
        
        const elapsedText = stock.signal_min_ago === 0 ? 'الآن' : `قبل ${stock.signal_min_ago} د`;
        
        const card = document.createElement('div');
        card.className = 'opportunity-card';
        card.style.cursor = 'pointer';
        card.innerHTML = `
            <div class="card-head">
                <div class="stock-title-box">
                    <span class="stock-name">${cleanName}</span>
                    <span class="stock-sym">${cleanSymbol}</span>
                </div>
                <div class="card-score-badge">${stock.score}</div>
            </div>
            <div class="card-metric-row">
                <span class="metric-lbl">الحجم النسبي RVOL:</span>
                <span class="metric-val highlight">${stock.rvol.toFixed(2)}</span>
            </div>
            <div class="card-metric-row">
                <span class="metric-lbl">التغير اليومي:</span>
                <span class="metric-val ${stock.change_percent >= 0 ? 'trend-up' : 'trend-down'}">${stock.change_percent >= 0 ? '+' : ''}${stock.change_percent.toFixed(2)}%</span>
            </div>
            <div class="card-time-row">
                <span class="time-lbl"><i class="fa-solid fa-clock"></i> وقت الإشارة:</span>
                <span class="time-lbl" style="color: var(--accent-teal); font-weight: bold;">${timeString} (${elapsedText})</span>
            </div>
        `;
        
        card.addEventListener('click', (e) => {
            e.stopPropagation();
            showReasonModal(stock);
        });
        
        topOpportunitiesDeck.appendChild(card);
    });
}

// Render dynamic recent signals in sidebar alerts panel
function renderAlertsTicker() {
    alertsBox.innerHTML = '';
    
    const activeAlerts = allStocks
        .filter(s => s.m5_trend && s.signal_min_ago >= 0 && s.signal_min_ago <= 60)
        .sort((a, b) => a.signal_min_ago - b.signal_min_ago);

    if (activeAlerts.length === 0) {
        alertsBox.innerHTML = `<div class="alert-empty">لا توجد إشارات دخول 5د نشطة حالياً.</div>`;
        return;
    }

    const displayAlerts = activeAlerts.slice(0, 5);
    
    displayAlerts.forEach(stock => {
        const cleanName = stock.name.split(" ")[0] + " " + (stock.name.split(" ")[1] || "");
        const minutesText = stock.signal_min_ago === 0 ? 'الآن' : `قبل ${stock.signal_min_ago} د`;
        
        const alertItem = document.createElement('div');
        alertItem.className = 'radar-alert-item';
        alertItem.innerHTML = `
            <span class="alert-stock">${cleanName}</span>
            <span class="alert-time"><i class="fa-solid fa-clock"></i> ${minutesText}</span>
        `;
        alertsBox.appendChild(alertItem);
    });
}

// Show table status loading spinner
function showTableLoading() {
    tbody.innerHTML = `
        <tr>
            <td colspan="13" class="table-placeholder">
                <div class="loader-container">
                    <div class="spinner"></div>
                    <p>جاري فحص وتصفية أسهم تاسي... حساب المتوسطات و SuperTrend و RVOL و ADX...</p>
                </div>
            </td>
        </tr>
    `;
    resultsCount.textContent = "جاري الفحص...";
}

// Show table error message
function showTableError(msg) {
    tbody.innerHTML = `
        <tr>
            <td colspan="13" class="table-placeholder">
                <div class="no-records" style="color: var(--danger);">
                    <i class="fa-solid fa-circle-exclamation"></i>
                    <h3>فشل الاتصال بالماسح</h3>
                    <p>${msg}</p>
                </div>
            </td>
        </tr>
    `;
    resultsCount.textContent = "خطأ";
}

// Handle Subscription API Submit
async function handleSubscriptionSubmit(e) {
    e.preventDefault();
    const email = subscriberEmail.value.trim();
    if (!email) return;

    btnSubscribe.disabled = true;
    const origText = btnSubscribe.innerHTML;
    btnSubscribe.innerHTML = `<span class="spinner" style="width: 14px; height: 14px; border-width: 2px;"></span> جاري التسجيل...`;

    const payload = {
        email: email,
        sector_filter: selectSector.value,
        min_liquidity: parseFloat(sliderLiquidity.value),
        min_rvol: parseFloat(sliderRvol.value),
        min_score: 0,
        force_bullish: 1,
        enable_rvol_filter: 1,
        enable_st_filter: checkSTActive.checked ? 1 : 0
    };

    try {
        const response = await fetch('/api/subscribe', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const result = await response.json();
        
        if (response.ok && result.success) {
            showToast(
                "تم حفظ التنبيه",
                `تمت جدولة تنبيهات رادار تاسي اليومية للعنوان ${email} بنجاح.`,
                false
            );
            subscriberEmail.value = '';
        } else {
            showToast(
                "خطأ في حفظ التنبيه",
                result.detail || "عذراً، فشل تسجيل الاشتراك في الخدمة البريدية.",
                true
            );
        }
    } catch (err) {
        console.error("Subscribe submission error:", err);
        showToast(
            "خطأ في الاتصال",
            "عذراً، تعذر الاتصال بخوادم خدمة الاشتراك.",
            true
        );
    } finally {
        btnSubscribe.disabled = false;
        btnSubscribe.innerHTML = origText;
    }
}

// Live Stock Tracker functionality
let trackerWidget = null;
let priceInterval = null;

function initLiveStockTracker() {
    const input = document.getElementById('tracker-symbol-input');
    const button = document.getElementById('btn-load-tracker');
    const placeholder = document.getElementById('tracker-placeholder');
    const infoBox = document.getElementById('tracker-info-box');
    const livePriceEl = document.getElementById('tracker-live-price');
    const priceChangeEl = document.getElementById('tracker-price-change');
    const resolvedNameEl = document.getElementById('tracker-resolved-name');
    const resolvedSymEl = document.getElementById('tracker-resolved-symbol');
    
    if (!input || !button) return;
    
    // Add enter key support
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            button.click();
        }
    });
    
    button.addEventListener('click', async () => {
        const query = input.value.trim();
        if (!query) {
            showToast("تنبيه", "يرجى إدخال رمز أو اسم الشركة للبحث.", true);
            return;
        }
        
        button.disabled = true;
        const originalText = button.innerHTML;
        button.innerHTML = `<span class="spinner" style="width: 14px; height: 14px; border-width: 2px;"></span>`;
        
        try {
            let matchedStock = allStocks.find(s => {
                const cleanSym = s.symbol.replace('.SR', '').toUpperCase();
                const cleanName = s.name.toUpperCase();
                const cleanInput = query.toUpperCase();
                return cleanSym === cleanInput || cleanName.includes(cleanInput) || s.symbol.toUpperCase() === cleanInput;
            });
            
            let symbolToLoad = query;
            let nameToDisplay = query;
            let dbSymbol = query;
            
            if (matchedStock) {
                symbolToLoad = matchedStock.symbol;
                nameToDisplay = matchedStock.name;
                dbSymbol = matchedStock.symbol;
            }
            
            let tvSymbol = "";
            if (symbolToLoad.endsWith('.SR') || /^\d{4}$/.test(symbolToLoad)) {
                const num = symbolToLoad.replace('.SR', '');
                tvSymbol = `TADAWUL:${num}`;
                dbSymbol = `${num}.SR`;
                if (!matchedStock) {
                    nameToDisplay = `شركة ${num}`;
                }
            } else if (symbolToLoad.toUpperCase() === 'BTC' || symbolToLoad.toUpperCase() === 'BTCUSD' || symbolToLoad.toUpperCase() === 'BTCUSDT') {
                tvSymbol = 'BINANCE:BTCUSDT';
                dbSymbol = 'BTC-USD';
                nameToDisplay = 'Bitcoin';
            } else if (symbolToLoad.toUpperCase() === 'ETH' || symbolToLoad.toUpperCase() === 'ETHUSD' || symbolToLoad.toUpperCase() === 'ETHUSDT') {
                tvSymbol = 'BINANCE:ETHUSDT';
                dbSymbol = 'ETH-USD';
                nameToDisplay = 'Ethereum';
            } else {
                tvSymbol = symbolToLoad.toUpperCase();
                dbSymbol = symbolToLoad.toUpperCase();
                nameToDisplay = symbolToLoad.toUpperCase();
            }
            
            console.log(`[TRACKER] Loading symbol: ${tvSymbol}, API symbol: ${dbSymbol}`);
            
            if (placeholder) placeholder.style.display = 'none';
            
            if (typeof TradingView !== 'undefined') {
                document.getElementById('tradingview_tracker').innerHTML = '';
                trackerWidget = new TradingView.widget({
                    "width": "100%",
                    "height": 260,
                    "symbol": tvSymbol,
                    "interval": "5",
                    "timezone": "Asia/Riyadh",
                    "theme": "dark",
                    "style": "1",
                    "locale": "ar",
                    "toolbar_bg": "#1e293b",
                    "enable_publishing": false,
                    "hide_sidebars": true,
                    "allow_symbol_change": false,
                    "container_id": "tradingview_tracker",
                    "save_image": false,
                    "studies": []
                });
            } else {
                console.error("[TRACKER] TradingView object not found. Script may not have loaded.");
                document.getElementById('tradingview_tracker').innerHTML = `
                    <div style="color: var(--danger); text-align: center; padding: 20px;">
                        <i class="fa-solid fa-triangle-exclamation" style="font-size: 2rem; margin-bottom: 8px;"></i>
                        <br>فشل تحميل مكتبة الرسوم البيانية.
                    </div>
                `;
            }
            
            await updateTrackerPrice(dbSymbol, nameToDisplay, tvSymbol);
            
            if (priceInterval) clearInterval(priceInterval);
            priceInterval = setInterval(() => {
                updateTrackerPrice(dbSymbol, nameToDisplay, tvSymbol);
            }, 10000);
            
        } catch (error) {
            console.error("[TRACKER ERROR] Failed to load tracker:", error);
            showToast("خطأ", "فشل تحميل بيانات الرسم البياني والسعر المباشر.", true);
        } finally {
            button.disabled = false;
            button.innerHTML = originalText;
        }
    });
}

async function updateTrackerPrice(symbol, name, tvSymbol) {
    const infoBox = document.getElementById('tracker-info-box');
    const livePriceEl = document.getElementById('tracker-live-price');
    const priceChangeEl = document.getElementById('tracker-price-change');
    const resolvedNameEl = document.getElementById('tracker-resolved-name');
    const resolvedSymEl = document.getElementById('tracker-resolved-symbol');
    
    if (!infoBox) return;
    
    try {
        const response = await fetch(`/api/ticker-price?symbol=${encodeURIComponent(symbol)}`);
        if (!response.ok) {
            throw new Error(`Price fetch failed with status: ${response.status}`);
        }
        
        const data = await response.json();
        if (data.success) {
            infoBox.style.display = 'flex';
            resolvedNameEl.textContent = name;
            resolvedSymEl.textContent = tvSymbol;
            
            const isTASI = tvSymbol.startsWith('TADAWUL:');
            const currencySuffix = isTASI ? ' ريال' : ' $';
            livePriceEl.textContent = `${data.price.toFixed(2)}${currencySuffix}`;
            
            const changePercent = data.change;
            priceChangeEl.textContent = `${changePercent >= 0 ? '+' : ''}${changePercent.toFixed(2)}%`;
            
            if (changePercent >= 0) {
                priceChangeEl.style.color = 'var(--accent-teal)';
                livePriceEl.style.color = 'var(--accent-teal)';
            } else {
                priceChangeEl.style.color = 'var(--danger)';
                livePriceEl.style.color = 'var(--danger)';
            }
        }
    } catch (error) {
        console.warn("[TRACKER] Could not fetch real-time price from API, attempting local fallback:", error);
        
        const matchedStock = allStocks.find(s => 
            s.symbol.toUpperCase() === symbol.toUpperCase() || 
            s.symbol.replace('.SR', '').toUpperCase() === symbol.toUpperCase()
        );
        
        if (matchedStock) {
            infoBox.style.display = 'flex';
            resolvedNameEl.textContent = matchedStock.name;
            resolvedSymEl.textContent = tvSymbol;
            
            const currencySuffix = tvSymbol.startsWith('TADAWUL:') ? ' ريال' : ' $';
            livePriceEl.textContent = `${matchedStock.price.toFixed(2)}${currencySuffix}`;
            
            const changePercent = matchedStock.change_percent;
            priceChangeEl.textContent = `${changePercent >= 0 ? '+' : ''}${changePercent.toFixed(2)}%`;
            
            if (changePercent >= 0) {
                priceChangeEl.style.color = 'var(--accent-teal)';
                livePriceEl.style.color = 'var(--accent-teal)';
            } else {
                priceChangeEl.style.color = 'var(--danger)';
                livePriceEl.style.color = 'var(--danger)';
            }
        } else {
            infoBox.style.display = 'flex';
            resolvedNameEl.textContent = name;
            resolvedSymEl.textContent = tvSymbol;
            livePriceEl.textContent = '--';
            priceChangeEl.textContent = '--%';
            priceChangeEl.style.color = 'var(--text-muted)';
            livePriceEl.style.color = 'var(--text-primary)';
        }
    }
}

// Toast System
let toastTimeout = null;

function showToast(title, desc, isError = false) {
    const toast = document.getElementById('toast');
    const toastIcon = document.getElementById('toast-icon');
    const toastTitle = document.getElementById('toast-title');
    const toastDesc = document.getElementById('toast-desc');

    toast.className = 'toast';
    
    if (isError) {
        toast.classList.add('error');
        toastIcon.className = 'fa-solid fa-circle-xmark toast-icon';
    } else {
        toastIcon.className = 'fa-solid fa-circle-check toast-icon';
    }

    toastTitle.textContent = title;
    toastDesc.textContent = desc;

    toast.classList.remove('hidden');

    clearTimeout(toastTimeout);
    toastTimeout = setTimeout(() => {
        hideToast();
    }, 5000);
}

function hideToast() {
    const toast = document.getElementById('toast');
    toast.classList.add('hidden');
}

// ==================================================
// News panel functions
// ==================================================

// Load and display news for a specific stock
async function loadStockNews(stock) {
    const symbol = stock.symbol;
    const cleanName = stock.name.split(" ")[0] + " " + (stock.name.split(" ")[1] || "");
    
    // Open news sidebar
    if (mainWorkspace) mainWorkspace.classList.add('has-news');
    if (newsSidebar) newsSidebar.classList.remove('collapsed');
    
    // Update header
    if (newsStockName) newsStockName.textContent = `${cleanName} (${symbol.replace('.SR', '')})`;
    
    // Show loading
    if (newsListBox) {
        newsListBox.innerHTML = `
            <div class="news-empty">
                <div class="spinner" style="width: 20px; height: 20px; border-width: 2px; margin: 0 auto 10px auto;"></div>
                جاري جلب أحدث الأخبار المالية...
            </div>
        `;
    }
    
    try {
        console.log(`[NEWS] Fetching news for symbol: ${symbol}`);
        const response = await fetch(`/api/news?symbol=${symbol}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        console.log(`[NEWS] API response for ${symbol}:`, result);
        
        if (result.success && result.data && result.data.length > 0) {
            renderNewsItems(result.data);
        } else {
            showNewsEmpty("لا توجد أخبار حديثة لهذا السهم");
        }
    } catch (error) {
        console.error("[NEWS ERROR] Failed to load news:", error);
        showNewsEmpty("فشل تحميل الأخبار. تحقق من اتصال الشبكة.");
    }
}

// Render news cards inside the sidebar list
function renderNewsItems(items) {
    if (!newsListBox) return;
    newsListBox.innerHTML = '';
    
    items.forEach(item => {
        const card = document.createElement('div');
        card.className = 'news-item';
        card.innerHTML = `
            <div class="news-title">
                <a href="${item.link}" target="_blank" rel="noopener noreferrer">${item.title}</a>
            </div>
            <div class="news-meta">
                <span class="news-source">${item.source}</span>
                <span class="news-date" dir="ltr">${item.published}</span>
            </div>
        `;
        newsListBox.appendChild(card);
    });
}

// Show empty state inside the news panel
function showNewsEmpty(message) {
    if (!newsListBox) return;
    newsListBox.innerHTML = `
        <div class="news-empty">
            <i class="fa-solid fa-circle-info" style="font-size: 24px; color: var(--text-muted); margin-bottom: 8px; display: block;"></i>
            ${message}
        </div>
    `;
}

// Close the news panel and resize grid layout
function closeNewsSidebar() {
    if (mainWorkspace) mainWorkspace.classList.remove('has-news');
    if (newsSidebar) newsSidebar.classList.add('collapsed');
}

// Update Table Headers dynamically based on mode
function updateTableHeaders(mode) {
    const thead = document.querySelector('.scanner-table thead');
    if (!thead) return;
    
    if (mode === 'manual') {
        thead.innerHTML = `
            <tr>
                <th class="sortable" data-sort="symbol">الرمز <i class="fa-solid fa-sort"></i></th>
                <th class="sortable" data-sort="name">اسم الشركة <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-right" data-sort="price">السعر (ريال) <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-right" data-sort="change_percent">التغير % <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="daily_trend">الاتجاه <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="custom_rsi">RSI <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="adx">ADX <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="rvol">الحجم <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="daily_value">السيولة <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="custom_sma">قيمة SMA <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="adx">قوة الاتجاه <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="score">Score <i class="fa-solid fa-sort"></i></th>
                <th class="text-center">حالة التصفية</th>
            </tr>
        `;
    } else {
        thead.innerHTML = `
            <tr>
                <th class="sortable" data-sort="symbol">الرمز <i class="fa-solid fa-sort"></i></th>
                <th class="sortable" data-sort="name">اسم الشركة <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-right" data-sort="price">السعر (ريال) <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-right" data-sort="change_percent">التغير % <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="daily_trend">اليومي <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="hourly_trend">الساعة <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="m5_trend">5m <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="rvol">RVOL <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="daily_value">السيولة <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="signal_min_ago">عمر الإشارة <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="trend_strength">قوة الاتجاه <i class="fa-solid fa-sort"></i></th>
                <th class="sortable text-center" data-sort="score">Score <i class="fa-solid fa-sort"></i></th>
                <th class="text-center">حالة المضاربة</th>
            </tr>
        `;
    }
    
    // Re-attach sort listeners
    thead.querySelectorAll('th.sortable').forEach(th => {
        th.addEventListener('click', () => {
            const col = th.getAttribute('data-sort');
            handleSort(col);
        });
    });

    syncSortHeaderUI();
}

// Synchronize Sorting Icon/UI state for headers
function syncSortHeaderUI() {
    document.querySelectorAll('.scanner-table th.sortable').forEach(th => {
        const colName = th.getAttribute('data-sort');
        const icon = th.querySelector('i');
        if (!icon) return;
        if (colName === sortColumn) {
            icon.className = sortDirection === 'asc' ? 'fa-solid fa-sort-up' : 'fa-solid fa-sort-down';
            th.classList.add('active-sort');
        } else {
            icon.className = 'fa-solid fa-sort';
            th.classList.remove('active-sort');
        }
    });
}

// Fetch Advanced Manual Search Data from Backend
async function fetchManualSearchData() {
    showTableLoading();
    
    const timeframe = manualTimeframe.value;
    const smaPeriod = parseInt(manualSma.value) || 50;
    const rsiThreshold = parseFloat(manualRsi.value) || 30;
    const adxThreshold = parseFloat(manualAdx.value) || 20;
    const minVolume = parseFloat(manualVolume.value) || 50000;
    
    try {
        const queryParams = new URLSearchParams({
            mode: 'manual',
            timeframe: timeframe,
            sma_period: smaPeriod,
            rsi_threshold: rsiThreshold,
            adx_threshold: adxThreshold,
            min_volume: minVolume
        });
        
        const url = `/api/scan?${queryParams.toString()}`;
        console.log(`[FRONTEND] Fetching manual search data: ${url}`);
        
        const response = await fetch(url);
        if (!response.ok) {
            console.error(`[FRONTEND] HTTP Error! Status: ${response.status}`);
            if (response.status === 500) {
                showTableError("فشل البحث اليدوي الداخلي (خطأ 500). يرجى مراجعة سجلات الخادم الخلفي.");
            } else {
                showTableError(`خطأ في استجابة الخادم: (رمز الحالة ${response.status})`);
            }
            return;
        }
        
        const result = await response.json();
        console.log("[FRONTEND] Manual Search API Parsed Data:", result);
        
        if (result.success && result.data) {
            searchMode = "manual";
            updateTableHeaders("manual");
            allStocks = result.data;
            lastFetchTimestamp = new Date();
            lastUpdateTimeLabel.textContent = 'الآن';
            
            // In manual mode, we sort by score (RSI) desc by default
            sortColumn = 'score';
            sortDirection = 'desc';
            
            // Pass results through main renderer and filtering flow
            applyFilters();
        } else {
            showTableError("تنسيق استجابة البحث اليدوي غير صالحة.");
        }
    } catch (error) {
        console.error("[FRONTEND ERROR] Manual fetch failed:", error);
        if (error.name === 'TypeError' || error.message.toLowerCase().includes('failed to fetch')) {
            showTableError("الخادم متوقف أو غير متاح. يرجى التأكد من تشغيل ملف Launch.bat لتشغيل الخادم.");
        } else {
            showTableError(`تعذر تحميل بيانات البحث اليدوي: ${error.message}`);
        }
    }
}
