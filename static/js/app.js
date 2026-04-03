/**
 * 化工原材料价格查询系统 - 前端逻辑
 */

// 全局变量
let currentPage = 1;
let currentSearch = '';
let priceChart = null;

// API基础路径
const API_BASE = '/api';

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadPrices();
});

/**
 * 加载统计数据
 */
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`);
        const result = await response.json();
        
        if (result.success) {
            const data = result.data;
            document.getElementById('totalProducts').textContent = data.total_products || 0;
            document.getElementById('totalRecords').textContent = data.total_records || 0;
            document.getElementById('totalSources').textContent = data.sources.length || 0;
            
            if (data.last_update) {
                document.getElementById('lastUpdate').textContent = 
                    `最后更新: ${formatDateTime(data.last_update)}`;
            }
        }
    } catch (error) {
        console.error('加载统计数据失败:', error);
    }
}

/**
 * 加载价格数据
 */
async function loadPrices(page = 1) {
    showLoading(true);
    currentPage = page;
    
    try {
        let url = `${API_BASE}/prices?page=${page}&limit=30`;
        if (currentSearch) {
            url += `&search=${encodeURIComponent(currentSearch)}`;
        }
        
        const response = await fetch(url);
        const result = await response.json();
        
        if (result.success) {
            renderPriceTable(result.data);
            renderPagination(result.pagination);
            updatePaginationInfo(result.pagination);
        }
    } catch (error) {
        console.error('加载价格数据失败:', error);
        showEmptyState();
    } finally {
        showLoading(false);
    }
}

/**
 * 渲染价格表格
 */
function renderPriceTable(data) {
    const tbody = document.getElementById('priceTableBody');
    
    if (!data || data.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center py-5 text-muted">
                    <i class="fas fa-inbox fa-2x mb-2 d-block"></i>
                    暂无数据
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = data.map(item => `
        <tr>
            <td>
                <span class="product-name" onclick="showHistory(${item.product_id}, '${escapeHtml(item.product_name)}')">
                    ${escapeHtml(item.product_name)}
                </span>
            </td>
            <td>
                ${item.specification ? `<span class="spec-tag">${escapeHtml(item.specification)}</span>` : '-'}
            </td>
            <td>
                <strong class="text-primary">${formatPrice(item.price)}</strong>
            </td>
            <td>${escapeHtml(item.region) || '-'}</td>
            <td>${escapeHtml(item.supplier) || '-'}</td>
            <td>
                ${getSourceBadge(item.source)}
            </td>
            <td>${escapeHtml(item.record_date) || '-'}</td>
            <td>
                <button class="btn btn-sm btn-outline-primary" onclick="showHistory(${item.product_id}, '${escapeHtml(item.product_name)}')">
                    <i class="fas fa-chart-line"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

/**
 * 获取来源标签
 */
function getSourceBadge(source) {
    if (!source) return '-';
    
    if (source.includes('生意社') || source.includes('100ppi')) {
        return `<span class="source-badge source-shengyishe">
            <i class="fas fa-chart-bar"></i>生意社
        </span>`;
    } else if (source.includes('化工网') || source.includes('chemnet')) {
        return `<span class="source-badge source-chemnet">
            <i class="fas fa-industry"></i>化工网
        </span>`;
    }
    
    return `<span class="source-badge bg-light text-dark">${escapeHtml(source)}</span>`;
}

/**
 * 渲染分页
 */
