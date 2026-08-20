---
title: System Tech Stack
tags:
  - type/overview
  - status/active
created: 2026-08-20
---

# 🛠️ System Tech Stack

Back to [[00 - Index]]

## 🏢 Central Server Environment

- **Backend Framework**: FastAPI (Python 3.11+)
- **ASGI Server**: Uvicorn
- **Database Engine**: SQLite 3 (WAL Mode for local pilot) / PostgreSQL (for multi-lab concurrency)
- **ORM & Migrations**: SQLAlchemy 2.0+ / Alembic
- **Excel Processing**: openpyxl / pandas
- **Authentication & Security**: Argon2id / bcrypt PIN hashing & JWT tokens

---

## 💻 Lightweight Windows Client Stack

- **Runtime & Framework**: C# (.NET 8 WPF / WinForms) compiled as single-file self-contained binary
- **User Interface**: Full-screen borderless topmost window with custom system hotkey hooks
- **API Client**: System.Net.Http HttpClient with retry & offline fallback cache
- **Target OS**: Windows 10 / Windows 11 (Supports low-spec older lab PCs)

---

## 🎨 Web Admin Dashboard

- **Markup & Structure**: HTML5 (Semantic elements)
- **Styles & UI**: Vanilla CSS3 (Custom CSS variables, Grid/Flexbox layouts, dark glassmorphism theme)
- **Client Logic**: ES6 JavaScript (Fetch API, async/await, periodic poll/status update)

---

## 🔒 Security Requirements

- Strict input sanitization via Pydantic schemas.
- Prepared SQL statements via SQLAlchemy ORM (zero raw string SQL injection risk).
- Protected PII: Birthdates hidden/masked in general views; plaintext PINs never logged.

---

Related: [[Local Setup Guide]] | [[Database Schema]] | [[Security Best Practices]]
