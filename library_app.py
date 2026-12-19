"""
说明：图书管理系统
接口：登陆+crud
页面：简单登陆页/图书管理页
"""
from fileinput import close
from flask import Flask, request, jsonify, render_template, session, g, url_for,redirect
import pymysql,os
from dotenv import load_dotenv
import secrets
from functools import wraps
from werkzeug.security import generate_password_hash,check_password_hash
from werkzeug.utils import redirect

#创建Flask实例
app=Flask(__name__)

#保护数据没被篡改
app.secret_key=os.getenv("SECRET_KEY","dev-secret-key-change-me")

#数据库配置
load_dotenv()#加载文件的意思
db_config={
    'host':os.getenv('DB_HOST','127.0.0.1'),
    'port':int(os.getenv('DB_PORT',3306)),
    'user':os.getenv('DB_USER','root'),
    'password':os.getenv('DB_PASSWORD',''),
    'charset':'utf8mb4',
    'db':os.getenv('DB_NAME','book_db')#注意这里的库要和测试库分开
}


#连接数据库
def get_db_connection():
    return pymysql.connect(**db_config)


#获取数据
#获取一条数据
def fetch_one(sql,params=None):
    conn=get_db_connection()
    cursor=conn.cursor()
    cursor.execute(sql,params or ())
    result=cursor.fetchone()
    cursor.close()
    conn.close()
    return result
#获取多条数据
def fetch_all(sql,params=None):
    conn=get_db_connection()
    cursor=conn.cursor()
    cursor.execute(sql,params or ())
    result=cursor.fetchall()
    cursor.close()
    conn.close()
    return result
#进行增删改时，返回删除了更改了几行或增加的id
def execute_sql(sql,params=None):
    conn=get_db_connection()
    cursor=conn.cursor()
    try:
        cursor.execute(sql,params or ())
        conn.commit()
        if sql.strip().upper().startswith('INSERT'):
            return cursor.lastrowid
        return cursor.rowcount
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


#创建表，写入默认测试账号（可重复执行）
#每次启动安全调用，目的是确保表存在
def init_db():
    #建立临时链接
    conn=pymysql.connect(
        host=db_config["host"],
        port=db_config["port"],
        user=db_config["user"],
        password=db_config["password"],
        charset="utf8mb4",
    )
    #创建数据库
    cursor=conn.cursor()
    #如果数据库存在就建立，没有就跳过，不报错，默认字符集
    cursor.execute(f"create database if not exists `{db_config['db']}` default charset utf8mb4")
    #提交
    conn.commit()
    #关闭连接
    cursor.close()
    conn.close()
    #建表：users，存放id，账号，密码，角色（管理员/用户）
    execute_sql(
        """
        create table if not exists users(
            id int primary key auto_increment,
            username varchar(50) not null unique,
            password_hash varchar(255) not null,
            role varchar(20) not null default 'user'
        )
        """
    )
    #建表：books，存放id，书名，作者，库存，创建时间，价格
    execute_sql(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INT PRIMARY KEY AUTO_INCREMENT,
            title VARCHAR(200) NOT NULL,
            author VARCHAR(100) NOT NULL,
            stock INT NOT NULL DEFAULT 0,
            created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            price DECIMAL(10, 2) NOT NULL DEFAULT 0.00
        )
        """
    )
    #插入默认账号
    defaults=[
        ("admin","admin123","admin"),("reader","reader123","user"),
    ]
    for username,password,role in defaults:
        #先查询该用户是否存在
        exists=fetch_one("select id from users where username=%s",(username,))
        #若不存在插入账号
        #注意密码需要明文哈希后存储
        if not exists:
            execute_sql("insert into users(username,password_hash,role) values(%s,%s,%s)",
                        (username,generate_password_hash(password),role),)


#对请求体格式进行“安检”，在有需要手动输入json时使用（创建，更新..)
def get_request_data():
    data=request.get_json(silent=True)
    if data is None:
        return None,jsonify({'error':"请求体必须是有效的JSON"}),400
    return data,None,None


#将pymysql中默认的元组转换成字典
def book_to_dict(book_tuple):
    return {
        "id":book_tuple[0],
        "title": book_tuple[1],
        "author": book_tuple[2],
        "stock": book_tuple[3],
        "created_time": str(book_tuple[4])if book_tuple[4] else None,
        "price": float(book_tuple[5])
    }


#在登陆接口中手动写入
#token={"id","username","role"}
TOKENS={}


#从请求里取出token，两种方式
def _extract_token():
    #获取请求头Authorization：Bearer xxx的信息
    #get获取没有就返回空字符串，避免None
    auth = request.headers.get("Authorization", "")
    #判断是不是Bearer 开头（Bearer后有个空格，共7个字符）
    if auth.startswith("Bearer "):
        #从第7个开始截取，去掉首尾空格，拿到token
        return auth[7:].strip()
    #若不是Bearer 开头则回退到session因为登录时既存了TOKENS，也存了session[”token“]
    #session是登录状态存在浏览器cookie里，服务器用secret_key签名，浏览器自动带cookie
    #TOKENS是服务器内存的字典，客户端在请求头里手动带
    return session.get("token")


#登录校验装饰器
#目的：请求进来先验token，没登录/失效就401，有效就放行
def require_login(f):#接受一个视图函数f
    @wraps(f)#保存原函数的名字和文档，防止Flask endpoint冲突
    def wrapper(*args, **kwargs):
        #拿到token
        token = _extract_token()
        #在TOKENS字典中查token，赋值给user
        user = TOKENS.get(token) if token else None
        #如果token是None（token失效/没登陆）返回401
        #401：认证失败，标准状态码
        if not user:
            return jsonify({"code": 401, "message": "未登录或登录已失效"}), 401
        #把查到的用户信息和token都挂在g上，一次性请求内所有函数都能访问g.user["id"]、g.user["role"]，不用再查一遍
        g.user = user
        g.token = token
        #校验通过，把请求原样传下去
        return f(*args, **kwargs)

    return wrapper
"""
请求进来
  ↓
