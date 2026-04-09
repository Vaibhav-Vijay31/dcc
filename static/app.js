/**
 * DCC Dashboard — Client-Side Application
 * ========================================
 * Handles form submissions, API calls, and dynamic result rendering.
 */

const API_BASE = window.location.origin;

// ═══════════════════════════════════════════════════════════════
// Initialization
// ═══════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initForms();
    initCardInput();
    initSwapButton();
    checkHealth();
    loadStats();
});

// ═══════════════════════════════════════════════════════════════
// Tab Navigation
// ═══════════════════════════════════════════════════════════════

function initTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    const panels = document.querySelectorAll('.tab-panel');

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const target = tab.dataset.tab;

            tabs.forEach(t => t.classList.remove('active'));
            panels.forEach(p => p.classList.remove('active'));

            tab.classList.add('active');

            const panelId = {
                'transaction': 'panelTransaction',
                'bin-lookup': 'panelBinLookup',
                'exchange': 'panelExchange',
                'docs': 'panelDocs',
            }[target];

            document.getElementById(panelId)?.classList.add('active');
        });
    });
}

// ═══════════════════════════════════════════════════════════════
// Card Number Input Formatting
// ═══════════════════════════════════════════════════════════════

function initCardInput() {
    const inputs = [
        document.getElementById('cardNumber'),
        document.getElementById('binCardNumber'),
    ];

    inputs.forEach(input => {
        if (!input) return;

        input.addEventListener('input', (e) => {
            let val = e.target.value.replace(/\D/g, '');
            val = val.substring(0, 16);

            // Format with spaces every 4 digits
            let formatted = '';
            for (let i = 0; i < val.length; i++) {
                if (i > 0 && i % 4 === 0) formatted += ' ';
                formatted += val[i];
            }
            e.target.value = formatted;

            // Detect card brand
            if (input.id === 'cardNumber') {
                updateCardBrandIcon(val);
            }
        });
    });
}

function updateCardBrandIcon(number) {
    const icon = document.getElementById('cardBrand');
    if (!icon) return;

    if (number.startsWith('4')) {
        icon.textContent = '💳 Visa';
        icon.style.color = '#6366f1';
        icon.style.fontSize = '0.7rem';
        icon.style.fontWeight = '700';
    } else if (/^5[1-5]/.test(number)) {
        icon.textContent = '💳 MC';
        icon.style.color = '#f59e0b';
        icon.style.fontSize = '0.7rem';
        icon.style.fontWeight = '700';
    } else if (/^3[47]/.test(number)) {
        icon.textContent = '🚫 Amex';
        icon.style.color = '#ef4444';
        icon.style.fontSize = '0.7rem';
        icon.style.fontWeight = '700';
    } else {
        icon.textContent = '';
    }
}

// ═══════════════════════════════════════════════════════════════
// Swap Button
// ═══════════════════════════════════════════════════════════════

function initSwapButton() {
    const btn = document.getElementById('swapCurrencies');
    if (!btn) return;

    btn.addEventListener('click', () => {
        const from = document.getElementById('fromCurrency');
        const to = document.getElementById('toCurrency');
        const temp = from.value;
        from.value = to.value;
        to.value = temp;
    });
}

// ═══════════════════════════════════════════════════════════════
// Form Handlers
// ═══════════════════════════════════════════════════════════════

function initForms() {
    // DCC Process Form
    const dccForm = document.getElementById('dccForm');
    if (dccForm) {
        dccForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await processTransaction();
        });
    }

    // BIN Lookup Form
    const binForm = document.getElementById('binForm');
    if (binForm) {
        binForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await lookupBIN();
        });
    }

    // Exchange Rate Form
    const exchangeForm = document.getElementById('exchangeForm');
    if (exchangeForm) {
        exchangeForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await getExchangeRate();
        });
    }
}

// ─── Process DCC Transaction ─────────────────────────────────

