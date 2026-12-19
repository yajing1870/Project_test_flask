from playwright.sync_api import sync_playwright, expect
import pytest
import yaml

from tests.conftest import reader_client


#获取信息
def _account():
    with open('data/test_data.yaml','r',encoding="utf-8") as f:
        return yaml.safe_load(f)["accounts"]
def _baseurl():
    with open('data/test_data.yaml','r',encoding="utf-8") as f:
        return yaml.safe_load(f)['api']["BASE_URL"]

#打开浏览器，新建页面
@pytest.fixture(scope="function")
def browser_page():
    with sync_playwright() as p:#启动playwright，用完后自动关闭
        browser=p.chromium.launch(headless=True)#启动无头Chromium浏览器
        page=browser.new_page()#新建页面
        yield page
        browser.close()#结束后关闭浏览器


"""UI-01：管理员登录成功并进入图书页"""
def test_login_admin_success(browser_page):
#step1:获取新页面
    page=browser_page
#step2：打开指定url
    page.goto(_baseurl()+"/")
#step3：获取账号密码的信息，并填入，点击
    admin=_account()["admin"]
    page.fill('#username',admin["username"])
    page.fill("#password",admin["password"])
    page.click('#loginBtn')
#step4：等待url变化
    page.wait_for_url('**/books-page')
#step5：断言
    expect(page).to_have_title("图书管理") #断言页面是否跳转
    expect(page.locator("h1")).to_contain_text("图书列表")#断言图书列表是否在本页中
    expect(page.locator('#who')).to_contain_text(admin["username"])#断言管理员的用户名是否出现在页面上

"""UI-02:读者登陆成功并进入图书页"""
def test_login_reader_success(browser_page):
#step1:获取新页面
    page=browser_page
#step2：打开指定url
    page.goto(_baseurl()+"/")
#step3：获取账号密码的信息，并填入，点击
    reader=_account()["reader"]
    page.fill('#username',reader["username"])
    page.fill("#password",reader["password"])
    page.click("#loginBtn")
#step4：等待url变化
    page.wait_for_url('**/books-page')
#step5：断言
    expect(page).to_have_title("图书管理")
    expect(page.locator('h1')).to_contain_text("图书列表")
    expect(page.locator('#who')).to_contain_text(reader["username"])

"""UI-03：错误密码显示失败提示"""
def test_login_fail(browser_page):
#step1:获取新页面
    page=browser_page
#step2：打开指定url
    page.goto(_baseurl()+'/')
#step3：将错误账号密码的信息填入，并点击
    page.fill("#username","admin")
    page.fill("#password","123")
    page.click('#loginBtn')
#step4：等待元素变化
    page.wait_for_selector("#msg.error")
#step5：断言
    expect(page.locator('#msg')).to_contain_text("用户名或密码错误")

"""UI-04：管理员可见新增图书区域"""
def test_admin_see_add_book(browser_page):
#step1:获取新页面
    page=browser_page
#step2：打开指定url
    page.goto(_baseurl()+'/')
#step3：获取账号密码的信息，并填入，点击
    admin=_account()["admin"]
    page.fill('#username',admin["username"])
    page.fill("#password",admin["password"])
    page.click('#loginBtn')
#step4：等待url变化
    page.wait_for_url('**/books-page')
#step5：断言
    expect(page.locator('#adminPanel')).to_be_visible()

"""UI-05：读者不可见新增图书区域"""
def test_reader_not_see_add(browser_page):
#step1:获取新页面
    page=browser_page
#step2：打开指定url
    page.goto(_baseurl()+'/')
#step3：获取账号密码的信息，并填入，点击
    reader=_account()["reader"]
    page.fill('#username',reader["username"])
    page.fill("#password",reader["password"])
    page.click('#loginBtn')
#step4：等待url变化
    page.wait_for_url('**/books-page')
#step5：断言
    expect(page.locator("#adminPanel")).to_be_hidden()