_extract_token() 取 token
  ↓
token 有值？ ── 没 ──→ user = None ──→ 401 拒绝
  │ 有
  ↓
TOKENS.get(token) 查表
  ↓
查到用户？ ── 没 ──→ 401 拒绝（token 无效/已失效）
  │ 有
  ↓
g.user = 用户信息，g.token = token
  ↓
执行原视图 f()  ✅
"""


#管理员校验装饰器
#目的：在已登录的基础上，再要求是管理员，否则403
def require_admin(f):
    #装饰器顺序：从下往上
    @wraps(f)#最后应用，确保最终返回的wrapper保留f的名字
    @require_login#再用require_login包装wrapper
    def wrapper(*args, **kwargs):#先定义wrapper
        if g.user.get("role") != "admin":
            #403:登录了但没权限
            return jsonify({"code": 403, "message": "无权限，需要管理员"}), 403
        return f(*args, **kwargs)

    return wrapper
"""
请求进来
  ↓
【require_login 先跑】
  ├─ 没登录 → 401 直接返回（根本到不了角色检查）
  └─ 已登录 → 设置 g.user，继续
  ↓
【角色检查】
  g.user.get("role") != "admin"？
  ├─ 是（不是管理员）→ 403 无权限
  └─ 否（是管理员）→ 执行原视图 ✅
  """

#页面装饰器
#目的：未登录跳转登录页
#与require_login的区别就是require_login返回的是json语言，这个返回的是页面
def page_login_required(f):
    @wraps(f)
    def wrapper(*args,**kwargs):
        token=_extract_token()
        user=TOKENS.get(token) if token else None
        if not user:
            return redirect(url_for("index_page"))
        g.user=user
        g.token=token
        return f(*args,**kwargs)
    return wrapper


#-----------------简单UI---------------------------


#render_template 就是去 templates/ 找对应 HTML 文件，渲染后返回给浏览器。
#访问首页
@app.route("/")
def index_page():
    if "token" in session:#用token鉴权，如果token存则进入图书界面
        return redirect(url_for("books_page"))
    #若不存在则进入登陆界面
    return render_template("login.html")

#加了鉴权装饰器，判断是否登陆，只在这里加保护页面，在外面就判断能不能进。
# 而其他的页面路由都需要进入后判断再跳转到对应页面
@app.route("/books-page")
@page_login_required#先判断是否登陆
def books_page():
    return render_template("books.html")

#-----------------登录接口-------------------
#登陆接口
@app.route("/api/login",methods=["POST"])
def login():
    data,err_res, status =get_request_data()#判断输入是否是合格json
    if data is None:
        return err_res,status
    username=(data.get("username")or"").strip()#获取用户名
    password=data.get("password") or ""#获取用户密码
    if not username or not password:#判断用户名和密码是否存在
        return jsonify({"code":400,"message":"用户名和密码不能为空"}),400#400：参数错误
    row =fetch_one(          #获取第一条用户信息
        "select id ,username,password_hash,role from users where username=%s",
        (username,),
    )
    #判断是否有用户信息或密码是否正确（把输入的密码password与数据库存的相比较
    if not row or not check_password_hash(row[2],password):
        return jsonify({"code":401,"message":"用户名或密码错误"}),401#401：未登录/无token

    token=secrets.token_hex(16)#随机生成的token
    user_info={"id":row[0],"username":row[1],"role":row[3]}#获取用户的id、用户名、角色
    TOKENS[token]=user_info#写入TOKENS
    # 存入在浏览器存储的session中
    session["token"]=token
    session["username"]=user_info["username"]
    session["role"]=user_info["role"]
    return jsonify({
        "code":0,
        "message":"登录成功",
        "data":{
            "token":token,
            "username":user_info["username"],
            "role":user_info["role"],
        },
    })
"""
① 判断输入格式
  ↓