async function processTransaction() {
    const btn = document.getElementById('processBtn');
    const cardNumber = document.getElementById('cardNumber').value.replace(/\s/g, '');
    const amount = parseFloat(document.getElementById('txnAmount').value);
    const currency = document.getElementById('txnCurrency').value;
    const convertToHome = document.getElementById('convertToggle').checked;

    btn.classList.add('loading');
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/api/v1/dcc/process`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                card_number: cardNumber,
                amount: amount,
                transaction_currency: currency,
                convert_to_home: convertToHome,
            }),
        });

        const data = await response.json();
        renderTransactionResult(data);
    } catch (error) {
        renderError('resultContent', 'resultPlaceholder', `Network error: ${error.message}`);
    } finally {
        btn.classList.remove('loading');
        btn.disabled = false;
    }
}

function renderTransactionResult(data) {
    const content = document.getElementById('resultContent');
    const placeholder = document.getElementById('resultPlaceholder');

    placeholder.classList.add('hidden');
    content.classList.remove('hidden');

    if (!data.success) {
        content.innerHTML = `
            <div class="result-header">
                <div class="result-icon error">❌</div>
                <div>
                    <div class="result-title">Transaction Failed</div>
                    <div class="result-subtitle">${data.step || 'validation'} error</div>
                </div>
            </div>
            <div class="error-box">
                <strong>Error:</strong> ${data.error || data.errors?.join(', ') || 'Unknown error'}
            </div>
        `;
        return;
    }

    const card = data.card_info;
    const txn = data.transaction;

    let html = `
        <div class="result-header">
            <div class="result-icon success">✅</div>
            <div>
                <div class="result-title">Transaction Processed</div>
                <div class="result-subtitle">${card.brand} · ${card.type} · ${card.category}</div>
            </div>
        </div>

        <div class="result-section">
            <div class="section-label">🏦 Card Information</div>
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">BIN</div>
                    <div class="info-value">${card.bin}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Brand</div>
                    <div class="info-value">${card.brand}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Issuer</div>
                    <div class="info-value">${card.issuer}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Country</div>
                    <div class="info-value">${card.issuing_country.name} (${card.issuing_country.code})</div>
                </div>
            </div>
        </div>

        <div class="result-section">
            <div class="section-label">💱 Currency Details</div>
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">Home Currency</div>
                    <div class="info-value highlight">${txn.home_currency}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Local Currency</div>
                    <div class="info-value highlight">${txn.local_currency}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">DCC Available</div>
                    <div class="info-value ${txn.dcc_available ? 'success-text' : 'warning-text'}">${txn.dcc_available ? 'Yes' : 'No (Same Currency)'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Charging In</div>
                    <div class="info-value">${txn.currency_used}</div>
                </div>
            </div>
        </div>

        <div class="result-section">
            <div class="section-label">💰 Amount</div>
            <div class="info-grid">
                <div class="info-item full">
                    <div class="info-label">Final Amount</div>
                    <div class="info-value highlight" style="font-size:1.4rem;">${txn.final_currency} ${formatNumber(txn.final_amount)}</div>
                </div>
            </div>
        </div>
    `;

    // DCC Conversion Details
    if (txn.conversion) {
        html += `
            <div class="dcc-offer-box">
                <div class="dcc-offer-title">✨ DCC Conversion Applied</div>
                <div class="dcc-amount">${txn.final_currency} ${formatNumber(txn.final_amount)}</div>
                <div class="dcc-rate-info">
                    Exchange Rate: ${txn.conversion.exchange_rate}<br>
                    Markup: ${txn.conversion.markup_percent}%<br>
                    Effective Rate: ${txn.conversion.effective_rate}<br>
                    Original: ${txn.local_currency} ${formatNumber(txn.amount)}
                </div>
            </div>
        `;
    }

    // DCC Offer (when not converted)
    if (txn.dcc_offer) {
        html += `
            <div class="dcc-offer-box">
                <div class="dcc-offer-title">💡 DCC Offer Available</div>
                <div class="dcc-amount">${txn.dcc_offer.home_currency} ${formatNumber(txn.dcc_offer.estimated_amount)}</div>
                <div class="dcc-rate-info">
                    ${txn.dcc_offer.message}<br>
                    Rate: ${txn.dcc_offer.exchange_rate} (+ ${txn.dcc_offer.markup_percent}% markup)<br>
                    <em style="color: var(--accent-2);">Toggle "Convert to home currency" to apply.</em>
                </div>
            </div>
        `;
    }

    // Message
    if (txn.message) {
        html += `
            <div class="info-item full" style="margin-top:1rem; background: rgba(99,102,241,0.05); border-color: rgba(99,102,241,0.15);">
                <div class="info-label">Message</div>
                <div class="info-value" style="font-family: var(--font-sans); font-size: 0.8rem; font-weight: 400; line-height: 1.5;">${txn.message}</div>
            </div>
        `;
    }

    content.innerHTML = html;
}

// ─── BIN Lookup ──────────────────────────────────────────────

async function lookupBIN() {
    const btn = document.getElementById('binLookupBtn');
    const cardNumber = document.getElementById('binCardNumber').value.replace(/\s/g, '');

    btn.classList.add('loading');
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/api/v1/dcc/bin-lookup`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ card_number: cardNumber }),
        });

        const data = await response.json();
        renderBINResult(data);
    } catch (error) {
        renderError('binResultContent', 'binResultPlaceholder', `Network error: ${error.message}`);
    } finally {
        btn.classList.remove('loading');
        btn.disabled = false;
    }
}

