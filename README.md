# Flask 图书管理系统 CRUD 自动化测试项目

被测系统（Flask+MySQL+简单UI）+接口自动化+UI冒烟+AI用例人工评审落地

---

## 项目简介

这是一个基于 Flask 框架的 CRUD 接口测试项目，使用 Pytest + Allure 生成自动化测试报告。
增添了ai生成测试用例


## 技术栈

- Python 3.8+
- Flask
- Pytest + requests
- Allure
- Yaml
- OpenAI
- MySQL +PyMySQL
- Playwright(UI冒烟)

## 项目结构
```
Project_test_flask/
├──allure-repoort               #测试报告
├──allure-results               #测试过程 
├── tests/ # 测试用例目录
│ ├──__init__.py
│ ├── conftest.py               #fixtures 配置
│ ├──api_client.py              #封装/断言
│ ├──test_ai_case.py            #ai评审用例进行测试
│ ├──test_login.py              #登录于鉴权
│ ├──test_ui.py                 #Playwright UI
│ └── test_books.py             #图书相关测试用例+权限
├── library_app.py              #被测应用：登录接口+图书接口+路由页面
├── main.py # 项目入口
├── pytest.ini                  # pytest 配置文件
├──data/ # 存储数据
│ ├── test_data.yaml              #测试数据
│ ├──ai_case_reviewed_data.yaml   #人工评审后可落地的用例
│ └── ai_case.yaml                #ai生成的测试用例 
├── chat_ai.py                    # ai大模型
├── static/style.css 
├── templates/                    #简单UI
│ ├── books.html
│ └── login.html 
└── .env                          # 环境变量配置
```


### 创建虚拟环境
```
python -m venv .venv

source .venv/Scripts/activate  # Windows
```
## 安装依赖

```bash
pip install -r requirement.txt
playwright install chromium
```

## 启动被测程序
```bash
python library_app.py
```
浏览器打开：http://127.0.0.1:5000/

## 运行测试
```bash

pytest tests/ -v

```

## 生成Allure报告

```bash
allure generate allure-report -o report --clean
allure open report
```

---

## AI用例流程
1. `python chat_ai.py` → 生成 `data/ai_case.yaml`
2. 人工对照真实功能，驳回 ISBN/分页等不存在的点
3. 通过项写入 `data/ai_case_reviewed_data.yaml`
4. `pytest tests/test_ai_case.py` 自动化执行
---

## 默认接口一览

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/login | 登录 | 公开 |
| POST | /api/logout | 退出 | 登录 |
| GET | /api/me | 当前用户 | 登录 |
| GET | /books | 图书列表 | 登录 |
| GET | /books/<id> | 图书详情 | 登录 |
| POST | /books | 创建 | admin |
| PUT | /books/<id> | 更新 | admin |
| DELETE | /books/<id> | 删除 | admin |
| GET | / | 登录页 | 公开 |
| GET | /books-page | 图书页 | 前端校验 token |


---
## 测试结果

http://localhost:63342/Project\_test\_flask/report/index.html?\_ijt=odn4kg6opjbvk8e5s2ep8ua665\&\_ij\_reload=RELOAD\_ON\_SAVE



## 作者

庄雅菁 · 软件测试练习项目 · 2026