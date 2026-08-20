---
title: System Architecture
tags:
  - type/architecture
  - status/active
created: 2026-08-20
---

# 🏗️ System Architecture

Back to [[00 - Index]]

## 📐 High-Level Architecture Diagram

```mermaid
graph TD
    subgraph Client Layer
        Browser["Admin & User Web Browsers"]
        WorkstationAgent["Lab PC Heartbeat Agent"]
        IoTSensors["Environmental IoT Sensors (Temp/Humidity)"]
    end

    subgraph Server Layer (Apache / XAMPP)
        Router["API Router / Endpoints"]
        AuthMiddleware["Authentication & RBAC Middleware"]
        MonitoringController["Monitoring & Telemetry Service"]
        AlertEngine["Alert & Notification Engine"]
    end

    subgraph Data Layer
        Database[("MySQL / MariaDB Database")]
    end

    Browser -->|HTTP / REST| Router
    WorkstationAgent -->|POST Heartbeat| Router
    IoTSensors -->|Telemetry Payload| Router

    Router --> AuthMiddleware
    AuthMiddleware --> MonitoringController
    MonitoringController --> Database
    MonitoringController --> AlertEngine
    AlertEngine -->|Webhooks / Emails| AdminAlerts["Admin Notifications"]
```

---

## 📦 Component Responsibilities

1. **Client Layer**:
   - Web Dashboard: Displays live map of lab layout with node status.
   - Workstation Agent: Background service reporting hostname, IP, MAC address, CPU/RAM stats.
   - IoT Sensors: Microcontrollers reporting ambient conditions every N seconds.

2. **Server Layer**:
   - Router: Routes incoming API requests to appropriate controllers.
   - Auth Middleware: Enforces session/token validity and role permissions.
   - Telemetry Service: Processes ping signals, calculates downtime, and stores metric logs.
   - Alert Engine: Checks metrics against defined thresholds and emits triggers.

3. **Data Layer**:
   - Relational store for users, labs, workstations, sensors, telemetry logs, and alerts.

---

Related: [[Database Schema]] | [[API Specification]] | [[Tech Stack]]
