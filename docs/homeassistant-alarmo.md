# Home Assistant Night Alarm (Alarmo)

Manual nightly security monitoring built with [Alarmo](https://github.com/nielsfaber/alarmo) (installed via Marketplace/HACS), Discord webhook logging, automatic lock control, and a dedicated **Alarm** tab on the Home dashboard (`/dashboard-home/alarm`).

---

## Architecture & Current Behavior

- **Alarm Entity:** `alarm_control_panel.home` (Alarmo area: `Home`)
- **Active Mode:** `armed_night` only (`exit_time: 30s`, `entry_time: 0s`, `trigger_time: 60s`)
  - **30s exit delay:** Gives you time to settle in bed and lets the Front Door auto-lock before monitoring begins.
  - **0s entry delay:** Instant trigger once armed (no countdown needed while sleeping).
  - **60s trigger time:** Short window while fine-tuning so Alarmo automatically re-arms after 1 minute.
- **Arming:** Manual each night from `/dashboard-home/alarm`.
- **Disarming:** Manual anytime, plus **unconditional auto-disarm at 7:00 AM every day**.
- **Alerting:** Currently **log-only** via Discord webhook (`rest_command.discord_alarm_log`) + HA Logbook while tuning out false positives.

---

## Alarm Dashboard Explained (`/dashboard-home/alarm`)

The **Alarm** tab lives in `/config/.storage/lovelace.dashboard_home` (right next to **Security**) and uses Home Assistant's 2-column **Sections** layout (matching the Vacation dashboard style).

### Top Badges Bar
Four live status pills pinned at the top of the tab for an instant glance before bed or in the morning:
1. **Alarm** (`alarm_control_panel.home`) — `Disarmed`, `Arming`, `Armed night`, or `Triggered`.
2. **Front Door** (`lock.aqara_smart_lock_u400`) — `Locked` / `Unlocked`.
3. **GDO Lock** (`lock.garage_garage_door_opener_lock`) — `Locked` / `Unlocked`.
4. **Garage** (`cover.garage_garage_door_opener_garage_door`) — `Closed` / `Open`.

### Left Column — Night Alarm
1. **Home Alarm (`alarm-panel` card)**
   - Shows only **Arm Night** (when disarmed) and **Disarm** (when arming/armed/triggered) — no PIN required currently.
   - If any blocking perimeter sensor (MYGGBETT door/window or Garage Door) is open, Alarmo refuses to arm and shows which sensor is open.
2. **Live Status & Readiness Card (`markdown` card)**
   - **Top line (Alarm State):** Dynamic icon & color for `Disarmed` (grey), `Arming` (amber), `Armed Night` (green), or `Triggered` (red).
   - **Second line (Perimeter Readiness):** Evaluates all 5 blocking perimeter sensors (`Patio Door`, `Suite Door`, `Garage Entry Door`, `Office Window`, `Garage Door`). Shows **Perimeter ready — all doors & windows closed** in green, or lists every currently open door/window in orange before you tap Arm.
   - **Rules Summary:** Static reminder of what happens on arm, on trigger, and at 7:00 AM.
3. **Locks & Garage (`tile` cards)**
   - **Front Door** (indigo) — manual lock/unlock toggle (`lock.aqara_smart_lock_u400`).
   - **GDO blaQ Lock** (teal) — toggles the garage opener's wireless remote/keypad lockout (`lock.garage_garage_door_opener_lock`).
   - **Garage Door** (amber) — open/close control (`cover.garage_garage_door_opener_garage_door`).

### Right Column — Monitored Sensors & Activity
1. **Monitored Sensors (`markdown` card)**
   - Two compact live tables (**Perimeter** and **Motion & Occupancy**) instead of a wall of tiles.
   - **Perimeter table:** Green check (`Closed` / `Locked`) vs red alert (`Open` / `Unlocked`) for all 6 perimeter sensors.
   - **Motion & Occupancy table:** Grey check (`Clear`) vs amber motion icon (`Detected`) for all 5 interior/garage motion sensors.
2. **Recent Activity (`logbook` card)**
   - 24-hour history of `alarm_control_panel.home`, `lock.aqara_smart_lock_u400`, and `lock.garage_garage_door_opener_lock`.

---

## Monitored Sensors (11 Total)

### Perimeter (6)

| Label | Entity ID | Type | Blocks Arming? |
| --- | --- | --- | --- |
| Patio Door | `binary_sensor.living_room_u_patio_door_door` | MYGGBETT (Matter) | Yes |
| Suite Door | `binary_sensor.living_room_u_suite_door_door` | MYGGBETT (Matter) | Yes |
| Garage Entry Door | `binary_sensor.garage_garage_door_door` | MYGGBETT (Matter) | Yes |
| Office Window | `binary_sensor.office_office_window_door` | MYGGBETT (Matter) | Yes |
| Garage Door | `binary_sensor.garage_door_open` | Template (`cover.garage_garage_door_opener_garage_door`) | Yes (`open` or `opening`) |
| Front Door Lock | `binary_sensor.front_door_unlocked` | Template (`lock.aqara_smart_lock_u400`) | No (`allow_open: true` — auto-locks during 30s exit delay) |

### Motion & Occupancy (5)

| Area | Entity ID | Sensor | Blocks Arming? |
| --- | --- | --- | --- |
| Gaming Room | `binary_sensor.lwr02_occupancy` | LWR02 mmWave Radar | No (`allow_open: true`) |
| Living Room [U] | `binary_sensor.lwr02_occupancy_2` | LWR02 mmWave Radar | No (`allow_open: true`) |
| Living Room [U] | `binary_sensor.living_room_u_upper_living_room_person_occupancy` | Fregata AI Person | No (`allow_open: true`) |
| Living Room [G] | `binary_sensor.living_room_g_lower_living_room_person_occupancy` | Fregata AI Person | No (`allow_open: true`) |
| Garage | `binary_sensor.garage_garage_door_opener_motion` | GDO blaQ PIR | No (`allow_open: true`) |

---

## Automations & Supporting Config

Defined in `/config/automations.yaml`:

1. **`alarm_arm_disarm_locks_and_discord` (Alarm — Lock Control & Discord Log)**
   - **`arming` / `armed_*`**: Locks `lock.aqara_smart_lock_u400` and `lock.garage_garage_door_opener_lock`, then posts to Discord.
   - **`disarmed`**: Unlocks `lock.garage_garage_door_opener_lock` (leaves Front Door locked) and posts to Discord.
   - **`triggered`**: Posts the Alarmo trigger and `open_sensors` attribute to Discord.
2. **`alarm_sensor_activity_discord_log` (Alarm — Sensor Activity Discord Log)**
   - Logs every individual monitored sensor activation (`to: 'on'`) to Discord and HA Logbook whenever `alarm_control_panel.home` is armed, pending, or triggered.
3. **`alarm_auto_disarm_morning` (Alarm — Auto-Disarm at 7:00 AM)**
   - Runs every day at `07:00:00` and disarms `alarm_control_panel.home` if not already `disarmed` (which also unlocks GDO blaQ and posts to Discord).

Supporting files on HAOS (`/mnt/data/supervisor/homeassistant/`):
- `secrets.yaml` — `discord_webhook_url` (same webhook as `DISCORD_WEBHOOK_URL` in Nexus `.env`).
- `configuration.yaml` — `rest_command.discord_alarm_log` POSTs JSON payloads to `!secret discord_webhook_url`.
- `templates.yaml` — Defines `binary_sensor.front_door_unlocked` and `binary_sensor.garage_door_open`.
- `.storage/alarmo.storage` — Alarmo area (`Home`), `armed_night` mode, and sensor bindings.

---

## How-To Guides (Extending the System)

### 1. Adding a New Sensor (MYGGBETT, Motion, PIR, or Camera)

1. **Add to Alarmo (UI):**
   - Open **Alarmo** in the HA sidebar → **Sensors** → select the new `binary_sensor.*`.
   - Set **Area** = `Home`, **Mode** = `Armed Night` (and `Armed Away` if enabled later).
   - **Perimeter doors/windows (MYGGBETT):** Type = `Door` or `Window`, leave *Allow open after arming* **off** (so it warns you before arming).
   - **Motion / PIR / mmWave / Fregata Person:** Type = `Motion`, turn *Allow open after arming* **on** and *Use exit delay* **on** (so walking around during the 30s exit delay doesn't block arming).
2. **Add to Discord fine-tuning log (optional while tuning):**
   - In **Settings → Automations → Alarm — Sensor Activity Discord Log**, add the new `binary_sensor.*` to the trigger's `entity_id` list.
3. **Add to the Alarm Dashboard:**
   - Edit the **Alarm** tab → edit the **Monitored Sensors** markdown card → add one tuple to `perimeter` or `motion`:
     ```jinja
     ('Back Door', 'binary_sensor.back_door_door', 'Door'),
     ```
   - *(If it's a blocking perimeter door/window, also add it to the `perimeter` list in the **Live Status & Readiness** markdown card on the left column.)*

> **Tip for auto-discovering sensors in the future:** If you add many sensors and want zero dashboard edits, assign a Home Assistant **Label** (e.g. `alarm_perimeter` and `alarm_motion`) to each sensor in **Settings → Devices & Services → Entities**, then replace the hardcoded lists in the markdown cards with `label_entities('alarm_perimeter')` and `label_entities('alarm_motion')`.

### 2. Adding a New Lock

Because Alarmo only monitors `binary_sensor` entities natively, adding a new lock takes 3 steps:

1. **Create a template `binary_sensor` in `/config/templates.yaml`:**
   ```yaml
   - name: "Back Door Unlocked"
     unique_id: back_door_unlocked
     device_class: lock
     availability: >
       {{ states('lock.back_door_lock') not in ['unknown', 'unavailable'] }}
     state: >
       {{ is_state('lock.back_door_lock', 'unlocked') }}
   ```
   Reload Template Entities (**Developer Tools → YAML → Template Entities**).
2. **Add auto-lock on arm (and optional unlock on disarm):**
   - Edit `alarm_arm_disarm_locks_and_discord` in `/config/automations.yaml` and add `lock.back_door_lock` to the `lock.lock` target under both `arming` and `armed`.
   - Leave it **out** of the `disarmed` unlock action for exterior doors (only GDO blaQ should auto-unlock on disarm).
3. **Register in Alarmo & Dashboard:**
   - Add `binary_sensor.back_door_unlocked` in Alarmo (**Type:** `Door`, **Allow open:** `on`, **Exit delay:** `on`).
   - Add a `tile` card under **Locks & Garage** and a row in the **Perimeter** markdown table on `/dashboard-home/alarm`.

### 3. Switching from Discord Log-Only to Real Alerts

Once 1–2 weeks of Discord logs confirm false positives are eliminated:

1. **Add mobile critical alerts to `alarm_arm_disarm_locks_and_discord` (under the `triggered` branch):**
   ```yaml
   - action: notify.mobile_app_ryanphone
     continue_on_error: true
     data:
       title: "🚨 Home Alarm Triggered"
       message: "Triggered by {{ state_attr('alarm_control_panel.home', 'open_sensors') }}"
       data:
         url: /dashboard-home/alarm
         push:
           sound:
             name: default
             critical: 1
             volume: 1.0
           interruption-level: critical
   - action: notify.mobile_app_pixel_10_pro_xl
     continue_on_error: true
     data:
       title: "🚨 Home Alarm Triggered"
       message: "Triggered by {{ state_attr('alarm_control_panel.home', 'open_sensors') }}"
       data:
         ttl: 0
         priority: high
         channel: alerts
         clickAction: /dashboard-home/alarm
   - action: notify.mobile_app_rene_s_pixel_10_pro_xl
     continue_on_error: true
     data:
       title: "🚨 Home Alarm Triggered"
       message: "Triggered by {{ state_attr('alarm_control_panel.home', 'open_sensors') }}"
       data:
         ttl: 0
         priority: high
         channel: alerts
         clickAction: /dashboard-home/alarm
   ```
   *(You can also configure these directly inside **Alarmo → Actions → Add Notification** instead of `automations.yaml` if you prefer managing alerts in Alarmo's UI.)*
2. **Optional deterrent actions on trigger:** Flash indoor lights (`light.eve_dimmer_switch_20ecq4101`, etc.) or sound a siren/speaker in the same `triggered` branch.
3. **Tune Alarmo timing & modes for production:**
   - Increase `armed_night` `trigger_time` from `60s` to `1800s` (30 min).
   - Remove noisy interior motion sensors (e.g. upstairs mmWave radar if midnight bathroom trips fire it) from `armed_night`, and enable `armed_away` for full-house interior motion when nobody is home.
   - Disable `alarm_sensor_activity_discord_log` once fine-tuning is complete.
   - Optionally enable a disarm PIN in **Alarmo → Codes**.

---

## Future Maintenance & Operational Notes

- **GDO blaQ Lockout Behavior:** Locking `lock.garage_garage_door_opener_lock` activates Security+ 2.0 lockout, which blocks **wireless RF remotes, outdoor keypads, and HomeLink**. The interior wall button and HA/ESPHome commands still work (safe for egress, and Tesla auto-open via HA still works if needed).
- **7:00 AM Auto-Disarm & Vacations:** Currently `alarm_auto_disarm_morning` disarms unconditionally every day at 7:00 AM. If you later enable `armed_away` for vacations, add a condition (`input_boolean.vacation_mode == 'off'` and state in `['armed_night']`) so `armed_away` stays armed while you're away.
- **Renaming the Alarmo Area:** Renaming the area in Alarmo automatically renames the entity ID (`alarm_control_panel.<area_name>`). If you ever rename `Home`, update `automations.yaml` and `/dashboard-home/alarm` to match.
- **OrbStack Restart ↔ HAVM Networking Gotcha:** If OrbStack restarts on the Mac host while `havm` is already running, macOS `vmnet` → `bridge101` routing to `192.168.50.161` can break (`ha.ryanliu6.xyz` times out even though HA is healthy locally). Fix by restarting the HAVM LaunchAgent:
  ```bash
  launchctl kickstart -k gui/$(id -u)/com.nexus.havm
  ```
- **Backups:** Both `.storage/alarmo.storage` and `.storage/lovelace.dashboard_home` are included automatically in HAOS native `.tar` backups synced to `~/Data/Config/homeassistant/backups/` and backed up by Backrest.
