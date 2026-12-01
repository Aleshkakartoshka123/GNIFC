from fastapi.middleware.cors import CORSMiddleware
import logging
import time
from datetime import date, timedelta
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from database.connection import get_connection


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="KKT Analytics API",
    description="REST API аналитической системы обработки данных ККТ",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()

    logger.info(
        "Запрос: %s %s",
        request.method,
        request.url.path
    )

    try:
        response = await call_next(request)
        elapsed_time = time.time() - start_time

        logger.info(
            "Ответ: %s, время обработки: %.3f сек.",
            response.status_code,
            elapsed_time
        )

        return response

    except Exception:
        logger.exception("Ошибка при обработке HTTP-запроса")
        raise



@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Непредвиденная ошибка")

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "Внутренняя ошибка сервера"
        }
    )



@app.get("/")
def home():
    return {
        "message": "KKT Analytics API работает"
    }



@app.get("/health")
def health():
    try:
        connection = get_connection()
        connection.close()

        return {
            "status": "OK",
            "database": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Нет подключения к PostgreSQL"
        )



@app.get("/analytics/sales")
def get_sales_statistics():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                batch_id,
                total_revenue,
                receipt_count,
                average_receipt,
                unique_customers,
                processed_at
            FROM sales_statistics
            ORDER BY batch_id DESC
        """)

        rows = cursor.fetchall()

        return [
            {
                "batch_id": row[0],
                "total_revenue": float(row[1]),
                "receipt_count": row[2],
                "average_receipt": float(row[3]) if row[3] is not None else None,
                "unique_customers": row[4],
                "processed_at": row[5].isoformat() if row[5] else None
            }
            for row in rows
        ]

    finally:
        connection.close()




@app.get("/analytics/organizations")
def get_organization_statistics():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                o.id,
                o.name,
                o.legal_form,
                COALESCE(SUM(r.check_sum), 0) AS total_revenue,
                COUNT(r.id) AS receipt_count,
                COALESCE(AVG(r.check_sum), 0) AS average_receipt
            FROM organizations o
            LEFT JOIN receipts r
                ON r.organization_id = o.id
            GROUP BY o.id, o.name, o.legal_form
            ORDER BY total_revenue DESC
        """)

        rows = cursor.fetchall()

        return [
            {
                "organization_id": row[0],
                "organization": row[1],
                "legal_form": row[2],
                "total_revenue": float(row[3]),
                "receipt_count": row[4],
                "average_receipt": float(row[5])
            }
            for row in rows
        ]

    finally:
        connection.close()




@app.get("/analytics/categories")
def get_category_statistics():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                i.product_type,
                SUM(i.item_sum) AS revenue,
                SUM(i.quantity) AS quantity
            FROM items i
            GROUP BY i.product_type
            ORDER BY revenue DESC
        """)

        rows = cursor.fetchall()

        return [
            {
                "category": row[0],
                "revenue": float(row[1]),
                "quantity": row[2]
            }
            for row in rows
        ]

    finally:
        connection.close()



@app.get("/analytics/payments")
def get_payment_statistics(report_date: date = None):
    if report_date is None:
        report_date = date.today()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                payment_type,
                SUM(check_sum) AS revenue,
                COUNT(*) AS receipt_count,
                ROUND(
                    SUM(check_sum) * 100.0 /
                    NULLIF(
                        (SELECT SUM(check_sum)
                         FROM receipts
                         WHERE created_at::date = %s),
                        0
                    ),
                    2
                ) AS turnover_percent
            FROM receipts
            WHERE created_at::date = %s
            GROUP BY payment_type
            ORDER BY revenue DESC
        """, (report_date, report_date))

        rows = cursor.fetchall()

        return [
            {
                "payment_type": row[0],
                "revenue": float(row[1]),
                "receipt_count": row[2],
                "turnover_percent": float(row[3]) if row[3] is not None else 0
            }
            for row in rows
        ]

    finally:
        connection.close()



@app.get("/analytics/products")
def get_product_statistics():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                i.item_id,
                i.name,
                i.product_type,
                SUM(i.quantity) AS quantity_sold,
                SUM(i.item_sum) AS revenue
            FROM items i
            GROUP BY i.item_id, i.name, i.product_type
            ORDER BY revenue DESC
        """)

        rows = cursor.fetchall()

        return [
            {
                "item_id": row[0],
                "product_name": row[1],
                "product_type": row[2],
                "quantity_sold": row[3],
                "revenue": float(row[4])
            }
            for row in rows
        ]

    finally:
        connection.close()


@app.get("/analytics/daily-summary")
def get_daily_summary(report_date: date = None):
    if report_date is None:
        report_date = date.today()

    previous_date = report_date - timedelta(days=1)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                created_at::date AS report_date,
                COALESCE(SUM(check_sum), 0),
                COUNT(*),
                COALESCE(AVG(check_sum), 0),
                COUNT(DISTINCT user_id)
            FROM receipts
            WHERE created_at::date IN (%s, %s)
            GROUP BY created_at::date
        """, (report_date, previous_date))

        rows = cursor.fetchall()

        statistics = {
            report_date: {
                "revenue": 0,
                "receipt_count": 0,
                "average_receipt": 0,
                "unique_customers": 0
            },
            previous_date: {
                "revenue": 0,
                "receipt_count": 0,
                "average_receipt": 0,
                "unique_customers": 0
            }
        }

        for row in rows:
            statistics[row[0]] = {
                "revenue": float(row[1]),
                "receipt_count": row[2],
                "average_receipt": float(row[3]),
                "unique_customers": row[4]
            }

        current = statistics[report_date]
        previous = statistics[previous_date]

        changes = {}

        for key in current:
            old_value = previous[key]
            new_value = current[key]

            changes[key] = (
                round((new_value - old_value) / old_value * 100, 2)
                if old_value != 0 else None
            )

        return {
            "date": report_date.isoformat(),
            "current_day": current,
            "previous_day": previous,
            "changes_percent": changes
        }

    finally:
        connection.close()



