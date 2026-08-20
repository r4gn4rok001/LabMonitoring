---
title: Database Schema & ERD
tags:
  - type/architecture
  - status/active
created: 2026-08-20
---

# 🗄️ Database Schema & ERD

Back to [[00 - Index]]

## 📊 Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ LOGS : generates
    LABS ||--|{ WORKSTATIONS : contains
    LABS ||--o{ SENSORS : houses
    WORKSTATIONS ||--o{ HEARTBEATS : emits
    SENSORS ||--o{ SENSOR_LOGS : records
    WORKSTATIONS ||--o{ ALERTS : triggers

    USERS {
        int id PK
        string username
        string email
        string password_hash
        string role
        datetime created_at
    }

    LABS {
        int id PK
        string lab_name
        string building_location
        int total_capacity
        string status
    }

    WORKSTATIONS {
        int id PK
        int lab_id FK
        string pc_name
        string ip_address
        string mac_address
        string status
        datetime last_ping
    }

    SENSORS {
        int id PK
        int lab_id FK
        string sensor_type
        string pin_identifier
        decimal threshold_min
        decimal threshold_max
    }

    HEARTBEATS {
        bigint id PK
        int workstation_id FK
        float cpu_usage
        float ram_usage
        datetime timestamp
    }

    SENSOR_LOGS {
        bigint id PK
        int sensor_id FK
        decimal reading_value
        datetime timestamp
    }

    ALERTS {
        int id PK
        string severity
        string message
        boolean resolved
        datetime triggered_at
    }
```

---

## 🗂️ Table Definitions

### 1. `users`
Stores user accounts for system access.
- `id` (INT, PK, AUTO_INCREMENT)
- `username` (VARCHAR(50), UNIQUE, NOT NULL)
- `email` (VARCHAR(100), UNIQUE, NOT NULL)
- `password_hash` (VARCHAR(255), NOT NULL)
- `role` (ENUM('admin', 'technician', 'student'), DEFAULT 'student')
- `created_at` (TIMESTAMP, DEFAULT CURRENT_TIMESTAMP)

### 2. `labs`
Defines physical lab rooms or spaces.
- `id` (INT, PK, AUTO_INCREMENT)
- `lab_name` (VARCHAR(100), NOT NULL)
- `location` (VARCHAR(150))
- `capacity` (INT, DEFAULT 30)

### 3. `workstations`
Tracks individual computers/nodes inside labs.
- `id` (INT, PK, AUTO_INCREMENT)
- `lab_id` (INT, FK -> labs.id)
- `pc_name` (VARCHAR(50), NOT NULL)
- `ip_address` (VARCHAR(45))
- `mac_address` (VARCHAR(17), UNIQUE)
- `status` (ENUM('online', 'offline', 'maintenance'), DEFAULT 'offline')
- `last_ping` (DATETIME)

---

Related: [[System Architecture]] | [[API Specification]]