② 判断用户名或密码是否存在
  ↓
③ 判断是否有用户或密码是否正确
  ↓
用户提交正确的用户名密码
  ↓
① 生成 token           token = "3f9a2c..."
  ↓
② 组装用户信息         user_info = {"id":1, "username":"admin", "role":"admin"}
  ↓
③ 写入服务器字典       TOKENS["3f9a2c..."] = user_info      ← 服务器端"登录状态"
  ↓
④ 写入浏览器 session   session["token"] = "3f9a2c..."       ← 浏览器端"登录状态"
                       session["username"] = "admin"
                       session["role"] = "admin"
  ↓
返回 token 给前端（jsonify data 里）
"""

#登出接口
@app.route("/api/logout",methods=["POST"])
@require_login#登出不需要返回界面只需要返回json
def logout():
    token =g.token#取挂在g上的token
    TOKENS.pop(token,None)#token存在就pop删除并返回对应值，不存在就返回None，不报错
    session.clear()#session里有token，username，role，若用pop就只能删除一个，用clear全删
    return jsonify({"code":0,"message":"已退出登录"})

"""
① require_login：_extract_token → 查 TOKENS → 查到用户 → g.user/g.token 挂好
   ├─ 没登录 → 401 直接返回，logout 不执行
   └─ 已登录 → 继续
② token = g.token                      拿到当前 token
③ TOKENS.pop(token, None)              服务器字典删掉这个 token
   → 该 token 立即失效，再拿它请求会 401
④ session.clear()                      浏览器 session 清空
   → 下次请求不带有效 token，变回未登录
