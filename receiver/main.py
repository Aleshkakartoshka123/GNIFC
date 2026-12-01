import json
from kafka import KafkaConsumer
from database.connection import get_connection
from datetime import datetime
import io
from contextlib import redirect_stdout

required_receipt_fields = [
    "Id",
    "User",
    "OrganizationId",
    "Organization",
    "LegalForm",
    "InvoiceId",
    "InvoiceType",
    "InvoiceSum",
    "PaymentType",
    "CheckSum",
    "CreatedAt",
    "Items"
]


required_item_fields = [
    "ItemId",
    "Name",
    "Price",
    "Quantity",
    "Sum",
    "ProductType"
]


consumer = KafkaConsumer(
    "receipts-topic",
    bootstrap_servers="localhost:9092",
    group_id="receipt-validator",
    auto_offset_reset="earliest",
    value_deserializer=lambda m: json.loads(m.decode("utf-8"))
)

def validate_receipt(receipt_data):

    is_valid = True

    
    if not isinstance(receipt_data, dict):
        print("Чек не является словарем")
        return False

  
    if all(field in receipt_data for field in required_receipt_fields):
        print("Все обязательные поля чека присутствуют")
    else:
        print("Не хватает обязательных полей чека.")
        return False

  
    if isinstance(receipt_data["Id"], int):
        print("Id - int")
    else:
        print("Неверный тип данных Id")
        is_valid = False

    if isinstance(receipt_data["User"], int):
        print("User - int")
    else:
        print("Неверный тип данных User")
        is_valid = False

    if isinstance(receipt_data["OrganizationId"], int):
        print("OrganizationId - int")
    else:
        print("Неверный тип данных OrganizationId")
        is_valid = False

    if isinstance(receipt_data["InvoiceId"], int):
        print("InvoiceId - int")
    else:
        print("Неверный тип данных InvoiceId")
        is_valid = False

    if isinstance(receipt_data["LegalForm"], str):
        print("LegalForm - str")
    else:
        print("Неверный тип данных LegalForm")
        is_valid = False

    if isinstance(receipt_data["InvoiceType"], int):
        print("InvoiceType - int")
    else:
        print("Неверный тип данных InvoiceType")
        is_valid = False

    if isinstance(receipt_data["InvoiceSum"], (int, float)):
        print("InvoiceSum - число")
    else:
        print("Неверный тип данных InvoiceSum")
        is_valid = False

    if isinstance(receipt_data["PaymentType"], str):
        print("PaymentType - str")
    else:
        print("Неверный тип данных PaymentType")
        is_valid = False

    if isinstance(receipt_data["CheckSum"], (int, float)):
        print("CheckSum - число")
    else:
        print("Неверный тип данных CheckSum")
        is_valid = False

    if isinstance(receipt_data["CreatedAt"], str):
        print("CreatedAt - str")
    else:
        print("Неверный тип данных CreatedAt")
        is_valid = False

    if isinstance(receipt_data["Organization"], str):
        print("Organization - str")
    else:
        print("Неверный тип данных Organization")
        is_valid = False

   
    if (
        "Items" in receipt_data
        and isinstance(receipt_data["Items"], list)
        and receipt_data["Items"]
    ):
        print("Список товаров корректен")
    else:
        print("Список товаров некорректен")
        return False

    total = 0
    can_calculate_total = True


    for item in receipt_data["Items"]:

        if isinstance(item, dict):

            if all(field in item for field in required_item_fields):
                print("Все обязательные поля товара присутствуют")
            else:
                print("Не хватает обязательных полей товара")
                is_valid = False
                can_calculate_total = False
                continue

            if isinstance(item["ItemId"], int):
                print("ItemId - int")
            else:
                print("Неверный тип данных ItemId")
                is_valid = False

            if isinstance(item["Name"], str):
                print("Name - str")
            else:
                print("Неверный тип данных Name")
                is_valid = False

            if isinstance(item["ProductType"], str):
                print("ProductType - str")
            else:
                print("Неверный тип данных ProductType")
                is_valid = False

            price_valid = isinstance(item["Price"], (int, float))
            quantity_valid = isinstance(item["Quantity"], int)
            sum_valid = isinstance(item["Sum"], (int, float))

            if price_valid:
                if item["Price"] > 0:
                    print("Price > 0")
                else:
                    print("Price должен быть больше 0")
                    is_valid = False
            else:
                print("Неверный тип данных Price")
                is_valid = False

            if quantity_valid:
                if item["Quantity"] > 0:
                    print("Quantity > 0")
                else:
                    print("Quantity должен быть больше 0")
                    is_valid = False
            else:
                print("Неверный тип данных Quantity")
                is_valid = False

            if sum_valid:
                if item["Sum"] > 0:
                    print("Sum > 0")
                else:
                    print("Sum должен быть больше 0")
                    is_valid = False
            else:
                print("Неверный тип данных Sum")
                is_valid = False
                can_calculate_total = False

            if price_valid and quantity_valid and sum_valid:
                if (
                    item["Price"] > 0
                    and item["Quantity"] > 0
                    and item["Sum"] > 0
                ):
                    if item["Price"] * item["Quantity"] == item["Sum"]:
                        print("Сумма позиции корректна")
                    else:
                        print("Сумма позиции не совпадает с ценой × количеством")
                        is_valid = False

            if sum_valid:
                total += item["Sum"]

        else:
            print("Товар не является словарем")
            is_valid = False
            can_calculate_total = False
    
    if can_calculate_total:

        if isinstance(receipt_data["CheckSum"], (int, float)):

            if total == receipt_data["CheckSum"]:
                print("Суммы совпадают")
            else:
                print("Суммы не совпадают")
                is_valid = False

        else:
            print("Неверный тип данных CheckSum")
            is_valid = False

    else:
        print("Невозможно проверить общую сумму")
        is_valid = False

    if is_valid:
        print("ИТОГ: ЧЕК ВАЛИДНЫЙ")
    else:
        print("ИТОГ: ЧЕК НЕВАЛИДНЫЙ")

    return is_valid


