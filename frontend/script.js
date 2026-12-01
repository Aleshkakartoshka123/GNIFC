
const API_URL = "http://127.0.0.1:8000";
console.log("МОЙ SCRIPT.JS ЗАГРУЖЕН");


function showPage(pageId) {
    document.querySelectorAll(".page").forEach(page => {
        page.hidden = true;
    });

    const selectedPage = document.getElementById(pageId);
    selectedPage.hidden = false;

    if (pageId === "valid") {
        requestAnimationFrame(() => {
            loadValidityAnalytics();
        });
    }
    if (pageId === "invalid") {
    loadReceipts();
    }
}


function createTable(headers, rows) {
    if (!rows || rows.length === 0) {
        return "<p>Нет данных</p>";
    }

    let html = "<table><thead><tr>";

    headers.forEach(header => {
        html += `<th>${header}</th>`;
    });

    html += "</tr></thead><tbody>";

    rows.forEach(row => {
        html += "<tr>";

        row.forEach(value => {
            html += `<td>${value ?? ""}</td>`;
        });

        html += "</tr>";
    });

    html += "</tbody></table>";

    return html;
}


function drawBarChart(canvasId, labels, values) {
    const canvas = document.getElementById(canvasId);
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (values.length === 0) {
        ctx.fillText("Нет данных", 20, 30);
        return;
    }

    const maxValue = Math.max(...values, 1);
    const barWidth = 500 / values.length;

    values.forEach((value, index) => {
        const height = (value / maxValue) * 170;
        const x = 70 + index * barWidth;
        const y = 210 - height;

        ctx.fillStyle = "#777";
        ctx.fillRect(x, y, barWidth - 20, height);

        ctx.fillStyle = "#222";
        ctx.font = "13px Arial";
        ctx.fillText(labels[index], x, 235);
        ctx.fillText(value.toFixed(0), x, y - 5);
    });
}


function drawSalesChart(sales) {
    const canvas = document.getElementById("sales-chart");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (sales.length === 0) {
        ctx.fillText("Нет данных", 20, 30);
        return;
    }

    const currentValues = sales.map(item =>
        Number(item.current_year_revenue)
    );

    const previousValues = sales.map(item =>
        Number(item.previous_year_revenue)
    );

    const maxValue = Math.max(
        ...currentValues,
        ...previousValues,
        1
    );

    const left = 60;
    const right = 760;
    const top = 30;
    const bottom = 240;

    // Оси графика
    ctx.strokeStyle = "#999";
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(left, bottom);
    ctx.lineTo(right, bottom);
    ctx.stroke();

    function drawLine(values, color) {
        ctx.beginPath();
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;

        values.forEach((value, index) => {
            const x = left + index * (
                (right - left) / Math.max(values.length - 1, 1)
            );

            const y = bottom - (value / maxValue) * (bottom - top);

            if (index === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }
        });

        ctx.stroke();
    }

    // Текущий год
    drawLine(currentValues, "#2878c8");

    // Предыдущий год
    drawLine(previousValues, "#e08a35");

    // Подписи
    ctx.font = "12px Arial";
    ctx.fillStyle = "#2878c8";
    ctx.fillText("Текущий год", 70, 20);

    ctx.fillStyle = "#e08a35";
    ctx.fillText("Предыдущий год", 180, 20);

    ctx.fillStyle = "#222";
    ctx.fillText(sales[0].date, left, 260);
    ctx.fillText(sales[sales.length - 1].date, right - 70, 260);
}


async function loadYearComparison() {
    try {
        const startDate = document.getElementById(
            "sales-start-date"
        ).value;

        const endDate = document.getElementById(
            "sales-end-date"
        ).value;

        if (!startDate || !endDate) {
            alert("Выберите обе даты");
            return;
        }

        if (startDate > endDate) {
            alert("Начальная дата позже конечной");
            return;
        }

        const data = await getData(
            `/analytics/year-comparison?start_date=${startDate}&end_date=${endDate}`
        );

        drawSalesChart(data);

    } catch (error) {
        console.error(error);
        alert("Не удалось загрузить сравнение продаж");
    }
}