function renderPagination(pagination) {
    const container = document.getElementById('pagination');
    const { page, pages } = pagination;
    
    if (pages <= 1) {
        container.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // 上一页
    html += `<li class="page-item ${page === 1 ? 'disabled' : ''}">
        <a class="page-link" href="#" onclick="loadPrices(${page - 1}); return false;">
            <i class="fas fa-chevron-left"></i>
        </a>
    </li>`;
    
    // 页码
    const startPage = Math.max(1, page - 2);
    const endPage = Math.min(pages, page + 2);
    
    if (startPage > 1) {
        html += `<li class="page-item"><a class="page-link" href="#" onclick="loadPrices(1); return false;">1</a></li>`;
        if (startPage > 2) {
            html += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
        }
    }
    
    for (let i = startPage; i <= endPage; i++) {
        html += `<li class="page-item ${i === page ? 'active' : ''}">
            <a class="page-link" href="#" onclick="loadPrices(${i}); return false;">${i}</a>
        </li>`;
    }
    
    if (endPage < pages) {
        if (endPage < pages - 1) {
            html += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
        }
        html += `<li class="page-item"><a class="page-link" href="#" onclick="loadPrices(${pages}); return false;">${pages}</a></li>`;
    }
    
    // 下一页
    html += `<li class="page-item ${page === pages ? 'disabled' : ''}">
        <a class="page-link" href="#" onclick="loadPrices(${page + 1}); return false;">
            <i class="fas fa-chevron-right"></i>
        </a>
    </li>`;
    
    container.innerHTML = html;
}

/**
 * 更新分页信息
 */
function updatePaginationInfo(pagination) {
    const { page, limit, total } = pagination;
    const start = (page - 1) * limit + 1;
    const end = Math.min(page * limit, total);
    
    document.getElementById('paginationInfo').textContent = 
        `显示 ${total > 0 ? start : 0}-${end} 条，共 ${total} 条`;
}

/**
 * 搜索产品
 */
function searchProducts() {
    currentSearch = document.getElementById('searchInput').value.trim();
    loadPrices(1);
}

/**
 * 处理回车搜索
 */
function handleKeyPress(event) {
    if (event.key === 'Enter') {
        searchProducts();
    }
}

/**
 * 手动触发爬取
 */
async function triggerScrape() {
    const btn = document.getElementById('refreshBtn');
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>刷新中...';
    
    try {
        const response = await fetch(`${API_BASE}/scrape`, { method: 'POST' });
        const result = await response.json();
        
        if (result.success) {
            // 重新加载数据
            await loadStats();
            await loadPrices(currentPage);
            
            alert(`数据刷新成功！\n共获取 ${result.results.total} 条新数据`);
        } else {
            alert('刷新失败: ' + result.error);
        }
    } catch (error) {
        console.error('刷新数据失败:', error);
        alert('刷新数据失败，请稍后重试');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-sync-alt me-1"></i>刷新数据';
    }
}

/**
 * 显示价格历史
 */
async function showHistory(productId, productName) {
    document.getElementById('historyProductName').textContent = productName + ' - 价格走势';
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('historyModal'));
    modal.show();
    
    try {
        const response = await fetch(`${API_BASE}/products/${productId}/history?days=30`);
        const result = await response.json();
        
        if (result.success && result.data.length > 0) {
            renderPriceChart(result.data, productName);
        } else {
            // 无数据时显示空图表
            renderPriceChart([], productName);
        }
    } catch (error) {
        console.error('加载历史数据失败:', error);
        renderPriceChart([], productName);
    }
}

/**
 * 渲染价格走势图
 */
function renderPriceChart(data, productName) {
    const ctx = document.getElementById('priceChart').getContext('2d');
    
    // 销毁旧图表
    if (priceChart) {
        priceChart.destroy();
    }
    
    if (data.length === 0) {
        ctx.font = '16px sans-serif';
        ctx.fillStyle = '#94a3b8';
        ctx.textAlign = 'center';
        ctx.fillText('暂无历史数据', ctx.canvas.width / 2, ctx.canvas.height / 2);
        return;
    }
    
    // 准备数据（按日期升序排列）
    const sortedData = [...data].sort((a, b) => new Date(a.record_date) - new Date(b.record_date));
    
    const labels = sortedData.map(d => d.record_date);
    const prices = sortedData.map(d => d.price);
    
    // 创建图表
    priceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: '价格 (元/吨)',
                data: prices,
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.3,
                pointRadius: 4,
                pointBackgroundColor: '#2563eb',
                pointBorderColor: '#fff',
                pointBorderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: '#1e293b',
                    titleColor: '#fff',
                    bodyColor: '#fff',
                    padding: 12,
                    cornerRadius: 8,
                    callbacks: {
                        label: function(context) {
                            return `价格: ¥${context.parsed.y.toLocaleString()}/吨`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        maxTicksLimit: 10
                    }
                },
                y: {
                    beginAtZero: false,
                    grid: {
                        color: '#e2e8f0'
                    },
                    ticks: {
                        callback: function(value) {
                            return '¥' + value.toLocaleString();
                        }
                    }
                }
            }
        }
    });
}

/**
 * 显示/隐藏加载遮罩
 */
function showLoading(show) {
    document.getElementById('loadingOverlay').style.display = show ? 'flex' : 'none';
}

/**
 * 显示空状态
 */
function showEmptyState() {
    const tbody = document.getElementById('priceTableBody');
    tbody.innerHTML = `
        <tr>
            <td colspan="8">
                <div class="empty-state">
                    <i class="fas fa-database"></i>
                    <h5>暂无数据</h5>
                    <p>请点击右上角"刷新数据"按钮获取最新价格信息</p>
                </div>
            </td>
        </tr>
    `;
}

/**
 * 格式化价格
 */
function formatPrice(price) {
    if (!price && price !== 0) return '-';
    return '¥' + parseFloat(price).toLocaleString();
}

/**
 * 格式化日期时间
 */
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * HTML转义
 */
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
