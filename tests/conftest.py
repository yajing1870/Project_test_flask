import pytest
import os
import pymysql
import yaml
from dotenv import load_dotenv


from tests.api_client import ApiClient
#加载文件
load_dotenv()
#打开文件
def load_test_data():
    with open("data/test_data.yaml","r",encoding="UTF-8")as f:
        return yaml.safe_load(f)
#从文件中获取到url
base_url=load_test_data()["api"]["BASE_URL"]

@pytest.fixture(scope="session")
def api_url():
    #公用同一个url，用完后关闭
    client=ApiClient(base_url)
    yield client
    client.close()
"""
测试开始
  ↓
执行到 client = ApiClient(base_url) （建立连接）
  ↓
遇到 yield client：把 client 交给测试用例，暂停
  ↓
跑测试用例 （一直用这个 client）
  ↓
测试用例结束
  ↓
回来继续执行 client.close() （清理连接）"""


#获取数据库配置给测试环境用，单独拎出来可以做到代码复用和环境隔离
def _db_config():
    return{
        'host': os.getenv('DB_HOST', '127.0.0.1'),
        'port': int(os.getenv('DB_PORT', 3306)),
        'user': os.getenv('DB_USER', 'root'),
        'password': os.getenv('DB_PASSWORD', ''),
        'charset': 'utf8mb4',
        'db': os.getenv('DB_NAME', 'book_db')
    }


#每个用例使用客户端登陆管理员
@pytest.fixture(scope="function")
def admin_client():
    accounts=load_test_data()["accounts"]#获取用户数据
    admin=accounts["admin"]#获取管理员数据
    client=ApiClient(base_url)#建立连接
    res=client.login(admin['username'],admin["password"])#用用户名和密码登录，生成token
    # 断言是否登陆成功，虽然登陆用的post但登陆并不创建资源而是验证身份所以登录接口返回的是200
    data=client.assert_success(res)#得到token
    client.set_token(data["data"]["token"])#把得到的token放到客户端上的headers上
    yield client
    client.close()
"""
① client.login(...) 
   → 发送 POST /api/login
   → 服务器验证密码，生成 token，存入服务器 TOKENS，返回 token
   → 但此时 client 的 headers 里【没有】 token

② data = client.assert_success(res)
   → 提取出 token 字符串

③ client.set_token(data["data"]["token"])
   → client 的 headers 里【加上了】 Authorization: Bearer xxx

④ client.get("/api/books")
   → 发送 GET，自动带上 Authorization 头
   → 服务器验证 token 通过，返回图书列表 ✅
"""


#普通用户客户端
@pytest.fixture(scope="function")
def reader_client():
    accounts=load_test_data()["accounts"]#获取用户数据
    reader=accounts["reader"]#获取普通用户数据
    client=ApiClient(base_url)#建立连接
    res=client.login(reader["username"],reader["password"])#登陆并返回json内容
    data=client.assert_success(res)#断言是否登录成功并返回json内容获取到token
    client.set_token(data["data"]["token"])#将token存入客户端
    yield client
    client.close()


#每个测试函数执行前，清空数据并插入干净的测试数据
@pytest.fixture(scope="function")
def clean_books():
    #yaml是测试数据，而数据库是被测系统存放数据的地方，不冲突
    data=load_test_data()["test_book"]#获取测试数据

    # 连接数据库。
    conn=pymysql.connect(**_db_config())
    cursor = conn.cursor()#建立游标

    # 清空表
    cursor.execute("DELETE FROM books")
    # 重置自增 ID
    cursor.execute("ALTER TABLE books AUTO_INCREMENT = 1")
    # 插入yaml两条测试数据
    for book in data:
        cursor.execute(
            "insert into books (title,author,stock,price) values (%s,%s,%s,%s)",
            (book["title"],book["author"],book["stock"],book["price"])
        )

    conn.commit()#执行insert/delete/update后，必须commit（）
    cursor.close()#先关游标
    conn.close()#再关连接

@pytest.fixture(scope="function")
def empty_books():
    #连接数据库
    conn=pymysql.connect(**_db_config())
    #建立游标
    cursor=conn.cursor()
    #执行删除数据库语句
    cursor.execute("truncate table books")
    #提交数据
    conn.commit()
    #关闭游标
    cursor.close()
    #关闭连接
    conn.close()


import logging

logging.basicConfig(
    level=logging.INFO,                          # 日志级别
    format="%(asctime)s [%(levelname)s] %(message)s",  # 格式
    datefmt="%Y-%m-%d %H:%M:%S"                  # 时间格式
)

#出过的问题：测试把原来数据全删了。
# 有三种办法：
# 1.设置测试数据库，book_db_test,在.env里配置测试数据库DB_NAME=book_db_test
#2.使用回滚，每个测试后自动恢复，不提交，把conn.commit改成yield    conn.rollback()
#3.提前备份