async function getData(endpoint) {
    const response = await fetch(API_URL + endpoint);

    if (!response.ok) {
        throw new Error("Ошибка получения данных: " + endpoint);
    }

    return await response.json();
}



async function loadDashboard() {
    try {
        // Получаем показатели за сегодня и вчера
        const summary = await getData("/analytics/daily-summary");

        const current = summary.current_day;
        const changes = summary.changes_percent;

        // Основные показатели
        document.getElementById("revenue").textContent =
            Number(current.revenue).toFixed(2) + " ₽";

        document.getElementById("receipt-count").textContent =
            current.receipt_count;

        document.getElementById("average-receipt").textContent =
            Number(current.average_receipt).toFixed(2) + " ₽";

        document.getElementById("customers").textContent =
            current.unique_customers;

        // Отображение изменения в процентах
        function showChange(elementId, value) {
            const element = document.getElementById(elementId);

            if (value === null) {
                element.textContent = "Нет данных за вчера";
                element.style.color = "#777";
                return;
            }

            const sign = value > 0 ? "+" : "";

            element.textContent = sign + value + "% ко вчера";

            element.style.color =
                value > 0 ? "#218838" :
                value < 0 ? "#c0392b" : "#777";
        }

        showChange("revenue-change", changes.revenue);
        showChange("receipt-count-change", changes.receipt_count);
        showChange("average-receipt-change", changes.average_receipt);
        showChange("customers-change", changes.unique_customers);


        // Данные по способам оплаты за сегодня
        const payments = await getData("/analytics/payments");

        document.getElementById("payments").innerHTML = createTable(
            ["Способ оплаты", "Выручка", "Чеков", "Доля, %"],
            payments.map(item => [
                item.payment_type,
                item.revenue,
                item.receipt_count,
                item.turnover_percent
            ])
        );

        // Данные по категориям за сегодня
        const categories = await getData("/analytics/categories");

        document.getElementById("categories").innerHTML = createTable(
            ["Категория", "Выручка", "Количество товаров"],
            categories.map(item => [
                item.category,
                item.revenue,
                item.quantity
            ])
        );

        // Графики
        drawBarChart(
            "payments-chart",
            payments.map(item => item.payment_type),
            payments.map(item => Number(item.revenue))
        );

        drawBarChart(
            "categories-chart",
            categories.map(item => item.category),
            categories.map(item => Number(item.revenue))
        );


        drawBarChart(
            "payments-chart",
            payments.map(item => item.payment_type),
            payments.map(item => Number(item.revenue))
        );

        drawBarChart(
            "categories-chart",
            categories.map(item => item.category),
            categories.map(item => Number(item.revenue))
        );

    } catch (error) {
        console.error(error);
        document.getElementById("revenue").textContent =
            "Ошибка загрузки";
    }
}


