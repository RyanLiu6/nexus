# Home Assistant Night Alarm (Alarmo)

Manual nightly security monitoring built with [Alarmo](https://github.com/nielsfaber/alarmo) (installed via Marketplace/HACS), Discord webhook logging, automatic lock control, and a dedicated **Alarm** tab on the Home dashboard (`/dashboard-home/alarm`).

## Overview

- **Entity:** `alarm_control_panel.home` (Alarmo area: `Home`)
- **Active Mode:** `armed_night` only (30s exit delay, 0s entry delay, 60s trigger window while fine-tuning)
- **Arming:** Manual each night from the **Alarm** dashboard tab
- **Disarming:** Manual anytime, plus **automatic daily disarm at 7:00 AM**
- **Alerting:** Log-only via Discord webhook (`rest_command.discord_alarm_log` using `discord_webhook_url` in `secrets.yaml`) + HA Logbook while tuning out false positives

## Dashboard Tab (`/dashboard-home/alarm`)

Located next to **Security** in the Home dashboard (`lovelace.dashboard_home`), styled with a 2-column Sections layout:

- **Top Badges:** Live status for Alarm (`alarm_control_panel.home`), Front Door (`lock.aqara_smart_lock_u400`), GDO Lock (`lock.garage_garage_door_opener_lock`), and Garage Door (`cover.garage_garage_door_opener_garage_door`).
- **Left Column — Night Alarm:**
  - **Home Alarm** (`alarm-panel`): Single **Arm Night** / **Disarm** control.
  - **Status & Readiness Card**: Shows current alarm state, flags any open perimeter doors/windows before arming, and summarizes arm/trigger/7 AM behaviors.
  - **Locks & Garage**: Quick-control tiles for Front Door Lock, GDO blaQ Lock, and Garage Door.
- **Right Column — Monitored Sensors:**
  - **Perimeter & Motion Tables**: Live color-coded status tables for all 11 monitored sensors.
  - **Recent Activity**: 24-hour Logbook for Alarmo, Front Door Lock, and GDO blaQ Lock.

## Monitored Sensors (11 Total)

### Perimeter (6)

| Label | Entity ID | Type | Notes |
| --- | --- | --- | --- |
| Patio Door | `binary_sensor.living_room_u_patio_door_door` | MYGGBETT (Matter) | Blocks arming if open |
| Suite Door | `binary_sensor.living_room_u_suite_door_door` | MYGGBETT (Matter) | Blocks arming if open |
| Garage Entry Door | `binary_sensor.garage_garage_door_door` | MYGGBETT (Matter) | Blocks arming if open |
| Office Window | `binary_sensor.office_office_window_door` | MYGGBETT (Matter) | Blocks arming if open |
| Garage Door | `binary_sensor.garage_door_open` | Template (`cover.garage_garage_door_opener_garage_door`) | `on` when `open` or `opening`; blocks arming if open |
| Front Door Lock | `binary_sensor.front_door_unlocked` | Template (`lock.aqara_smart_lock_u400`) | Allowed open on arming because it auto-locks during the 30s exit delay |

### Motion & Occupancy (5)

| Area | Entity ID | Sensor | Notes |
| --- | --- | --- | --- |
| Gaming Room | `binary_sensor.lwr02_occupancy` | LWR02 mmWave Radar | Allowed open on arming (30s exit delay) |
| Living Room [U] | `binary_sensor.lwr02_occupancy_2` | LWR02 mmWave Radar | Allowed open on arming (30s exit delay) |
| Living Room [U] | `binary_sensor.living_room_u_upper_living_room_person_occupancy` | Fregata AI Person | Person-only (avoids pet/motion noise) |
| Living Room [G] | `binary_sensor.living_room_g_lower_living_room_person_occupancy` | Fregata AI Person | Person-only |
| Garage | `binary_sensor.garage_garage_door_opener_motion` | GDO blaQ PIR | Wall-panel motion sensor |

## Automations

Defined in `/config/automations.yaml`:

1. **`alarm_arm_disarm_locks_and_discord` (Alarm — Lock Control & Discord Log)**
   - **`arming` / `armed_*`**: Locks `lock.aqara_smart_lock_u400` (Front Door) and `lock.garage_garage_door_opener_lock` (GDO blaQ wireless/remote lockout — interior wall button & HA still work), then logs to Discord.
   - **`disarmed`**: Unlocks `lock.garage_garage_door_opener_lock` (leaves Front Door locked) and logs to Discord.
   - **`triggered`**: Logs the Alarmo trigger and `open_sensors` attribute to Discord.
2. **`alarm_sensor_activity_discord_log` (Alarm — Sensor Activity Discord Log)**
   - Logs every individual monitored sensor activation (`to: 'on'`) to Discord and HA Logbook whenever `alarm_control_panel.home` is armed, pending, or triggered — useful for spotting noisy sensors overnight.
3. **`alarm_auto_disarm_morning` (Alarm — Auto-Disarm at 7:00 AM)**
   - Runs every day at `07:00:00` and disarms `alarm_control_panel.home` if not already `disarmed` (which also unlocks GDO blaQ and posts to Discord).

## Supporting HA Configuration

- **`/config/secrets.yaml`**: `discord_webhook_url` (same webhook as `DISCORD_WEBHOOK_URL` in Nexus `.env`).
- **`/config/configuration.yaml`**: `rest_command.discord_alarm_log` POSTs JSON payloads to `!secret discord_webhook_url`.
- **`/config/templates.yaml`**: Defines `binary_sensor.front_door_unlocked` and `binary_sensor.garage_door_open` (since Alarmo only monitors `binary_sensor` entities natively).
- **`/config/.storage/alarmo.storage`**: Alarmo area (`Home`), `armed_night` mode, and 11 sensor bindings.
