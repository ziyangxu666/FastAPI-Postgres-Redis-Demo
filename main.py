import os, time
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status, Request, Response, Header
from sqlmodel import SQLModel, Field, Session, create_engine, select
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from argon2 import PasswordHasher
import uuid
import redis
import secrets, time
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from urllib.parse import urlparse
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.openapi.docs import get_swagger_ui_html
from sqlalchemy.exc import IntegrityError

load_dotenv(override=True) 


# psql 的部分
# 从环境里拿psql连结链
DB_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://app:app@localhost:5432/app")

# 用psql连结链造引擎
engine = create_engine(DB_URL)

# 定义表对象模型
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str

# 把还没造的模型在psql数据库里造表
@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)   # 启动前：缺啥建啥
    print("✓ DB OK & tables ensured")
    yield
    # 停止后做清理（可选）：engine.dispose()

# 用来开启和数据库的对话
def get_session():
    with Session(engine) as s:
        yield s


# Redis的部分
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
r = redis.from_url(REDIS_URL, decode_responses=True)



#FastAPI
app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


# 哈希密码的部分
# 把.env里的信息塞环境里
load_dotenv(override=True)

# 启用一个实例，哈希密码(argon2)那里要用
ph = PasswordHasher()

# 加胡椒来给哈希密码多加一道保障
def _pepper(): 
    return os.getenv("PASSWORD_PEPPER", "")

# 把用户密码算成哈希值
def hash_password(pw: str) -> str:
    return ph.hash(pw + _pepper())

# 核对密码
def verify_password(pw: str, hashed: str) -> bool:
    try:
        return ph.verify(hashed, pw + _pepper())
    except Exception:
        return False








#Cookie的部分
SESSION_TTL = 60 * 60 * 24  # 24h
COOKIE_SECURE = True       # 本地HTTP调试用 False；生产必须 True
SESSION_COOKIE = "session"
CSRF_COOKIE    = "csrf"
TOKEN_PREFIX   = "session:" # Redis key 前缀

def set_cookies(response: Response, token: str):
    """下发 HttpOnly 会话 Cookie + 可读的 CSRF Cookie"""
    # 会话 Cookie（HttpOnly）
    response.set_cookie(
        key=SESSION_COOKIE, value=token,
        max_age=SESSION_TTL, httponly=True,
        secure=COOKIE_SECURE, samesite="lax", path="/",
    )
    # CSRF Cookie（非 HttpOnly，用于前端读 & 回传到头）
    csrf_token = secrets.token_urlsafe(16)
    response.set_cookie(
        key=CSRF_COOKIE, value=csrf_token,
        max_age=SESSION_TTL, httponly=False,
        secure=COOKIE_SECURE, samesite="lax", path="/",
    )
    return csrf_token

#   从 Cookie 里取出 session token，并在 Redis 校验
def current_session(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="缺少会话（未登录）")
    key = f"{TOKEN_PREFIX}{token}"
    user_id = r.get(key)  # 我们用 string 存用户ID
    if not user_id:
        raise HTTPException(status_code=401, detail="会话无效或过期")
    # 滑动续期（可选）
    r.expire(key, SESSION_TTL)
    return int(user_id), token, key

# 依赖：要求已登录（从 cookie 取 session → 查 Redis）
def require_session(request: Request):
    user_id, token, key = current_session(request)
    return user_id  # 需要可返回给路由用

# 检查 csrf
def require_csrf(request: Request):
    c = request.cookies.get(CSRF_COOKIE)
    h = request.headers.get("x-csrf-token") or request.headers.get("X-CSRF-Token")
    if not c or not h or c != h:
        raise HTTPException(status_code=403, detail="CSRF check failed (strict)")









# 给各种接口规定输入输出格式
class UserEntire(SQLModel):
    username : str 
    password : str 

class UserUpdate(SQLModel):
    new_username : str | None = None
    new_password : str | None = None

class UserOut(SQLModel):
    id: int
    username : str

class TokenOut(SQLModel):
    token: str









# 所有接口：
@app.get("/app", include_in_schema=False)
def app_page():
    return FileResponse("templates/app.html")

# 注册用户的接口
@app.post("/user/signup", response_model = UserOut)
def register(body: UserEntire, s: Session = Depends(get_session)):
    u = User(username = body.username, password_hash = hash_password(body.password))
    s.add(u)
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409, "Username already exists")
    s.refresh(u)
    return u

# 查看用户的接口
@app.get("/user/{user_id}", response_model = UserOut)
def get_user(user_id: int, s: Session = Depends(get_session)):
    u = s.get(User, user_id) 
    if not u: raise HTTPException(404, "User not found")
    return u

# 改用户名密码的接口
@app.patch("/user/{user_id}", response_model = UserOut)
def modify_user(user_id: int, body: UserUpdate, s: Session = Depends(get_session)):
    u = s.get(User, user_id) 
    if not u:
        raise HTTPException(404, "User not found")
    if body.new_username is not None:
        u.username = body.new_username
    if body.new_password is not None:
        u.password_hash = hash_password(body.new_password)
    s.commit()
    s.refresh(u)
    return u

# 删用户的接口
@app.delete("/user/{user_id}", status_code=204)
def delete_user(user_id: int, s: Session = Depends(get_session)):
    u = s.get(User, user_id)
    
    if not u:
        raise HTTPException(404, "User not found")
    s.delete(u); s.commit()
    return

# 用户登陆的接口
@app.post("/user/login")
def login(body: UserEntire, response: Response, s: Session = Depends(get_session)):
    u = s.exec(select(User).where(User.username == body.username)).first()
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")

    # 2) 生成会话 token，写入 Redis（带 TTL）
    token = secrets.token_urlsafe(32)
    key = f"{TOKEN_PREFIX}{token}"
    r.setex(key, SESSION_TTL, str(u.id))
    # 3) 下发 Cookie（session HttpOnly + csrf）
    csrf_token = set_cookies(response, token)
    # 4) 返回一点提示
    return {"message": "登录成功", "example_csrf": csrf_token}


# 查看登录状态的接口
@app.get("/me")
def me(request: Request):
    # 不需要 Authorization 头；Cookie 自动携带
    user_id, token, key = current_session(request)
    return {"message": "欢迎回来", "user_id": user_id}

# 登出的接口（仅供调用api用因为
@app.post("/user/logout", dependencies=[Depends(require_csrf)])
def logout(request: Request, response: Response):
    # 1) 依赖已做完 CSRF 校验
    # 2) 用 session cookie 里的 token T 删除 Redis 里的会话
    t = request.cookies.get(SESSION_COOKIE)
    if t:
        r.delete(f"{TOKEN_PREFIX}{t}")
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"ok": True}


# 复制粘帖http://127.0.0.1:8000/demo-logout到浏览器来完成登出
@app.get("/demo-logout", response_class=HTMLResponse)
def demo_logout_page():
    return """
<!doctype html><meta charset="utf-8">
<title>Auto Logout</title>
<pre id="out">Logging out...</pre>
<script>
function getCookie(name){
  return document.cookie.split('; ')
    .find(s => s.startsWith(name + '='))?.split('=')[1] || '';
}
(async () => {
  try {
    const res = await fetch('/logout', {
      method: 'POST',
      credentials: 'include',
      headers: { 'x-csrf-token': getCookie('csrf') }
    });
    const text = await res.text();
    document.getElementById('out').textContent =
      'Status: ' + res.status + '\\n' + text;
  } catch (e) {
    document.getElementById('out').textContent = 'Error: ' + e;
  }
})();
</script>
"""

