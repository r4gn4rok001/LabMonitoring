---
title: REST API Specification
tags:
  - type/architecture
  - status/active
created: 2026-08-20
---

# 🔌 REST API Specification

Back to [[00 - Index]]

## 🔑 Base URL & Authentication

- **Base URL**: `/api/v1`
- **Headers**:
  - `Content-Type: application/json`
  - `Authorization: Bearer <JWT_TOKEN>` (or Session Cookie)

---

## 📡 Endpoints Overview

### 1. Workstations

#### `GET /api/v1/workstations`
Retrieve a list of all workstations across labs with current status.

**Query Parameters**:
- `lab_id` (optional): Filter by specific lab ID.
- `status` (optional): Filter by `online`, `offline`, or `maintenance`.

**Response (200 OK)**:
```json
{
  "status": "success",
  "data": [
    {
      "id": 101,
      "lab_id": 1,
      "pc_name": "LAB1-PC-01",
      "ip_address": "192.168.1.50",
      "status": "online",
      "last_ping": "2026-08-20T07:40:00Z"
    }
  ]
}
```

#### `POST /api/v1/workstations/heartbeat`
Emitted by background client daemon running on lab PCs.

**Request Payload**:
```json
{
  "mac_address": "00:1B:44:11:3A:B7",
  "pc_name": "LAB1-PC-01",
  "cpu_usage": 14.5,
  "ram_usage": 62.0
}
```

**Response (200 OK)**:
```json
{
  "status": "acknowledged",
  "server_time": "2026-08-20T07:44:00Z"
}
```

---

### 2. Environmental Sensors

#### `POST /api/v1/sensors/telemetry`
Receives data from IoT sensor microcontrollers.

**Request Payload**:
```json
{
  "sensor_id": 12,
  "temperature_c": 22.4,
  "humidity_percent": 48.2
}
```

---

### 3. Alerts

#### `GET /api/v1/alerts/active`
Fetch active, unresolved system alerts.

**Response (200 OK)**:
```json
{
  "alerts": [
    {
      "id": 5,
      "severity": "warning",
      "message": "LAB1-PC-04 offline for > 15 minutes",
      "triggered_at": "2026-08-20T07:25:00Z"
    }
  ]
}
```

---

Related: [[System Architecture]] | [[Workstation & PC Monitoring]] | [[Alert System]]
