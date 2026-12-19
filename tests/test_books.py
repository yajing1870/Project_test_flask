from http.client import responses

from tests.api_client import ApiClient
from tests.conftest import base_url, admin_client

# ========== 1. 测试查询所有图书 ==========

def test_get_all_books(admin_client,clean_books):
    """TC-01：管理员查询所有图书，应该返回列表"""
    response=admin_client.get_all_book()#用管理员的身份查询所有书籍
    data=admin_client.assert_success(response)#断言是否查询成功并返回字典
    assert len(data["data"])==2#断言“data”在data中是否存在
    assert isinstance(data["data"], list)#断言data中的“data”是否是列表

def test_reader_get_all_books(reader_client,clean_books):
    """TC-02:普通用户查询图书"""
    response=reader_client.get_all_book()#用用户的身份查询所有书籍
    data=reader_client.assert_success(response)#断言并返回字典
    assert len(data["data"])==2#测试用例有2条

def test_none_get_all_books(admin_client,empty_books):
    """TC-03:数据库为空时查询图书"""
    response=admin_client.get_all_book()
    data=admin_client.assert_success(response)
    assert data["data"]==[]

def test_not_login_fet_all_books(api_url,clean_books):
    """TC-04:未登录查询图书"""
    api_url.clear_token()
    res=api_url.get_all_book()
    data=api_url.assert_error(res,401)
    assert "未登录" in data["message"]

def test_get_all_books_data_format(admin_client, clean_books):
    """TC-04：验证返回的数据格式包含所有字段"""
    response=admin_client.get_all_book()#用管理员的身份查询所有书籍
    data = response.json()#将json转化尾python的字典
    # 取第一条数据验证字段
    book = data["data"][0]
    expected_fields = ["id", "title", "author", "stock", "created_time","price"]
    for field in expected_fields:
        assert field in book, f"缺少字段: {field}"#断言这个字段在book中，若不在则返回“缺少字段: {field}”

    # 验证数据类型
    assert isinstance(book["id"], int)
    assert isinstance(book["title"], str)
    assert isinstance(book["author"], str)
    assert isinstance(book["price"], float)

# ========== 2. 测试查询单本图书 ==========

def test_get_one_book_exists(admin_client, clean_books):
    """TC-05：查询存在的图书，返回图书信息"""
    response=admin_client.get_book(1)#用管理员身份查图书
    data=admin_client.assert_success(response)#断言是否查询成功并返回信息
    assert data["data"]["id"] == 1
    assert data["data"]["title"] == "测试书1"

def test_get_one_book_not_exists(admin_client,clean_books):
    """TC-06：查询不存在的图书，返回 404"""
    response=admin_client.get_book(999)
    data=admin_client.assert_error(response,404)
    assert data["message"] == "图书不存在"

def test_get_one_book_0_id(admin_client):
    """TC-07：查询id为0，返回404"""
    response=admin_client.get_book(0)
    admin_client.assert_error(response,404)

def test_get_one_book_negative_id(admin_client):
    """TC-08：查询负数 ID，返回 404"""
    response=admin_client.get_book(-1)
    assert response.status_code==404#这里不用封装是因为这里的错误是html错误，被flask框架拦截了，无法使用json()S

# ========== 3. 测试创建图书 ==========

def test_create_book_success(admin_client, clean_books):
    """TC-09：正常创建图书"""
    payload = {
        "title": "Pytest 测试书",
        "author": "Pytest 作者",
        "price": 88.00,
        "stock": 50
    }
    response = admin_client.create_book(payload)
    data=admin_client.assert_success_post(response)
    assert data["data"]["title"] == "Pytest 测试书"
    assert data["data"]["author"] == "Pytest 作者"

def test_create_book_only_title_author(admin_client,clean_books):
    """TC-10:测只填必填字段，code为200"""
    payload={"title":"测试书名","author":"测试作者"}
    response = admin_client.create_book(payload)
    data = admin_client.assert_success_post(response)
    assert  data["data"]["price"]==0.00
    assert  data["data"]["stock"]==0

