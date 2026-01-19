// News Scraper Dashboard JavaScript

let currentPage = 1;
let selectedSources = [];

// Ініціалізація при завантаженні
document.addEventListener('DOMContentLoaded', function() {
    initTabs();
    loadStats();
    loadSources();
    loadSourcesList();

    // Автооновлення статистики кожні 30 сек
    setInterval(loadStats, 30000);
});

// Tabs Navigation
function initTabs() {
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabName = btn.dataset.tab;

            // Remove active class from all
            tabButtons.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));

            // Add active to clicked
            btn.classList.add('active');
            document.getElementById(tabName + '-tab').classList.add('active');

            // Load data for tab
            if (tabName === 'news') {
                loadNews();
            }
        });
    });
}

// Load Statistics
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();

        // Update status badges
        updateStatus('pg-status', data.postgresql.status);
        updateStatus('chroma-status', data.chromadb.status);

        // Update stat cards
        document.getElementById('total-news').textContent = data.postgresql.total || 0;
        document.getElementById('today-news').textContent = data.postgresql.today || 0;
        document.getElementById('vector-count').textContent = data.chromadb.total || 0;
        document.getElementById('sources-count').textContent = Object.keys(data.sources || {}).length;

        // Update sources chart
        renderSourcesChart(data.sources || {});

        // Update recent news
        renderRecentNews(data.recent || []);

    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

function updateStatus(elementId, status) {
    const element = document.getElementById(elementId);
    const span = element.querySelector('span');

    if (status === 'connected') {
        span.textContent = '✓ З\'єднано';
        element.classList.add('connected');
        element.classList.remove('disconnected');
    } else {
        span.textContent = '✗ Не підключено';
        element.classList.add('disconnected');
        element.classList.remove('connected');
    }
}

// Render Sources Chart
function renderSourcesChart(sources) {
    const container = document.getElementById('sources-chart');
    container.innerHTML = '';

    const sortedSources = Object.entries(sources)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);

    if (sortedSources.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #6b7280;">Немає даних</p>';
        return;
    }

    const maxCount = Math.max(...sortedSources.map(s => s[1]));

    sortedSources.forEach(([source, count]) => {
        const percentage = (count / maxCount) * 100;

        const bar = document.createElement('div');
        bar.style.cssText = `
            display: flex;
            align-items: center;
            margin-bottom: 12px;
            gap: 10px;
        `;

        bar.innerHTML = `
            <div style="width: 150px; font-size: 14px; color: #374151;">${source}</div>
            <div style="flex: 1; background: #e5e7eb; border-radius: 4px; height: 24px; overflow: hidden;">
                <div style="
                    background: linear-gradient(90deg, #3b82f6, #2563eb);
                    height: 100%;
                    width: ${percentage}%;
                    transition: width 0.3s;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    color: white;
                    font-size: 12px;
                    font-weight: 600;
                ">${count}</div>
            </div>
        `;

        container.appendChild(bar);
    });
}

// Render Recent News
function renderRecentNews(news) {
    const container = document.getElementById('recent-news');
    container.innerHTML = '';

    if (news.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #6b7280;">Немає новин</p>';
        return;
    }

    news.forEach(item => {
        const newsItem = document.createElement('div');
        newsItem.className = 'news-item';
        newsItem.innerHTML = `
            <div class="news-item-title">${item.title}</div>
            <div class="news-item-meta">${item.source} • ${formatDate(item.date)}</div>
        `;
        container.appendChild(newsItem);
    });
}

// Load News
async function loadNews(page = 1) {
    const search = document.getElementById('search-input')?.value || '';
    const source = document.getElementById('source-filter')?.value || '';

    try {
        const params = new URLSearchParams({
            page: page,
            per_page: 20,
            search: search,
            source: source
        });

        const response = await fetch(`/api/news?${params}`);
        const data = await response.json();

        renderNews(data.news);
        renderPagination(data.page, data.pages);

    } catch (error) {
        console.error('Error loading news:', error);
    }
}

function renderNews(news) {
    const container = document.getElementById('news-container');
    container.innerHTML = '';

    if (news.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #6b7280; grid-column: 1/-1;">Новин не знайдено</p>';
        return;
    }

    news.forEach(item => {
        const card = document.createElement('div');
        card.className = 'news-card';
        card.innerHTML = `
            ${item.image_url ? `<img src="${item.image_url}" class="news-card-image" onerror="this.style.display='none'">` : ''}
            <div class="news-card-content">
                <div class="news-card-title">${item.title}</div>
                <div class="news-card-summary">${item.summary || 'Немає опису'}</div>
                <div class="news-card-meta">
                    <span class="news-source">${item.source}</span>
                    <span>${formatDate(item.published_date)}</span>
                </div>
                <a href="${item.url}" target="_blank" style="margin-top: 10px; display: inline-block; color: #3b82f6; text-decoration: none;">Читати далі →</a>
            </div>
        `;
        container.appendChild(card);
    });
}

function renderPagination(currentPage, totalPages) {
    const container = document.getElementById('pagination');
    container.innerHTML = '';

    if (totalPages <= 1) return;

    for (let i = 1; i <= Math.min(totalPages, 10); i++) {
        const btn = document.createElement('button');
        btn.textContent = i;
        btn.className = i === currentPage ? 'active' : '';
        btn.onclick = () => loadNews(i);
        container.appendChild(btn);
    }
}

