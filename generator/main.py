from models.receipt import Item,Receipt
import random
import json
from datetime import datetime
from kafka import KafkaProducer

users = [1001,1002,1003,1004,1005]

organizations = [
                {"id":1, "name":"Кофейня №1","legal_form":"OOO"},
                {"id":2, "name":"Иванов","legal_form":"ИП"}]
PaymentType = ["Наличные","Карта"]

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

producer = KafkaProducer(
    bootstrap_servers="localhost:9092"
)
    
for i in range(5):

    created__at = datetime.now()
   
    products = [
        Item (name ="Капучино",price=200.0,quantity=random.randint(1,5),product_type="FOOD",item_id=1),
        Item (name= "Латте", price=220.0,quantity=random.randint(1,5),product_type="FOOD",item_id=2),
        Item (name="Чай",price=100.0,quantity=random.randint(1,5),product_type="FOOD",item_id=3),
        Item (name="Водка",price=350.5,quantity=random.randint(1,5),product_type="ALCOHOL",item_id=4)
           
    ]
    a = random.choice(users)
    b = random.choice(organizations)
    c = random.choice(PaymentType)
    d = random.randint(1,5)
    e = random.randint(1,2)
    f = random.randint(1,2)
    selected_products = random.sample(products,3)
    
   
    receipt = Receipt(
    receipt_id=random.randint(100000, 999999999),
    user_id=a,
    items=selected_products,
    organization_id=b["id"],
    organization=b["name"],
    legal_form=b["legal_form"],
    payment_type=c,
    created_at=created__at,
    invoice_id=88301 + i,
    invoice_type=d
)
    

    print (f"{receipt.legal_form} {receipt.organization}\nID Организации: {receipt.organization_id}" )
    print(f"\n{receipt.receipt_id}")
    print(f"ID Накладной: {receipt.invoice_id}")
    print(f"Пользователь: {receipt.user_id}")
    print(f"Тип накладной: {receipt.invoice_type}")
    for item in receipt.items:
        print(f"{item.name}({item.product_type}): {item.price} руб × {item.quantity} шт = {item.item_sum} руб.")
        
        
    

    print (f"Оплата: {receipt.payment_type}")
    print ((receipt.created_at.strftime("%d.%m.%Y %H:%M:%S")))
    
    print("-" * 30)

    if e == 1:
    
        check_sum = receipt.check_sum
    else:
        check_sum = receipt.check_sum + 20 

    print("Тип чека:", "Валидный" if e == 1  else "Невалидный")
    print ("Кол-во:", "Валидный" if f == 1  else "Невалидный")
    invoice_sum = round(random.uniform(1000, 5000), 2)

    receipt_data = {
        "InvoiceSum": invoice_sum,
        "Id": receipt.receipt_id,
        "User": receipt.user_id,
        "OrganizationId": receipt.organization_id,
        "Organization": receipt.organization,
        "LegalForm": receipt.legal_form,
        "InvoiceId": receipt.invoice_id,
        "InvoiceType": receipt.invoice_type,
        "PaymentType": receipt.payment_type,
        "CheckSum": check_sum,
        "CreatedAt": receipt.created_at.isoformat(),
        
    }
    print(type(receipt.created_at))
    print(type(receipt_data["CreatedAt"])) 

    items_data=[]
    for item in receipt.items:
        if f == 1:
            quantity_1 = item.quantity 
            item_sum_1 = item.item_sum
        else:
           
            quantity_1 = 0
            item_sum_1 = item.price * quantity_1
            
        item_data = {   
                      "ItemId":item.item_id,
                      "Name":item.name,
                      "Price":item.price,
                      "Quantity":quantity_1,
                      "Sum":item_sum_1,
                      "ProductType":item.product_type}
        

        items_data.append(item_data)
    is_valid = True
    receipt_data["Items"] = items_data
    print(type(receipt_data["Items"][0]))
    print(type(receipt_data["Items"][0]["Name"]))
    print(type(receipt_data["Items"]))
    json_data = json.dumps(receipt_data, ensure_ascii=False, indent=4)
    producer.send("receipts-topic",value=json_data.encode("utf-8"))
    print(json_data)


    if all(field in receipt_data for field in required_receipt_fields):
        print("Все обязательные поля чека присутствуют")

        if isinstance(receipt_data["Id"],int):
            print("Id - int")
        else:
            print("Не верный тип данных (Id)")
            is_valid = False

        if isinstance(receipt_data["User"],int):
            print("User - int")
        else:
            print("Не верный тип данных (User)")
            is_valid = False
       

        if isinstance(receipt_data["OrganizationId"],int):
            print("OrganizationId - int")
        else:
            print("Не верный тип данных (OrganizationId)")
            is_valid = False

        if isinstance(receipt_data["InvoiceId"],int):
            print("InvoiceId - int")
            
        else:
            print("Не верный тип данных (InvoiceId)")
            is_valid = False

        if isinstance(receipt_data["LegalForm"],str):
            print("LegalForm - str")
        else:
            print("Не верный тип данных (LegalForm)")
            is_valid = False

        if isinstance(receipt_data["InvoiceType"],int):
            print("InvoiceType - int")
        else:
            print("Не верный тип данных (InvoiceType)")
            is_valid = False

        if isinstance(receipt_data["InvoiceSum"], (int, float)):
            print("InvoiceSum - число")
        else:
            print("Неверный тип данных InvoiceSum")
            is_valid = False


        if isinstance(receipt_data["PaymentType"],str):
            print("PaymentType - str")
        else:
            print("Не верный тип данных (PaymentType)")
            is_valid = False

        

        if isinstance(receipt_data["CheckSum"],(int,float)):
            print("CheckSum - число")
        else:
            print("Не верный тип данных (CheckSum)")
            is_valid = False


        if isinstance(receipt_data["CreatedAt"],str):
            print("CreatedAt - str")
        else:
            print("Не верный тип данных (CreatedAt)")
            is_valid = False

        if isinstance(receipt_data["Organization"],str):
            print("Organization - str")
        else:
            print("Не верный тип данных (Organization)")
            is_valid = False
        
    else: 
        print("Не хватает обязательных полей чека.")
        is_valid = False
    
    if "Items" in receipt_data and isinstance(receipt_data["Items"], list) and receipt_data["Items"]:
        print("Список товаров корректен\n")
        required_fields = ["ItemId", "Name", "Price", "Quantity", "Sum", "ProductType"]

        total = 0
        can_calculate_total = True

        for item in receipt_data["Items"]:

            if isinstance(item, dict):

                if all(field in item for field in required_fields):
                    print("Все обязательные поля товара присутствуют")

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

                    price_valid = isinstance(item["Price"], (int,float))
                    quantity_valid = isinstance(item["Quantity"], int)
                    sum_valid = isinstance(item["Sum"], (int,float))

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
                        if item["Price"] > 0  and item["Quantity"]>0 and item["Sum"] > 0 :
                            if item["Price"] * item["Quantity"] == item["Sum"]:
                                print("Сумма позиции корректна")
                            else:
                                print("Сумма позиции не совпадает с ценой × количеством")
                                is_valid = False

                    if sum_valid:
                        total += item["Sum"]

                else:
                    print("Не хватает обязательных полей товара")
                    is_valid = False
                    can_calculate_total = False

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
            print("Список товаров некорректен\n")
            is_valid = False       
    else:
        print("Список товаров некорректен\n")
        is_valid = False

    

   
    if is_valid:
        print("ИТОГ: ЧЕК ВАЛИДНЫЙ")
    else:
        print ("ИТОГ: ЧЕК НЕВАЛИДНЫЙ")

producer.flush()
producer.close()

    

  
        





   