function renderBINResult(data) {
    const content = document.getElementById('binResultContent');
    const placeholder = document.getElementById('binResultPlaceholder');

    placeholder.classList.add('hidden');
    content.classList.remove('hidden');

    if (!data.success) {
        content.innerHTML = `
            <div class="result-header">
                <div class="result-icon error">❌</div>
                <div>
                    <div class="result-title">BIN Lookup Failed</div>
                    <div class="result-subtitle">Card not recognized</div>
                </div>
            </div>
            <div class="error-box"><strong>Error:</strong> ${data.error}</div>
        `;
        return;
    }

    const d = data.data;
    content.innerHTML = `
        <div class="result-header">
            <div class="result-icon success">✅</div>
            <div>
                <div class="result-title">BIN Found</div>
                <div class="result-subtitle">${d.brand} · ${d.type}</div>
            </div>
        </div>

        <div class="result-section">
            <div class="section-label">🏦 Card Details</div>
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">BIN</div>
                    <div class="info-value">${d.bin}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Brand</div>
                    <div class="info-value">${d.brand}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Type</div>
                    <div class="info-value">${d.type}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Category</div>
                    <div class="info-value">${d.category}</div>
                </div>
            </div>
        </div>

        <div class="result-section">
            <div class="section-label">🌍 Issuing Information</div>
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">Issuer</div>
                    <div class="info-value">${d.issuer}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Country</div>
                    <div class="info-value">${d.country.name}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Country Code</div>
                    <div class="info-value">${d.country.code} / ${d.country.alpha3}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Home Currency</div>
                    <div class="info-value highlight">${d.home_currency}</div>
                </div>
            </div>
        </div>
    `;
}

// ─── Exchange Rate ───────────────────────────────────────────