@app.get("/analytics/year-comparison")
def get_year_comparison(
    start_date: date = None,
    end_date: date = None
):
    today = date.today()

    if start_date is None and end_date is None:
        start_date = date(today.year, 1, 1)
        end_date = today

    elif start_date is None or end_date is None:
        raise HTTPException(
            status_code=400,
            detail="Нужно указать обе даты: start_date и end_date"
        )

    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Начальная дата не может быть позже конечной"
        )

    if (end_date - start_date).days > 365:
        raise HTTPException(
            status_code=400,
            detail="Период не должен превышать 366 дней"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            WITH dates AS (
                SELECT generate_series(
                    %s::date,
                    %s::date,
                    INTERVAL '1 day'
                )::date AS report_date
            ),
            current_sales AS (
                SELECT
                    created_at::date AS report_date,
                    SUM(check_sum) AS revenue
                FROM receipts
                WHERE created_at >= %s
                  AND created_at < %s + INTERVAL '1 day'
                GROUP BY created_at::date
            ),
            previous_sales AS (
                SELECT
                    created_at::date AS report_date,
                    SUM(check_sum) AS revenue
                FROM receipts
                WHERE created_at >= %s - INTERVAL '1 year'
                  AND created_at < %s + INTERVAL '1 day' - INTERVAL '1 year'
                GROUP BY created_at::date
            )
            SELECT
                dates.report_date,
                COALESCE(current_sales.revenue, 0),
                COALESCE(previous_sales.revenue, 0)
            FROM dates
            LEFT JOIN current_sales
                ON current_sales.report_date = dates.report_date
            LEFT JOIN previous_sales
                ON previous_sales.report_date =
                   (dates.report_date - INTERVAL '1 year')::date
            ORDER BY dates.report_date
        """, (
            start_date,
            end_date,
            start_date,
            end_date,
            start_date,
            end_date
        ))

        rows = cursor.fetchall()

        return [
            {
                "date": row[0].isoformat(),
                "current_year_revenue": float(row[1]),
                "previous_year_revenue": float(row[2])
            }
            for row in rows
        ]

    finally:
        connection.close()


@app.get("/analytics/monthly")
def get_monthly_analytics(year: int = None, month: int = None):
    today = date.today()

    if year is None:
        year = today.year

    if month is None:
        month = today.month

    try:
        start_date = date(year, month, 1)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Некорректный год или месяц"
        )

    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            WITH dates AS (
                SELECT generate_series(
                    %s::date,
                    (%s::date - INTERVAL '1 day')::date,
                    INTERVAL '1 day'
                )::date AS report_date
            ),
            daily AS (
                SELECT
                    created_at::date AS report_date,
                    AVG(check_sum) AS average_receipt,
                    COUNT(*) AS receipt_count
                FROM receipts
                WHERE created_at >= %s
                  AND created_at < %s
                GROUP BY created_at::date
            ),
            monthly_average AS (
                SELECT
                    AVG(COALESCE(daily.receipt_count, 0))
                    AS average_count
                FROM dates
                LEFT JOIN daily
                    ON dates.report_date = daily.report_date
            )
            SELECT
                dates.report_date,
                COALESCE(daily.average_receipt, 0),
                COALESCE(daily.receipt_count, 0),
                monthly_average.average_count
            FROM dates
            LEFT JOIN daily
                ON dates.report_date = daily.report_date
            CROSS JOIN monthly_average
            ORDER BY dates.report_date
        """, (
            start_date,
            next_month,
            start_date,
            next_month
        ))

        rows = cursor.fetchall()

        return [
            {
                "date": row[0].isoformat(),
                "average_receipt": round(float(row[1]), 2),
                "receipt_count": row[2],
                "monthly_average_count": round(float(row[3]), 2)
            }
            for row in rows
        ]

    finally:
        connection.close()


