FastAPI + PostgreSQL + Redis 会话登录 Demo

FastAPI + SQLModel + Postgres + Redis Session (Cookie + CSRF)

FastAPI + PostgreSQL + Redis セッション・デモ

简介 (ZH)

一个最小可用的后端示例，包含：

用户表：PostgreSQL（SQLModel）

密码：Argon2 + Pepper（环境变量）

登录态：Cookie(HttpOnly session) + Redis（session:<token> -> user_id）

CSRF：双提交（csrf Cookie + x-csrf-token 请求头）

前端演示页：/app（原生 HTML + JS，自动在写请求中附带 x-csrf-token）

适合用于学习/面试作品/项目脚手架。




Overview (EN)

A minimal yet complete backend example featuring:

Users in PostgreSQL (SQLModel)

Passwords with Argon2 + Pepper (from env)

Session via Cookie (HttpOnly) + Redis (session:<token> -> user_id)

CSRF double-submit (csrf cookie + x-csrf-token header)

Tiny front-end at /app (vanilla HTML+JS; auto adds x-csrf-token for write ops)

Good for learning, interviews, and as a starter template.






概要 (JP)

最小構成で動くバックエンド例：

ユーザ：PostgreSQL（SQLModel）

パスワード：Argon2 + Pepper（環境変数）

セッション：Cookie(HttpOnly) + Redis（session:<token> -> user_id）

CSRF：ダブルサブミット（csrf クッキー + x-csrf-token ヘッダ）

簡易フロント：/app（純粋な HTML+JS、書き込み時に x-csrf-token を自動付与）
