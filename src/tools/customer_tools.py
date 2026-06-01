def check_order_status (order_id: str):

    status_dict = [{'order_id':123,'status':'Đang giao hàng'},{'order_id':124,'status':'Đã hủy'}]
    
    for i in status_dict:
        if str(i['order_id']) == str(order_id):
            return i['status']
    return 'Không tìm thấy đơn hàng'
    
def check_product_stock(product_name: str,size: str):
    products = [{'name':'ao thun','size':"M",'stock':10},
                {'name':'quan jean','size':"L",'stock':20},
                {'name':'ao so mi','size':"XL",'stock':0},
                {'name':'ao khoac','size':"S",'stock':15}
                ]

    for i in products:
        if i['name'] == product_name and i['size'] == size:
            return i['stock']
    return 'Không tìm thấy sản phẩm'
    

