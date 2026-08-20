---
title: Hardware & Sensor Monitoring Module
tags:
  - type/feature
  - component/sensors
  - status/active
created: 2026-08-20
---

# 🌡️ Hardware & Sensor Monitoring Module

Back to [[00 - Index]]

## 📖 Module Overview
Environmental conditions significantly impact computer component lifespan and reliability. The **Sensor Monitoring Module** interfaces with IoT microcontrollers (e.g., ESP32 / Arduino / Raspberry Pi) to log ambient metrics.

---

## 📊 Monitored Parameters

| Parameter | Recommended Range | Critical High Limit | Action on Threshold Violation |
| :--- | :--- | :--- | :--- |
| **Ambient Temperature** | 18°C – 24°C | > 28°C | Trigger HVAC alert, notify lab manager |
| **Relative Humidity** | 40% – 60% | > 75% | Condensation risk alert |
| **AC Power Line** | 220V ± 10% | < 190V / > 250V | Power surge / outage warning |

---

## 📡 Sensor Ingestion Workflow

1. IoT Sensor reads DHT22 / BME280 sensor data every 10 seconds.
2. Posts HTTP JSON payload to `/api/v1/sensors/telemetry`.
3. Database stores sensor telemetry log (`sensor_logs`).
4. Alert engine checks reading against configured `threshold_min` and `threshold_max`.

---

Related: [[Database Schema]] | [[Alert System]] | [[API Specification]]
