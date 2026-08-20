---
title: Workstation & PC Monitoring Module
tags:
  - type/feature
  - component/hardware
  - status/active
created: 2026-08-20
---

# 💻 Workstation & PC Monitoring Module

Back to [[00 - Index]]

## 📖 Module Overview
The **Workstation & PC Monitoring Module** is responsible for keeping track of all computer equipment deployed across different physical laboratories. It tracks availability in real time and detects hardware or connectivity failures.

---

## ✨ Key Capabilities

1. **Heartbeat Signal Tracking**:
   - Each lab computer runs a lightweight service that pings `/api/v1/workstations/heartbeat` every 30 to 60 seconds.
   - If a ping is missed for over 3 minutes, the status transitions from `online` to `unknown`.
   - If missed for over 10 minutes, status updates to `offline` and an incident alert is raised ([[Alert System]]).

2. **Hardware Diagnostics**:
   - Captures CPU load percentage, available RAM, and primary storage space.
   - Logs active user login/logout events.

3. **Interactive Lab Floor Plan View**:
   - Visual web grid layout representing lab tables and seat numbers.
   - Color-coded workstation nodes:
     - 🟢 **Green**: Online & operational
     - 🔴 **Red**: Offline / disconnected
     - 🟡 **Yellow**: Maintenance / warning
     - ⚪ **Gray**: Unassigned slot

---

Related: [[API Specification]] | [[Alert System]] | [[Database Schema]]