def test_create_book_missing_body(admin_client):
    """TC-11：不传 Body，返回 400"""
    response = admin_client.create_book(None)
    data = admin_client.assert_error(response, 400)
    assert "请求体必须是有效的JSON" in data["error"]

def test_create_book_missing_title(admin_client, clean_books):
    """TC-12：缺少 title，返回 400"""
    payload = {"author": "测试作者", "price": 30.00}
    response = admin_client.create_book(payload)
    data=admin_client.assert_error(response,400)
    assert "书名" in data["message"]#message里会有书名和作者不能为空的字段

def test_create_book_missing_author(admin_client,clean_books):
    """TC-13：缺少 author，返回 400"""
    payload={"title":"测试作者","price":99.00}
    response = admin_client.create_book(payload)
    data=admin_client.assert_error(response,400)
    assert "作者" in data["message"]

def test_create_book_extra(admin_client,clean_books):
    """TC-14:传额外字段，返回201"""
    payload={"title":"测试书名","author":"测试作者","stock":99,"price":99.99,"size":87}
    response = admin_client.create_book(payload)
    data=admin_client.assert_success_post(response)
    assert "size" not in data["data"]

# ========== 4. 测试更新图书 ==========

def test_update_book_success(admin_client, clean_books):
    """TC-15：正常更新图书"""
    payload = {"title": "更新后的书名", "price": 99.00}
    response = admin_client.update_book(1,payload)
    data=admin_client.assert_success(response)
    assert data["data"]["title"] == "更新后的书名"
    assert data["data"]["price"] == 99.00


def test_update_book_not_exists(admin_client):
    """TC-16：更新不存在的图书，返回 404"""
    payload = {"title": "不存在"}
    response = admin_client.update_book(999,payload)
    admin_client.assert_error(response,404)

def test_update_book_empty_json(admin_client, clean_books):
    """TC-17：传空 json，返回 400"""
    response = admin_client.update_book(1,{})
    admin_client.assert_error(response,400)

def test_empty_body_update_book(admin_client,clean_books):
    """TC_18:更新时传空body"""
    response=admin_client.update_book(1,None)
    admin_client.assert_error(response,400)

def test_only_price_update_book(admin_client,clean_books):
    """TC-19:只更新price字段"""
    payload={"price":20.00}
    response=admin_client.update_book(1,payload)
    data=admin_client.assert_success(response)
    assert data["data"]["price"]==20.00
    assert data["data"]["title"]=="测试书1"

# ========== 5. 测试删除图书 ==========

def test_delete_book_success(admin_client, clean_books):
    """TC-20：正常删除图书"""
    response =admin_client.delete_book(1)
    data=admin_client.assert_success(response)
    assert data["message"] == "删除成功"
    # 验证真的删了
    get_response =admin_client.get_book(1)
    assert get_response.status_code == 404


def test_delete_book_not_exists(admin_client):
    """TC-21：删除不存在的图书，返回 404"""
    response =admin_client.delete_book(999)
    admin_client.assert_error(response,404)

#==================6.测试权限=================

def test_reader_create_book(reader_client,clean_books):
    """TC-22:普通用户创建图书"""
    payload={
        "title":"无权限",
        "author":"123"
    }
    response=reader_client.create_book(payload)
    data=reader_client.assert_error(response,403)
    assert "无权限"  in data["message"]

def test_reader_update_book(reader_client,clean_books):
    """TC-23:普通用户更新图书"""
    payload = {
        "title": "无权限",
        "author": "123"
    }
    response=reader_client.update_book(1,payload)
    data=reader_client.assert_error(response,403)
    assert "无权限"  in data["message"]

def test_reader_delete_book(reader_client,clean_books):
    """TC-24:普通用户删除图书"""
    response=reader_client.delete_book(1)
    data = reader_client.assert_error(response, 403)
    assert "无权限" in data["message"]


'''
response.status_code和data["data"]的区别
response.status_code:Web服务器/Flask框架,请求本身是否成功
data["code"]:你自己的代码（Flask接口)，业务逻辑是否成功
客户法请求，Web服务器接受请求，进行检查：这个url存在吗？
不存在直接返回HTTP404，不会执行你的代码，所以就没必要再断言data的code了。存在才会执行你的函数，
'''