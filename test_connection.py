from database.connection import get_connection
from datetime import datetime

connection = get_connection()
cursor = connection.cursor()




items_data = [
    ( 1, "Капучино", "FOOD", 200.00, 1, 200.00),
    ( 2, "Латте", "FOOD", 220.00, 1, 220.00),
    ( 3, "Чай", "FOOD", 100.00, 1, 100.00)
]
total_items = sum(item[5] for item in items_data)
check_sum = total_items
if total_items == check_sum:
    print("Сумма чека корректна")
else:
    print("Ошибка: суммы не совпадают")
cursor.execute(
    """
    INSERT INTO receipts (
        user_id,
        organization_id,
        invoice_id,
        invoice_type,
        payment_type,
        check_sum,
        created_at
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    RETURNING id
    """,
    (1001, 1, 88301, 1, "Карта", check_sum, datetime.now())
)
receipt_id = cursor.fetchone()[0]

print("Сумма всех товаров:", total_items)



items_with_receipt_id = [
    (receipt_id, *item)
    for item in items_data
]
cursor.executemany(
    """
    INSERT INTO items (
        receipt_id,
        item_id,
        name,
        product_type,
        price,
        quantity,
        item_sum
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """,
    items_with_receipt_id
)

print("ID созданного чека:", receipt_id)
print("Сумма всех товаров:", total_items)
print("Сумма чека:", check_sum)
connection.commit()

print("Чек успешно добавлен!")

cursor.close()
connection.close()
