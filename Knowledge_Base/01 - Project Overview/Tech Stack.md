# Technology Stack & System Components

## Overview

LabMonitoring is built on a high-performance, lightweight tech stack designed for low latency, security, and absolute reliability during physical computer lab sessions.

---

## Core Backend Stack

- **Framework**: FastAPI (Python 3.11+)
- **ORM / Database Layer**: SQLAlchemy 2.0+ with Alembic migration suite
- **Database Engine**: SQLite (WAL Mode enabled for concurrent reads/writes; production-ready for PostgreSQL upgrade)
- **Data Validation & Schemas**: Pydantic v2
- **Password & Token Security**:
  - Hashing: `bcrypt` with salt
  - Device Secret / Code Hashing: `SHA-256` (`hashlib`)
  - Web Admin Auth: JSON Web Tokens (`python-jose` with `HS256`, strict `iss`, `aud`, and `exp` validation)
- **Excel Masterlist Engine**: `openpyxl` (.xlsx ONLY support)
- **CLI Utility**: Controlled Administrator Account Provisioning (`app.cli`)

---

## Web Admin Dashboard

- **Technology**: Vanilla HTML5, Modern Responsive CSS (Flexbox, Glassmorphic UI), ES6+ JavaScript
- **Architecture**: Single-Page Interface served same-origin from `/dashboard`
- **Security**: In-memory token storage (no `localStorage` or `sessionStorage` fallback), escaped DOM rendering (XSS prevention), Bearer token header injection

---

## C# Client Foundation

- **Framework**: .NET 8.0 WPF (`LabMonitoring.Client.csproj`)
- **Target Framework**: `net8.0-windows` (`<UseWPF>true</UseWPF>`, `<UseWindowsForms>` removed)
- **Device Security**: High-entropy device secret header (`X-Computer-Code`, `X-Device-Secret`)