// RAG Search
async function ragSearch() {
    const query = document.getElementById('rag-query').value;
    const nResults = document.getElementById('rag-results').value;

    if (!query.trim()) {
        alert('Введіть запит для пошуку');
        return;
    }

    const container = document.getElementById('rag-results-container');
    container.innerHTML = '<div class="loading"></div>';

    try {
        const response = await fetch('/api/rag/search', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({query, n_results: parseInt(nResults)})
        });

        const data = await response.json();

        if (data.success) {
            renderRagResults(data.results);
        } else {
            container.innerHTML = `<p style="color: #ef4444;">Помилка: ${data.error}</p>`;
        }

    } catch (error) {
        container.innerHTML = `<p style="color: #ef4444;">Помилка: ${error.message}</p>`;
    }
}

function renderRagResults(results) {
    const container = document.getElementById('rag-results-container');
    container.innerHTML = '';

    if (results.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #6b7280;">Нічого не знайдено</p>';
        return;
    }

    results.forEach(result => {
        const card = document.createElement('div');
        card.className = 'rag-result-card';

        const score = (result.score * 100).toFixed(0);

        card.innerHTML = `
            <div class="rag-score">Релевантність: ${score}%</div>
            <div class="rag-result-title">${result.metadata.title}</div>
            <div class="rag-result-text">${result.text}</div>
            <div class="rag-result-meta">
                <span>📰 ${result.metadata.source}</span>
                <span>📅 ${formatDate(result.metadata.published_date)}</span>
                <span>🌐 ${result.metadata.language === 'uk' ? 'Українська' : 'English'}</span>
            </div>
            <a href="${result.metadata.url}" target="_blank" style="margin-top: 10px; display: inline-block; color: #3b82f6; text-decoration: none;">Читати повністю →</a>
        `;

        container.appendChild(card);
    });
}

// Load Sources for Filter
async function loadSources() {
    try {
        const response = await fetch('/api/sources');
        const sources = await response.json();

        const select = document.getElementById('source-filter');

        sources.forEach(source => {
            const option = document.createElement('option');
            option.value = source.name;
            option.textContent = source.name;
            select.appendChild(option);
        });

    } catch (error) {
        console.error('Error loading sources:', error);
    }
}

// Load Sources List for Scraper
async function loadSourcesList() {
    try {
        const response = await fetch('/api/sources');
        const sources = await response.json();

        const container = document.getElementById('sources-list');
        container.innerHTML = '';

        const groupedSources = {
            'Українські ЗМІ': sources.filter(s => s.type === 'ukrainian'),
            'Міжнародні': sources.filter(s => s.type === 'international'),
            'Технологічні': sources.filter(s => s.type === 'tech'),
            'RSS': sources.filter(s => s.type === 'rss')
        };

        Object.entries(groupedSources).forEach(([group, items]) => {
            if (items.length > 0) {
                const groupDiv = document.createElement('div');
                groupDiv.style.cssText = 'grid-column: 1/-1; font-weight: 600; margin-top: 15px; color: #374151;';
                groupDiv.textContent = group;
                container.appendChild(groupDiv);

                items.forEach(source => {
                    const label = document.createElement('label');
                    label.className = 'source-checkbox';
                    label.innerHTML = `
                        <input type="checkbox" value="${source.id}" onchange="toggleSource('${source.id}', this)">
                        ${source.name}
                    `;
                    container.appendChild(label);
                });
            }
        });

    } catch (error) {
        console.error('Error loading sources list:', error);
    }
}

function toggleSource(sourceId, checkbox) {
    if (checkbox.checked) {
        selectedSources.push(sourceId);
        checkbox.parentElement.classList.add('checked');
    } else {
        selectedSources = selectedSources.filter(s => s !== sourceId);
        checkbox.parentElement.classList.remove('checked');
    }
}

function selectAllSources() {
    const checkboxes = document.querySelectorAll('#sources-list input[type="checkbox"]');
    checkboxes.forEach(cb => {
        cb.checked = true;
        cb.parentElement.classList.add('checked');
        if (!selectedSources.includes(cb.value)) {
            selectedSources.push(cb.value);
        }
    });
}

function deselectAllSources() {
    const checkboxes = document.querySelectorAll('#sources-list input[type="checkbox"]');
    checkboxes.forEach(cb => {
        cb.checked = false;
        cb.parentElement.classList.remove('checked');
    });
    selectedSources = [];
}

// Start Scraper
async function startScraper() {
    if (selectedSources.length === 0) {
        alert('Виберіть хоча б одне джерело');
        return;
    }

    const statusDiv = document.getElementById('scraper-status');
    statusDiv.innerHTML = '<div class="loading"></div>';

    try {
        const response = await fetch('/api/scraper/run', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({spiders: selectedSources})
        });

        const data = await response.json();

        if (data.success) {
            statusDiv.className = 'status-message success';
            statusDiv.innerHTML = `
                ✓ ${data.message}<br>
                <small>Процес запущено (PID: ${data.pid}). Перевіряйте термінал для деталей.</small>
            `;

            // Оновити статистику через 5 секунд
            setTimeout(loadStats, 5000);
        } else {
            statusDiv.className = 'status-message error';
            statusDiv.textContent = `✗ Помилка: ${data.error}`;
        }

    } catch (error) {
        statusDiv.className = 'status-message error';
        statusDiv.textContent = `✗ Помилка: ${error.message}`;
    }
}

// Utility Functions
function formatDate(dateString) {
    if (!dateString) return 'Невідомо';

    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;

    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 60) return `${minutes} хв тому`;
    if (hours < 24) return `${hours} год тому`;
    if (days < 7) return `${days} дн тому`;

    return date.toLocaleDateString('uk-UA');
}
