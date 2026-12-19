from tests.conftest import load_test_data


def _accounts():
    return load_test_data()["accounts"]
#============1.登录模块==============
def test_login_admin(api_url):
    """TC-01:管理员账号正确登录"""
    #获取管理员正确账号和密码
    admin=_accounts()["admin"]
    #登录
    res=api_url.login(admin["username"],admin["password"])
    data=api_url.assert_success(res)
    #断言管理员role
    assert data["data"]["role"]=="admin"
    #断言token
    assert "token" in data["data"]

def test_login_reader(api_url):
    """TC-02:普通用户登录"""
    reader=_accounts()["reader"]
    res=api_url.login(reader["username"],reader["password"])
    data=api_url.assert_success(res)
    assert data["data"]["role"]=="user"

def test_login_wrong_password(api_url):
    """TC-03:用户密码错误"""
    reader=_accounts()["reader"]
    res=api_url.login(reader["username"],"123")
    data=api_url.assert_error(res,401)
    assert "密码错误" in data["message"]

def test_login_wrong_username(api_url):
    """TC-04:用户账号错误"""
    reader=_accounts()["reader"]
    res=api_url.login("123",reader["password"])
    data=api_url.assert_error(res,401)
    assert "用户名或密码错误" in data["message"]

def test_login_none_password(api_url):
    """Tc-05:用户密码为空"""
    res=api_url.login("admin","")
    data=api_url.assert_error(res,400)
    assert "不能为空" in data["message"]

def test_login_none_username(api_url):
    """TC-06:用户账号为空"""
    res = api_url.login("", "admin123")
    data = api_url.assert_error(res,400)
    assert "不能为空" in data["message"]

#==============2.登出模块================

def test_logout(admin_client):
    """TC-07:已登录登出"""
    res=admin_client.logout()
    data=admin_client.assert_success(res)
    assert "已退出登录" in data["message"]

def test_none_login_logout(api_url):
    """TC-08:未登录登出"""
    api_url.clear_token()#清掉本地残留的token
    res=api_url.logout()
    data=api_url.assert_error(res,401)
    assert "未登录" in data["message"]

#=================3.获取用户信息模块===============

def test_none_login_get_me(api_url):
    """TC_09:未登录获取用户信息"""
    res=api_url.me()
    api_url.assert_error(res,401)

def test_login_get_me(admin_client):
    """TC-10:登录获取用户信息"""
    res=admin_client.me()
    data=admin_client.assert_success(res)
    assert data["data"]["username"]=="admin"
    assert data["data"]["role"]=="admin"