⑤ 返回 JSON
"""

#获取当前登陆用户接口
#当前端刷新页面或新开标签后，用来问服务器“我当前登陆的是谁，登陆还有效吗
@app.route("/api/me",methods=["GET"])
@require_login#判断是否登陆，若没登陆直接返回401，登陆成功才有下一步
def me():
    return jsonify({"code":0,"message":"success","data":g.user})

#--------------------CRUD接口--------------------------
#查询所有图书
#先写sql需要查询什么，再调用查询函数获取到数据，将获取到的数据转换成字典，最后统一格式返回客户端
@app.route("/books",methods=['GET'])
@require_login#先拦截是否登陆，未登录返回401
def get_all_books():
    sql="select id,title,author,stock,created_time,price from books order by id"
    #这里最好不要用*
    #因为若后续需要改变数据，那你先前调用的元组就不对立
    results=fetch_all(sql)
    books=[book_to_dict(row) for row in results]#注意这里是字典列表，只是将里边的元素从元组改成了字典
    return jsonify({
        "code":0,
        "message":"success",
        "data":books
    })


#查询单本书籍
#先写sql语句，调用查询函数获取数据，要判断存不存再对单本书格式转换，再统一格式返回客户端
@app.route("/books/<int:book_id>",methods=['GET'])
@require_login
def get_one_books(book_id):
    sql="select id,title,author,stock,created_time,price from books where id=%s"
    results=fetch_one(sql,(book_id,))
    if results:
        return jsonify({
            "code":0,
            "message":"success",
            "data":book_to_dict(results)
        })
    else:
        return jsonify({
            "code":404,
            "message":"图书不存在"
        }),404
# code的状态码是给程序员测试人员看的。外面的状态码是给浏览器服务器看的，例如网页找不到时显示的404


#创建图书
#创建图书需要输入请求体所以要先对请求体进行安检，然后再从安检通过的data里获取数据，再对一些特殊情况进行判断，拿到数据后写sql，更新数据库返回新建图书
@app.route("/books",methods=['POST'])
@require_admin     #拦截用户创建图书，只能是管理员
def create_book():
    data,err_res,status=get_request_data()#判断json是否合法
    if data is None:
        return err_res,status
    title=data.get("title")#获取信息
    author=data.get("author")
    stock=data.get("stock",0)
    price=data.get("price",0.00)

    if not title or not author:#书名和作者不能为空
        return jsonify({
            "code":400,
            "message":"书名和作者不能为空"
        }),400

    sql="insert into books(title,author,stock,price) values (%s,%s,%s,%s)"
    try:#对数据库进行操作需用try
        new_id=execute_sql(sql,(title,author,stock,price))#插入图书并返回id
        result=fetch_one("select id,title,author,stock,created_time,price from books where id=%s",
                         (new_id,))
        #（new_id，)是传实际参数的意思，有占位符%s就一定要有参数
        return jsonify({
            "code":0,
            "message":"创建成功",
            "data":book_to_dict(result)
        }),201
    except Exception as e:
        return jsonify({
            "code":500,
            "message":f"创建失败:{str(e)}"
        }),500


#更新图书
#先安检请求体，检查更新图书是否存在，获取数据，判断特殊情况，更新字段，更新数据库，返回客户端
@app.route("/books/<int:book_id>",methods=['PUT'])
@require_admin   #只有管理员才能更新
def update_book(book_id):
    data,err_res,status=get_request_data()#判断json是否合法
    if data is None:
        return err_res,status
    check_sql="select id from books where id =%s"
    if not fetch_one(check_sql,(book_id,)):
        return jsonify({
            "code":404,
            "message":"该图书不存在"
        }),404

    update_books=[]#存放更新的内容的key
    params=[]#存放更新内容过的value
    for f in ("title","author","stock","price"):
        if f in data:
            update_books.append(f"{f}=%s")
            params.append(data[f])
    if not update_books:#若没有更新字段，则返回400，参数错误
        return jsonify({
            "code":400,
            "message":"没有需要更新的字段"
        }),400

    params.append(book_id)
    #','.join(update_books)：用，连接update_books中的值
    sql=f"update books set {','.join(update_books)} where id =%s"
    try:
        execute_sql(sql,tuple(params))#更新书籍
        #查看更新信息
        result=fetch_one("select id,title,author,stock,created_time,price from books where id=%s",
                         (book_id,))
        return jsonify({
            "code":0,
            "message":"更新成功",
            "data":book_to_dict(result)
        })
    except Exception as e:
        return jsonify({
            "code":500,
            "message":f"更新失败：{str(e)}"
        }),500


#删除图书
#检查图书是否存在，sql，删除，返回客户端
@app.route("/books/<int:book_id>",methods=['delete'])
@require_admin #判断是否是管理员
def delete_book(book_id):
    check_sql="select id from books where id=%s"
    if not fetch_one(check_sql,(book_id,)):#根据是否有图书信息判断图书是否存在
        return jsonify({
            "code":404,
            "message":"图书不存在"
        }),404
    sql="delete from books where id=%s"
    try:
        execute_sql(sql,(book_id,))
        return jsonify({
            "code":0,
            "message":"删除成功"
        })
    except Exception as e:
        return jsonify({
            "code":500,
            "message":f"删除失败：{str(e)}"
        }),500
if __name__ == '__main__':
    init_db()# 在每次执行前创建数据库
    app.run(debug=True,port=5000)