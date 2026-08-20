---
title: Local Setup Guide (XAMPP Environment)
tags:
  - type/guide
  - status/active
created: 2026-08-20
---

# 💻 Local Setup Guide (XAMPP Environment)

Back to [[00 - Index]]

Follow these instructions to set up the **Lab Monitoring System** in a local XAMPP environment on Windows.

---

## 📋 Prerequisites

- **XAMPP** (Apache 2.4, MariaDB/MySQL 8+, PHP 8.2+) installed at `c:\xampp`.
- **Web Browser**: Chrome, Edge, or Firefox.
- **Git** (for version control).

---

## 🛠️ Installation Steps

### Step 1: Place Project in `htdocs`
Ensure the project folder is located at:
```text
c:\xampp\htdocs\LabMonitoring
```

### Step 2: Start XAMPP Control Panel
1. Open **XAMPP Control Panel**.
2. Click **Start** for **Apache** and **MySQL**.
3. Verify Apache is running on port `80` (or `8080`) and MySQL on `3306`.

### Step 3: Configure Database
1. Open `http://localhost/phpmyadmin` in your browser.
2. Create a new database named `lab_monitoring`.
3. Import the SQL initialization script (or execute migration scripts).

### Step 4: Environment Variables (`.env`)
Create a `.env` file in the project root:
```ini
DB_HOST=localhost
DB_NAME=lab_monitoring
DB_USER=root
DB_PASS=
APP_ENV=development
APP_DEBUG=true
```

### Step 5: Test Web Access
Open your browser and navigate to:
```text
http://localhost/LabMonitoring
```

---

Related: [[Tech Stack]] | [[Database Schema]] | [[Security Best Practices]]
