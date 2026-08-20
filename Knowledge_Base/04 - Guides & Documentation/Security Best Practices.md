---
title: Security Best Practices
tags:
  - type/guide
  - status/active
created: 2026-08-20
---

# 🛡️ Security Best Practices

Back to [[00 - Index]]

This document establishes the mandatory security rules and standards for the Lab Monitoring codebase.

---

## 🔒 1. Secrets & Credentials Protection
- **No Hardcoded Secrets**: Never hardcode API keys, database passwords, or JWT secrets in repository code files.
- **Environment Variables**: Always load parameters using environment configurations (`.env`).
- **Git Hygiene**: Verify `.env` is listed in `.gitignore`.

---

## 💉 2. SQL Injection Prevention
- **Parameterized Queries**: Never concatenate strings to build raw SQL queries.
- **Prepared Statements**: Always use PDO bound parameters:
  ```php
  $stmt = $pdo->prepare("SELECT * FROM workstations WHERE lab_id = :lab_id");
  $stmt->execute(['lab_id' => $labId]);
  ```

---

## 🛡️ 3. XSS & Input Sanitization
- **DOM Insertion**: Never use unescaped user input in `.innerHTML`.
- **Text Safety**: Use `.textContent` for dynamic UI text rendering or sanitize HTML string inputs.

---

## 🔑 4. Authentication & Passwords
- **Password Hashing**: Passwords must be hashed using `password_hash()` with `PASSWORD_BCRYPT` or Argon2.
- **Session Tokens**: Set `HttpOnly`, `Secure`, and `SameSite=Lax` cookies for session tokens.

---

Related: [[Tech Stack]] | [[API Specification]] | [[Local Setup Guide]]
