const REPORT_PALETTE = [
    '#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f',
    '#edc949', '#af7aa1', '#ff9da7', '#9c755f', '#bab0ab',
];

let categoryChartInstance = null;
let subcategoryChartInstance = null;

function readJson(id) {
    const el = document.getElementById(id);
    return el ? JSON.parse(el.textContent) : null;
}

function initReports() {
    const categoryData = readJson('category-data');
    const monthlyExpenses = readJson('monthly-expenses-data');
    const monthlyBalance = readJson('monthly-balance-data');
    const tagData = readJson('tag-data');
    const entryTypeData = readJson('entry-type-data');
    const onlineOffline = readJson('online-offline-data');

    if (categoryData) initCategoryChart(categoryData);
    if (monthlyExpenses) {
        initSimpleBarChart('monthly-expenses-chart',
            monthlyExpenses.map((m) => m.month),
            [{ label: 'Расходы', data: monthlyExpenses.map((m) => m.total), backgroundColor: REPORT_PALETTE[0] }]);
    }
    if (monthlyBalance) initBalanceChart(monthlyBalance);
    if (tagData) {
        initSimpleBarChart('tags-chart',
            tagData.map((t) => t.name),
            [{ label: 'Сумма', data: tagData.map((t) => t.total), backgroundColor: REPORT_PALETTE[4] }]);
    }
    if (entryTypeData) {
        initSimpleBarChart('entry-type-chart',
            entryTypeData.map((e) => e.type),
            [{ label: 'Сумма', data: entryTypeData.map((e) => e.total), backgroundColor: REPORT_PALETTE[1] }]);
    }
    if (onlineOffline) {
        initPieChart('online-offline-chart', ['Онлайн', 'Офлайн'], [onlineOffline.online, onlineOffline.offline]);
    }
}

function initCategoryChart(categoryData) {
    window.__categoryData = categoryData;
    const container = document.getElementById('category-checkboxes');
    container.innerHTML = '';
    categoryData.forEach((cat, idx) => {
        container.insertAdjacentHTML('beforeend', `
            <label class="me-3">
                <input type="checkbox" class="form-check-input me-1" checked data-cat-idx="${idx}" onchange="drawCategoryChart()">
                ${cat.name}
            </label>
        `);
    });
    document.getElementById('category-drilldown').innerHTML = '';
    drawCategoryChart();

    const canvas = document.getElementById('category-chart');
    canvas.onclick = (evt) => {
        if (!categoryChartInstance) return;
        const points = categoryChartInstance.getElementsAtEventForMode(evt, 'nearest', { intersect: true }, true);
        if (points.length) {
            const category = getVisibleCategories()[points[0].index];
            showSubcategoryDrilldown(category);
        }
    };
}

function getVisibleCategories() {
    const checks = document.querySelectorAll('#category-checkboxes input[type=checkbox]');
    const visible = [];
    checks.forEach((chk) => {
        if (chk.checked) visible.push(window.__categoryData[parseInt(chk.dataset.catIdx, 10)]);
    });
    return visible;
}

function drawCategoryChart() {
    const visible = getVisibleCategories();
    const ctx = document.getElementById('category-chart');
    if (categoryChartInstance) categoryChartInstance.destroy();
    categoryChartInstance = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: visible.map((c) => c.name),
            datasets: [{ data: visible.map((c) => c.total), backgroundColor: REPORT_PALETTE }],
        },
        options: { responsive: true },
    });
}

function showSubcategoryDrilldown(category) {
    const el = document.getElementById('category-drilldown');
    if (subcategoryChartInstance) {
        subcategoryChartInstance.destroy();
        subcategoryChartInstance = null;
    }
    if (!category.subcategories || !category.subcategories.length) {
        el.innerHTML = `<p class="text-muted small">Нет данных по подкатегориям для «${category.name}».</p>`;
        return;
    }
    el.innerHTML = `<h6 class="small">Детализация: ${category.name}</h6><canvas id="subcategory-chart" height="180"></canvas>`;
    subcategoryChartInstance = new Chart(document.getElementById('subcategory-chart'), {
        type: 'pie',
        data: {
            labels: category.subcategories.map((s) => s.name),
            datasets: [{ data: category.subcategories.map((s) => s.total), backgroundColor: REPORT_PALETTE }],
        },
        options: { responsive: true },
    });
}

function initSimpleBarChart(canvasId, labels, datasets) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    new Chart(canvas, {
        type: 'bar',
        data: { labels, datasets },
        options: { responsive: true, scales: { y: { beginAtZero: true } } },
    });
}

function initPieChart(canvasId, labels, data) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    new Chart(canvas, {
        type: 'pie',
        data: { labels, datasets: [{ data, backgroundColor: REPORT_PALETTE }] },
        options: { responsive: true },
    });
}

function initBalanceChart(monthlyBalance) {
    const canvas = document.getElementById('balance-chart');
    if (canvas) {
        new Chart(canvas, {
            type: 'bar',
            data: {
                labels: monthlyBalance.map((m) => m.month),
                datasets: [
                    { label: 'Доход', data: monthlyBalance.map((m) => m.income), backgroundColor: REPORT_PALETTE[4] },
                    { label: 'Расход', data: monthlyBalance.map((m) => m.expenses), backgroundColor: REPORT_PALETTE[2] },
                ],
            },
            options: { responsive: true, scales: { y: { beginAtZero: true } } },
        });
    }
    const table = document.getElementById('balance-table');
    if (!table) return;
    let rows = '<thead><tr><th>Месяц</th><th>Доход</th><th>Расход</th><th>Баланс</th></tr></thead><tbody>';
    monthlyBalance.forEach((m) => {
        rows += `<tr><td>${m.month}</td><td>${m.income.toFixed(2)}</td><td>${m.expenses.toFixed(2)}</td><td>${m.balance.toFixed(2)}</td></tr>`;
    });
    rows += '</tbody>';
    table.innerHTML = rows;
}