def save_receipt(receipt_data):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO receipts (
                source_receipt_id,
                user_id,
                organization_id,
                invoice_id,
                invoice_type,
                invoice_sum,
                payment_type,
                check_sum,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_receipt_id) DO NOTHING
            RETURNING id
            """,
            (
                receipt_data["Id"],
                receipt_data["User"],
                receipt_data["OrganizationId"],
                receipt_data["InvoiceId"],
                receipt_data["InvoiceType"],
                receipt_data["InvoiceSum"],
                receipt_data["PaymentType"],
                receipt_data["CheckSum"],
                datetime.fromisoformat(receipt_data["CreatedAt"]),
            )
        )

        result = cursor.fetchone()

        if result is None:
            print(
                f"Чек с Id={receipt_data['Id']} уже существует. "
                "Повторная запись пропущена."
            )
            connection.commit()
            return

        receipt_id = result[0]
        print("InvoiceSum получен для сохранения:", receipt_data["InvoiceSum"])

        items_data = []

        for item in receipt_data["Items"]:
            items_data.append((
                receipt_id,
                item["ItemId"],
                item["Name"],
                item["ProductType"],
                item["Price"],
                item["Quantity"],
                item["Sum"]
            ))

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
            items_data
        )
        print("Сохраняем InvoiceSum в PostgreSQL:", receipt_data["InvoiceSum"])
        connection.commit()
        print(f"Чек {receipt_id} и товары сохранены")

    except Exception as error:
        connection.rollback()
        print("Ошибка при сохранении чека:", error)

    finally:
        cursor.close()
        connection.close()


def save_invalid_receipt(receipt_data, error_message):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        source_id = None

        if isinstance(receipt_data, dict):
            value = receipt_data.get("Id")

            if isinstance(value, int) and not isinstance(value, bool):
                source_id = value

        cursor.execute(
            """
            INSERT INTO invalid_receipts (
                source_receipt_id,
                raw_receipt,
                error_message
            )
            VALUES (%s, %s::jsonb, %s)
            ON CONFLICT DO NOTHING
            """,
            (
                source_id,
                json.dumps(receipt_data, ensure_ascii=False),
                error_message
            )
        )

        connection.commit()
        print("Невалидный чек сохранён в PostgreSQL")

    except Exception as error:
        connection.rollback()
        print("Ошибка сохранения невалидного чека:", error)

    finally:
        cursor.close()
        connection.close()
if __name__ == "__main__":
    for message in consumer:
        receipt_data = message.value

        print("\nПолучен новый чек из Kafka")

        validation_output = io.StringIO()

        with redirect_stdout(validation_output):
            is_valid = validate_receipt(receipt_data)

        validation_log = validation_output.getvalue()

        print(validation_log, end="")

        if is_valid:
            save_receipt(receipt_data)

        else:
            error_rules = {
                "Неверный": "Неверный тип данных",
                "Не хватает": "Не хватает обязательных полей",
                "должен быть": "Значение должно быть больше 0",
                "не совпадает": "Сумма товарной позиции не совпадает с ценой × количеством",
                "не совпадают": "Общая сумма товаров не совпадает с суммой чека",
                "некорректен": "Некорректные данные",
                "не является": "Некорректный тип объекта",
                "Невозможно": "Невозможно проверить общую сумму"
            }

            errors = []

            for line in validation_log.splitlines():
                for keyword, message in error_rules.items():
                    if keyword in line:
                        if message not in errors:
                            errors.append(message)

            if errors:
                error_message = "; ".join(errors)
            else:
                error_message = "Чек не прошёл проверку"

            save_invalid_receipt(receipt_data, error_message)

            print("Чек отклонён и записан в реестр ошибок")
    for message in consumer:
        receipt_data = message.value

        print("\nПолучен новый чек из Kafka")

        validation_output = io.StringIO()

        with redirect_stdout(validation_output):
            is_valid = validate_receipt(receipt_data)

        validation_log = validation_output.getvalue()

        print(validation_log, end="")

        if is_valid:
            save_receipt(receipt_data)

        else:
            error_keywords = [
                "Неверный",
                "Не хватает",
                "должен быть",
                "не совпадает",
                "некорректен",
                "не является",
                "Невозможно"
            ]

            errors = [
                line
                for line in validation_log.splitlines()
                if any(word in line for word in error_keywords)
            ]

            error_message = "\n".join(errors)

            if not error_message:
                error_message = "Чек не прошёл проверку"

            save_invalid_receipt(receipt_data, error_message)

            print("Чек отклонён и записан в реестр ошибок")