function drawMonthlyAverageChart(data) {
    const canvas = document.getElementById("monthly-average-chart");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (data.length === 0) return;

    const values = data.map(item => Number(item.average_receipt));
    const maxValue = Math.max(...values, 1);

    const left = 55;
    const bottom = 230;
    const top = 25;
    const chartWidth = 700;
    const chartHeight = bottom - top;

    // Оси
    ctx.strokeStyle = "#999";
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(left, bottom);
    ctx.lineTo(left + chartWidth, bottom);
    ctx.stroke();

    // Линия среднего чека
    ctx.beginPath();
    ctx.strokeStyle = "#2878c8";
    ctx.lineWidth = 2;

    values.forEach((value, index) => {
        const x = left + index * chartWidth / Math.max(values.length - 1, 1);
        const y = bottom - value / maxValue * chartHeight;

        if (index === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    });

    ctx.stroke();

    ctx.fillStyle = "#333";
    ctx.font = "11px Arial";
    ctx.fillText("1", left, 248);
    ctx.fillText(String(data.length), left + chartWidth - 10, 248);
}


function drawMonthlyCountChart(data) {
    const canvas = document.getElementById("monthly-count-chart");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (data.length === 0) return;

    const values = data.map(item => Number(item.receipt_count));
    const monthlyAverage = Number(data[0].monthly_average_count);
    const maxValue = Math.max(...values, monthlyAverage, 1);

    const left = 55;
    const bottom = 230;
    const top = 25;
    const chartWidth = 700;
    const chartHeight = bottom - top;
    const barWidth = chartWidth / data.length;

    // Столбцы количества чеков
    values.forEach((value, index) => {
        const height = value / maxValue * chartHeight;
        const x = left + index * barWidth;
        const y = bottom - height;

        ctx.fillStyle = "#7898bd";
        ctx.fillRect(x + 2, y, Math.max(barWidth - 4, 1), height);
    });

    // Красная линия среднего количества чеков
    const averageY = bottom - monthlyAverage / maxValue * chartHeight;

    ctx.beginPath();
    ctx.strokeStyle = "red";
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 4]);
    ctx.moveTo(left, averageY);
    ctx.lineTo(left + chartWidth, averageY);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "red";
    ctx.font = "12px Arial";
    ctx.fillText(
        "Среднее за месяц: " + monthlyAverage,
        left + 10,
        Math.max(averageY - 7, 15)
    );

    ctx.fillStyle = "#333";
    ctx.font = "11px Arial";
    ctx.fillText("1", left, 248);
    ctx.fillText(String(data.length), left + chartWidth - 10, 248);
}


async function loadMonthlyAnalytics() {
    try {
        const period = document.getElementById("monthly-period").value;

        if (!period) {
            alert("Выберите месяц");
            return;
        }

        const [year, month] = period.split("-");

        const data = await getData(
            `/analytics/monthly?year=${year}&month=${Number(month)}`
        );

        drawMonthlyAverageChart(data);
        drawMonthlyCountChart(data);

    } catch (error) {
        console.error(error);
        alert("Не удалось загрузить месячную аналитику");
    }
}


function drawValidityChart(data) {
    const canvas = document.getElementById("validity-chart");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!data || data.length === 0) {
        ctx.fillStyle = "#777";
        ctx.fillText("Нет данных для графика", 300, 140);
        return;
    }

    const left = 60;
    const right = 770;
    const top = 25;
    const bottom = 225;
    const chartHeight = bottom - top;

    // Горизонтальная сетка и подписи процентов
    ctx.font = "12px Arial";
    ctx.fillStyle = "#555";
    ctx.strokeStyle = "#e5e9f0";
    ctx.lineWidth = 1;

    [0, 25, 50, 75, 100].forEach(percent => {
        const y = bottom - percent / 100 * chartHeight;

        ctx.beginPath();
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.stroke();

        ctx.fillText(percent + "%", 15, y + 4);
    });

    // Линия графика
    ctx.beginPath();
    ctx.strokeStyle = "#2878c8";
    ctx.lineWidth = 2;

    data.forEach((item, index) => {
        const x = left + index * (
            (right - left) / Math.max(data.length - 1, 1)
        );

        const percent = Number(item.valid_percent);
        const y = bottom - percent / 100 * chartHeight;

        if (index === 0) {
            ctx.moveTo(x, y);
        } else {
            ctx.lineTo(x, y);
        }
    });

    ctx.stroke();

    // Точки на графике
    data.forEach((item, index) => {
        const x = left + index * (
            (right - left) / Math.max(data.length - 1, 1)
        );

        const y = bottom -
            Number(item.valid_percent) / 100 * chartHeight;

        ctx.beginPath();
        ctx.arc(x, y, 3, 0, Math.PI * 2);
        ctx.fillStyle = "#2878c8";
        ctx.fill();
    });

    // Подписи дат
    ctx.fillStyle = "#555";
    ctx.font = "11px Arial";
    ctx.fillText(data[0].date, left, 250);
    ctx.fillText(data[data.length - 1].date, right - 70, 250);
}