@app.get("/users")
def get_users():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM users ORDER BY id")

        return [
            {"user_id": row[0]}
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()



@app.get("/organizations")
def get_organizations():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, name, legal_form
            FROM organizations
            ORDER BY id
        """)

        return [
            {
                "organization_id": row[0],
                "name": row[1],
                "legal_form": row[2]
            }
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()



@app.get("/invoices")
def get_invoices():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT DISTINCT invoice_id, invoice_type
            FROM receipts
            ORDER BY invoice_id
        """)

        return [
            {
                "invoice_id": row[0],
                "invoice_type": row[1]
            }
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()



@app.get("/receipts")
def get_receipts():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.id,
                r.user_id,
                r.organization_id,
                o.name,
                o.legal_form,
                r.invoice_id,
                r.invoice_type,
                r.payment_type,
                r.check_sum,
                r.created_at
            FROM receipts r
            JOIN organizations o ON o.id = r.organization_id
            ORDER BY r.id DESC
        """)

        receipts = cursor.fetchall()
        result = []

        for receipt in receipts:
            cursor.execute("""
                SELECT
                    item_id,
                    name,
                    product_type,
                    price,
                    quantity,
                    item_sum
                FROM items
                WHERE receipt_id = %s
            """, (receipt[0],))

            items = cursor.fetchall()

            result.append({
                "receipt_id": receipt[0],
                "user_id": receipt[1],
                "organization_id": receipt[2],
                "organization": receipt[3],
                "legal_form": receipt[4],
                "invoice_id": receipt[5],
                "invoice_type": receipt[6],
                "payment_type": receipt[7],
                "check_sum": float(receipt[8]),
                "created_at": receipt[9].isoformat(),
                "items": [
                    {
                        "item_id": item[0],
                        "name": item[1],
                        "product_type": item[2],
                        "price": float(item[3]),
                        "quantity": item[4],
                        "sum": float(item[5])
                    }
                    for item in items
                ]
            })

        return result

    finally:
        connection.close()


@app.get("/receipts/invalid")
def get_invalid_receipts():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                source_receipt_id,
                raw_receipt,
                error_message,
                received_at
            FROM invalid_receipts
            ORDER BY received_at DESC
        """)

        rows = cursor.fetchall()

        return [
            {
                "id": row[0],
                "source_receipt_id": row[1],
                "raw_receipt": row[2],
                "error_message": row[3],
                "received_at": row[4].isoformat()
            }
            for row in rows
        ]

    finally:
        connection.close()


@app.get("/analytics/validity")
def get_receipt_validity():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            WITH dates AS (
                SELECT generate_series(
                    CURRENT_DATE - INTERVAL '59 days',
                    CURRENT_DATE,
                    INTERVAL '1 day'
                )::date AS report_date
            ),
            valid_data AS (
                SELECT
                    created_at::date AS report_date,
                    COUNT(*) AS valid_count
                FROM receipts
                WHERE created_at >= CURRENT_DATE - INTERVAL '59 days'
                GROUP BY created_at::date
            ),
            invalid_data AS (
                SELECT
                    received_at::date AS report_date,
                    COUNT(*) AS invalid_count
                FROM invalid_receipts
                WHERE received_at >= CURRENT_DATE - INTERVAL '59 days'
                GROUP BY received_at::date
            )
            SELECT
                dates.report_date,
                COALESCE(valid_data.valid_count, 0),
                COALESCE(invalid_data.invalid_count, 0)
            FROM dates
            LEFT JOIN valid_data
                ON dates.report_date = valid_data.report_date
            LEFT JOIN invalid_data
                ON dates.report_date = invalid_data.report_date
            ORDER BY dates.report_date
        """)

        rows = cursor.fetchall()

        result = []

        for row in rows:
            valid_count = row[1]
            invalid_count = row[2]
            total_count = valid_count + invalid_count

            valid_percent = (
                valid_count / total_count * 100
                if total_count > 0 else 0
            )

            result.append({
                "date": row[0].isoformat(),
                "valid_count": valid_count,
                "invalid_count": invalid_count,
                "valid_percent": round(valid_percent, 2)
            })

        return result

    finally:
        connection.close()



@app.get("/receipts/{receipt_id}")
def get_receipt(receipt_id: int):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.id,
                r.user_id,
                r.organization_id,
                r.invoice_id,
                r.invoice_type,
                r.payment_type,
                r.check_sum,
                r.created_at,
                i.item_id,
                i.name,
                i.product_type,
                i.price,
                i.quantity,
                i.item_sum
            FROM receipts r
            LEFT JOIN items i ON i.receipt_id = r.id
            WHERE r.id = %s
            ORDER BY i.id
        """, (receipt_id,))

        rows = cursor.fetchall()

        if not rows:
            raise HTTPException(
                status_code=404,
                detail="Чек не найден"
            )

        receipt = {
            "receipt_id": rows[0][0],
            "user_id": rows[0][1],
            "organization_id": rows[0][2],
            "invoice_id": rows[0][3],
            "invoice_type": rows[0][4],
            "payment_type": rows[0][5],
            "check_sum": float(rows[0][6]),
            "created_at": rows[0][7].isoformat(),
            "items": []
        }

        for row in rows:
            if row[8] is not None:
                receipt["items"].append({
                    "item_id": row[8],
                    "name": row[9],
                    "product_type": row[10],
                    "price": float(row[11]),
                    "quantity": row[12],
                    "item_sum": float(row[13])
                })

        return receipt

    finally:
        connection.close()
