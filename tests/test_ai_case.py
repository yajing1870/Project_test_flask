"""数据来源:data/ai_case_reviewed_dada.yaml"""

import yaml
#获取ai测试数据
def _load_reviewed():
    with open("data/ai_case_reviewed_data.yaml","r",encoding="utf-8") as f:
        return yaml.safe_load(f)

#TC-1：普通用户正常登录系统
def test_reader_login(api_url):
    payload=_load_reviewed()[0]["steps"][1]["body"]
    res=api_url.login(payload["username"],payload["password"])
    data=api_url.assert_success(res)
    assert data["message"]==_load_reviewed()[0]["expected"]["message"]

#TC-2：用户名错误是登录失败
def test_reader_wrong_username(api_url):
    payload=_load_reviewed()[1]["steps"][1]["body"]
    res=api_url.login(payload["username"],payload["password"])
    data=api_url.assert_error(res,401)
    assert data["message"]==_load_reviewed()[1]["expected"]["message"]

#TC-3：用户密码错误登陆失败
def test_reader_wrong_password(api_url):
    payload=_load_reviewed()[2]["steps"][1]["body"]
    res=api_url.login(payload["username"],payload["password"])
    data=api_url.assert_error(res,401)
    assert data["message"]==_load_reviewed()[2]["expected"]["message"]

#TC-4：用户账号和密码为空时登录失败
def test_reader_empty_username_password(api_url):
    res=api_url.login("","")
    data=api_url.assert_error(res,400)
    assert data["message"]==_load_reviewed()[3]["expected"]["message"]
#TC-5：用户账号未空时登录失败
def test_reader_empty_username(api_url):
    payload=_load_reviewed()[4]["steps"][1]["body"]
    res=api_url.login("",payload["password"])
    data=api_url.assert_error(res,400)
    assert data["message"]==_load_reviewed()[4]["expected"]["message"]
#TC-6：用户密码为空时登陆失败
def test_reader_empty_password(api_url):
    payload=_load_reviewed()[5]["steps"][1]["body"]
    res=api_url.login(payload["username"],"")
    data=api_url.assert_error(res,400)
    assert data["message"]==_load_reviewed()[5]["expected"]["message"]
#TC-7：用户名带有特殊字符时登录失败
def test_reader_special_username(api_url):
    payload=_load_reviewed()[6]["steps"][1]["body"]
    res=api_url.login(payload["username"],payload["password"])
    data=api_url.assert_error(res,401)
    assert data["message"]==_load_reviewed()[6]["expected"]["message"]