async function loadValidityAnalytics() {
    try {
        const data = await getData("/analytics/validity");

        console.log("1. Данные API:", data);
        console.log("2. Canvas:", document.getElementById("validity-chart"));

        const canvas = document.getElementById("validity-chart");

        console.log("3. Контекст Canvas:", canvas.getContext("2d"));

        const today = new Date().toISOString().slice(0, 10);
        const todayData = data.find(item => item.date === today);

        document.getElementById("valid-count-today").textContent =
            todayData ? todayData.valid_count : 0;

        document.getElementById("invalid-count-today").textContent =
            todayData ? todayData.invalid_count : 0;

        console.log("4. Запускаем отрисовку");

        drawValidityChart(data);

        console.log("5. Отрисовка завершена");

    } catch (error) {
        console.error("ОШИБКА ГРАФИКА:", error);
    }
}





async function loadReceipts() {
    try {
        // Загружаем валидные чеки
        const receipts = await getData("/receipts");

        document.getElementById("valid-receipts").innerHTML =
            createTable(
                ["Номер", "Пользователь", "Организация", "Оплата", "Сумма", "Дата"],
                receipts.map(item => [
                    item.receipt_id,
                    item.user_id,
                    item.organization,
                    item.payment_type,
                    item.check_sum,
                    item.created_at
                ])
            );

    } catch (error) {
        console.error("Ошибка загрузки валидных чеков:", error);
        document.getElementById("valid-receipts").textContent =
            "Ошибка загрузки валидных чеков";
    }

    try {
        // Загружаем невалидные чеки
        const invalidReceipts = await getData("/receipts/invalid");

        document.getElementById("invalid-receipts").innerHTML =
            createTable(
                [
                    "ID чека",
                    "Номер накладной",
                    "Организация",
                    "Сумма",
                    "Причина отклонения",
                    "Дата получения"
                ],
                invalidReceipts.map(item => {
                    const receipt = item.raw_receipt || {};

                    return [
                        item.source_receipt_id ?? item.id,
                        receipt.InvoiceId ?? "",
                        receipt.Organization ?? "",
                        receipt.CheckSum ?? "",
                        item.error_message,
                        new Date(item.received_at).toLocaleString("ru-RU")
                    ];
                })
            );

    } catch (error) {
        console.error("Ошибка загрузки невалидных чеков:", error);
        document.getElementById("invalid-receipts").textContent =
            "Ошибка загрузки невалидных чеков";
    }
}




async function loadProducts() {
    try {
        const products = await getData("/analytics/products");

        if (products.length === 0) {
            document.getElementById("products-list").textContent =
                "Нет данных";
            return;
        }

        document.getElementById("products-list").innerHTML = createTable(
            ["Товар", "Категория", "Продано", "Выручка"],
            products.map(item => [
                item.product_name,
                item.product_type,
                item.quantity_sold,
                item.revenue
            ])
        );

    } catch (error) {
        console.error(error);
        document.getElementById("products-list").textContent =
            "Ошибка загрузки товаров";
    }
}



async function checkConnection() {
    try {
        const data = await getData("/health");

        if (data.status === "OK" && data.database === "connected") {
            document.getElementById("connection-status").textContent =
                "API и база данных подключены";
        } else {
            document.getElementById("connection-status").textContent =
                "Есть проблемы с подключением";
        }

    } catch (error) {
        document.getElementById("connection-status").textContent =
            "Нет подключения к API";
    }
}



async function init() {
    const today = new Date();
    const start = new Date(today.getFullYear(), 0, 1);

    document.getElementById("sales-start-date").value =
        start.toISOString().slice(0, 10);

    document.getElementById("sales-end-date").value =
        today.toISOString().slice(0, 10);

    document.getElementById("monthly-period").value =
    today.toISOString().slice(0, 7);

    await Promise.all([
    loadDashboard(),
    loadReceipts(),
    loadProducts(),
    checkConnection(),
    loadYearComparison(),
    loadMonthlyAnalytics(),
    loadValidityAnalytics()
]);
}

setInterval(() => {
    const validPage = document.getElementById("valid-page");

    if (validPage && !validPage.hidden && validPage.style.display !== "none") {
        loadValidityAnalytics();
    }
}, 10000);

init();
