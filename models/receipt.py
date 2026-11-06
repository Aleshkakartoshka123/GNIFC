from dataclasses import dataclass,field
from datetime import datetime

@dataclass
class Item:
    item_id: int
    price:float
    name:str
    quantity:float
    product_type:str
   

    item_sum:float = field(init=False)
    
    def __post_init__(self):
        self.item_sum = self.price * self.quantity
        


@dataclass
class Receipt:
    receipt_id:str
    user_id: int
    items:list[Item]
    organization_id:int
    legal_form:str
    organization:str
    payment_type:str
    created_at:datetime
    invoice_id:int
    invoice_type:int
    check_sum:float = field(init=False)
    
    

    def __post_init__(self):
        total = 0
        for item in self.items:
          
            total += item.item_sum
    
        self.check_sum = total 
     