async function getExchangeRate() {
    const btn = document.getElementById('exchangeBtn');
    const from = document.getElementById('fromCurrency').value;
    const to = document.getElementById('toCurrency').value;
    const amount = document.getElementById('exchangeAmount').value;

    btn.classList.add('loading');
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/api/v1/dcc/exchange-rate?from=${from}&to=${to}&amount=${amount}`);
        const data = await response.json();
        renderExchangeResult(data, from, to, amount);
    } catch (error) {
        renderError('exchangeResultContent', 'exchangeResultPlaceholder', `Network error: ${error.message}`);
    } finally {
        btn.classList.remove('loading');
        btn.disabled = false;
    }
}

function renderExchangeResult(data, from, to, amount) {
    const content = document.getElementById('exchangeResultContent');
    const placeholder = document.getElementById('exchangeResultPlaceholder');

    placeholder.classList.add('hidden');
    content.classList.remove('hidden');

    if (!data.success) {
        content.innerHTML = `
            <div class="result-header">
                <div class="result-icon error">❌</div>
                <div>
                    <div class="result-title">Rate Fetch Failed</div>
                    <div class="result-subtitle">${from} → ${to}</div>
                </div>
            </div>
            <div class="error-box"><strong>Error:</strong> ${data.error}</div>
        `;
        return;
    }

    const d = data.data;
    content.innerHTML = `
        <div class="result-header">
            <div class="result-icon success">✅</div>
            <div>
                <div class="result-title">Exchange Rate</div>
                <div class="result-subtitle">${d.from_currency} → ${d.to_currency}</div>
            </div>
        </div>

        <div class="dcc-offer-box" style="margin-top:0;">
            <div class="dcc-offer-title">Conversion Result</div>
            <div class="dcc-amount">${d.to_currency} ${formatNumber(d.converted_amount)}</div>
            <div class="dcc-rate-info">
                1 ${d.from_currency} = ${d.exchange_rate} ${d.to_currency}
            </div>
        </div>

        <div class="result-section" style="margin-top:1.5rem;">
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">From</div>
                    <div class="info-value">${d.from_currency}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">To</div>
                    <div class="info-value">${d.to_currency}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Amount</div>
                    <div class="info-value">${formatNumber(d.original_amount)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Rate</div>
                    <div class="info-value">${d.exchange_rate}</div>
                </div>
            </div>
        </div>
    `;
}

// ═══════════════════════════════════════════════════════════════
// Health Check & Stats
// ═══════════════════════════════════════════════════════════════

async function checkHealth() {
    const badge = document.getElementById('statusBadge');
    try {
        const response = await fetch(`${API_BASE}/api/v1/health`);
        const data = await response.json();

        if (data.status === 'healthy') {
            badge.classList.add('connected');
            badge.innerHTML = `<span class="status-dot"></span> Online`;

            // Update uptime stat
            const uptimeEl = document.getElementById('statUptime');
            if (uptimeEl) {
                uptimeEl.textContent = formatUptime(data.uptime_seconds);
            }
        }
    } catch {
        badge.innerHTML = `<span class="status-dot"></span> Offline`;
    }
}

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/v1/dcc/stats`);
        const data = await response.json();

        if (data.success) {
            const stats = data.data;
            document.getElementById('statBins').textContent = stats.total_bins.toLocaleString();
            document.getElementById('statCountries').textContent = stats.countries_count;
            document.getElementById('statBrands').textContent = Object.keys(stats.brands).length;
        }
    } catch {
        // Silently fail
    }
}

// ═══════════════════════════════════════════════════════════════
// Utilities
// ═══════════════════════════════════════════════════════════════

function renderError(contentId, placeholderId, message) {
    const content = document.getElementById(contentId);
    const placeholder = document.getElementById(placeholderId);

    placeholder.classList.add('hidden');
    content.classList.remove('hidden');

    content.innerHTML = `
        <div class="result-header">
            <div class="result-icon error">❌</div>
            <div>
                <div class="result-title">Error</div>
                <div class="result-subtitle">Something went wrong</div>
            </div>
        </div>
        <div class="error-box"><strong>Error:</strong> ${message}</div>
    `;
}

function formatNumber(num) {
    if (num === undefined || num === null) return '—';
    return parseFloat(num).toLocaleString('en-US', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    });
}

function formatUptime(seconds) {
    if (seconds < 60) return `${Math.floor(seconds)}s`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h`;
    return `${Math.floor(seconds / 86400)}d`;
}

// Refresh health every 30 seconds
setInterval(checkHealth, 30000);
