
import json


required_receipt_fields = [
    "Id",
    "User",
    "OrganizationId",
    "Organization",
    "LegalForm",
    "InvoiceId",
    "InvoiceType",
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



if __name__ == "__main__":

    test_receipt = {
        "Id": 1,
        "User": 1001,
        "OrganizationId": 1,
        "Organization": "Кофейня №1",
        "LegalForm": "ООО",
        "InvoiceId": 88301,
        "InvoiceType": 2,
        "PaymentType": "CARD",
        "CheckSum": 400.0,
        "CreatedAt": "2026-11-05T18:00:00",
        "Items": [
            {
                "ItemId": 1,
                "Name": "Капучино",
                "Price": 200.0,
                "Quantity": 2,
                "Sum": 400.0,
                "ProductType": "FOOD"
            }
        ]
    }

    validate_receipt(test_receipt)
