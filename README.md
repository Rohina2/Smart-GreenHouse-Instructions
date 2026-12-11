# Smart Green House
A small-scale smart greenhouse kit built around a Raspberry Pi 5 that measures air temperature and soil moisture, waters and ventilates automatically, streams telemetry to AWS IoT Core every 5 s, stores it for analytics, and shows everything on a Grafana dashboard.

# Solution Overview
## Architecture
<img width="2720" height="1840" alt="smart_greenhouse_architecture_v2 (1)" src="https://github.com/user-attachments/assets/d0a1d6bc-234b-4ea3-906c-537716f0f84f" />


# List of Components
## Hardware
| Item | Price ($) |
|---|---|
| Raspberry Pi 5 Kit | 200.00 |
| ADC module | 0.00 |
| Soil moisture sensor | 0.00 |
| Temperature sensor  | 0.00 |
| 5V relay module | 0.00 |
| Water pump + tubing | 0.00 |
| Fan | 0.00 |
| Jumper wires | 0.00 |
| Breadboard | 0.00  |
| Enclosure (Greenhouse body) | 4.00 |
| Water reservoir | 1.50 |
| Soil + plant | 1.50 |

# Implementation

## 1. Sensor Implementation

The Raspberry Pi reads analog sensor values using the MCP3008 analog-to-digital converter.

### Soil Moisture Sensor

- Connected to MCP3008 channel CH0.
- Dry soil calibration value: 1021.
- Wet soil calibration value: 178.
- The raw readings are converted into a percentage between 0% and 100%.

The calibration formula is:

`((DRY_RAW - current_raw) / (DRY_RAW - WET_RAW)) * 100`

The result is limited to a range of 0% to 100%.

### Temperature Sensor

- Sensor: Adeept temperature sensor module.
- Connected to MCP3008 channel CH1.
- Temperature readings are converted into degrees Celsius.

The module is an NTC thermistor in a voltage divider. The conversion uses the thermistor formula as follows(beta = 3380, 25 °C reference):

`value = raw / 1023`

`1 / T(K) = 1 / 298.15 + (1 / 3380) * ln(1 / value - 1)`, then `°C = T(K) - 273.15`

A raw value of 0 or 1023 means a loose wire: it is reported as `SENSOR_ERROR` instead of a temperature.

## 2. Actuator Implementation

The greenhouse uses a water pump and a fan to control its environment.

### Water Pump

- Controlled through a 5V relay module.
- Relay control pin: GPIO17.
- The pump is activated through the `trigger_pump()` function.

### Fan

- Controlled through a DC motor driver.
- Forward control pin: GPIO27.
- Backward control pin: GPIO6.
- Default fan speed: 0.2.
- The fan is activated through the `trigger_fan()` function.

Both actuators use non-blocking timers to turn them off after the requested duration. Their operations are recorded using logging.

## 3. Project Files

| File | Description |
|---|---|
| `sensors.py` | Reads sensor values and converts them into usable measurements. |
| `actuators.py` | Controls the water pump and ventilation fan. |
| `test_sensors.py` | Tests soil moisture and temperature readings. |
| `test_relay.py` | Tests relay operation. |
| `test_fan.py` | Tests fan operation. |
| `config.py` | Reads all settings from environment variables. |
| `decision.py` | Decision table, pump cooldown and alarms. |
| `api.py` | REST API (`POST /pump` with `X-API-Key`). |
| `main.py` | 5 s loop, logging, starts the API. |

## 4. Sensor Calibration Values

| Sensor | Calibration / Configuration |
|---|---|
| Soil moisture | Dry: 1021 |
| Soil moisture | Wet: 178 |
| Temperature | Reference voltage: 3.3V |
| Temperature | Thermistor beta: 3380, reference 25 °C (298.15 K) |
| Temperature | Room check: about 1.59 V (raw 493) reads 23 °C |
| Temperature | MCP3008 channel: CH1 |
| Soil moisture | MCP3008 channel: CH0 |

## Wiring

The MCP3008 sits across the centre of the breadboard (notch at the top) and talks to the Pi over SPI (CE0). Pin numbers are the Pi's physical header pins as labelled on the GPIO extension board.

| From | To | Note |
|---|---|---|
| MCP3008 pin 16 (VDD) and pin 15 (VREF) | Pin 1 (3V3) | |
| MCP3008 pin 14 (AGND) and pin 9 (DGND) | Pin 6 (GND) | |
| MCP3008 pin 13 (CLK) | Pin 23 (SPISCLK, GPIO11) | SPI |
| MCP3008 pin 12 (DOUT) | Pin 21 (SPIMISO, GPIO9) | SPI |
| MCP3008 pin 11 (DIN) | Pin 19 (SPIMOSI, GPIO10) | SPI |
| MCP3008 pin 10 (CS) | Pin 24 (SPICE0, GPIO8) | SPI |
| Soil sensor VCC / GND / signal | 3V3 / GND / MCP3008 pin 1 (CH0) | |
| Thermistor VCC / GND / signal | 3V3 / GND / MCP3008 pin 2 (CH1) | |
| Relay + / − / S | Pin 2 (5V0) / Pin 9 (GND) / Pin 11 (GPIO17) | Relay is active-low (`PUMP_ACTIVE_HIGH=false`) |
| Pump | Supply + → relay COM, relay NO → pump +, pump − → supply − | NC unused |
| Fan motor module A / B | Pin 13 (GPIO27) / Pin 31 (GPIO6) | gpiozero `Motor(forward=27, backward=6)` |
| Fan motor module + / − | 5V / GND | |

## Mounting

All parts are fixed inside a clear plastic greenhouse box as shown in the picture below:

<img src="docs/img/mounting-1.jpg" alt="Greenhouse from the side" width="480"> <img src="docs/img/mounting-2.jpg" alt="Greenhouse from above" width="360">


## 5. Decision Engine, REST API and Service

### Decision table (section 4)

Every 5 s `main.py` reads both sensors, applies this table in `decision.py`, and logs one line with both reasons, for example `soil=19.2% temp=30.0C | pump=SOIL_CRITICAL/3s fan=TEMP_HOT/3s | alarms=TEMP_HIGH,SOIL_LOW`.

| Condition (checked in order) | Action | Logged reason |
|---|---|---|
| Soil sensor cannot be read | No watering | `SENSOR_ERROR` |
| Pump started less than 60 s ago (`PUMP_COOLDOWN_S`) | No watering | `COOLDOWN` |
| Soil < 25 % | Pump 3 s | `SOIL_CRITICAL` |
| Soil < 50 % | Pump 1 s | `SOIL_LOW` |
| Otherwise | No watering | `SOIL_OK` |
| Temperature sensor cannot be read | Fan off | `SENSOR_ERROR` |
| Temperature < 24 °C | Fan off | `TEMP_OK` |
| Temperature < 28 °C | Fan 2 s | `TEMP_WARM` |
| Otherwise | Fan 3 s | `TEMP_HOT` |

Alarms are edge-triggered with hysteresis and logged only when they change: `TEMP_HIGH` is raised at 27 °C and cleared at 25 °C, `SOIL_LOW` is raised below 25 % and cleared at 30 %.

## 6. AWS Cloud Implementation

### AWS IoT Core Rules

AWS IoT Core receives MQTT messages from the Raspberry Pi and processes them using two rules:
- **Raw data rule (gh_gh_0001_raw_to_s3):** Saves incoming telemetry messages to the raw S3 bucket. The S3 object key is partitioned by year, month, and day to organize the data by date.
- **Realtime rule (gh_gh_0001_realtime):** Routes incoming MQTT messages for realtime monitoring through the AWS IoT Core rules engine.

The rules allow the greenhouse data to be stored for future analysis and used by the Grafana dashboard.

### Amazon S3 Buckets

The project uses three Amazon S3 buckets to organize and store data:

- **Raw bucket (gh-0001-raw-767397954716):** Stores the original telemetry data received from AWS IoT Core.
- **Curated bucket (gh-0001-curated-767397954716):** Stores processed and deduplicated telemetry data in Parquet format.
- **Athena bucket (gh-0001-athena-767397954716):** Stores query results generated by Amazon Athena.

Block Public Access is enabled on all three buckets to prevent public access to the stored project data.


### AWS Glue Job

The AWS Glue job, gh-0001-curate, processes the raw telemetry data stored in Amazon S3.

The job:

- Reads the raw telemetry data from the raw S3 bucket.
- Removes duplicate records.
- Converts the processed data into Parquet format.
- Writes the curated data to the curated S3 bucket.

The job can be started on demand when new data needs to be processed.

### Amazon Athena Queries

Amazon Athena is used to query the curated greenhouse data stored in the S3 bucket. 

Athena supports analysis of greenhouse readings, including:

- Retrieving temperature and soil moisture readings.
- Calculating hourly averages.
- Reviewing historical sensor data.

The queries are used to analyze stored telemetry data without managing a separate database server.


### Grafana Dashboard

Grafana runs on an Amazon EC2 instance and provides a dashboard for monitoring the greenhouse.

The dashboard uses:

- **MQTT data source:** Displays realtime greenhouse readings and system status.
- **Athena data source:** Displays historical and aggregated data from the curated S3 data.

The dashboard includes panels for temperature, soil moisture, fan status, pump status, sensor history, and daily actuator runtime.

### Settings

All settings come from environment variables (`config.py`). On the Pi they live in `/etc/greenhouse/greenhouse.env` (owned by root, `chmod 600`, never committed). `edge/greenhouse.env.example` lists every variable with its default.

### How to run the Pi code

```bash
sudo raspi-config nonint do_spi 0 && sudo reboot      # once: enable SPI
git clone <repo-url> && cd Smart-GreenHouse/edge
bash install.sh                  # venv, env file with a random API_KEY, systemd service enabled at boot
journalctl -u greenhouse -f      # live log with every action and its reason
sudo systemctl restart greenhouse
```

The service refuses to start without `API_KEY`, and `Restart=always` brings it back after a crash or after 10 failed cycles in a row.

Unit tests (no Pi needed): `cd edge && python -m pytest -q`.

### REST API (port 8080)

| Request | Result |
|---|---|
| `GET /health` | 200 with pump state and active alarms |
| `POST /pump` with header `X-API-Key` and body `{"seconds": 2}` | 200, pump runs (reason `MANUAL_API`) |
| `POST /pump` without the key or with a wrong key | 401 |
| `POST /pump` while the pump is running | 409 |
| `POST /pump` with `seconds` outside 1–3 | 422 |

```bash
curl -i -X POST http://<pi-ip>:8080/pump -H "X-API-Key: <API_KEY>" -H "Content-Type: application/json" -d '{"seconds": 2}'
curl -i -X POST http://<pi-ip>:8080/pump -H "Content-Type: application/json" -d '{"seconds": 2}'
```

## 6. Cloud: AWS IoT Core and data pipeline (Deliverable 3)

All cloud resources live in one AWS account (region `us-east-1`) and are created by the CloudFormation stack `smart-greenhouse` (`cloud/cloudformation/greenhouse-stack.yaml`), parameterised by `DeviceId` = `gh-0001`.

### MQTT from the Pi

The Pi connects to AWS IoT Core over MQTT with TLS on port 8883, using client ID `gh-0001` and its own device certificate (`edge/greenhouse/mqtt_client.py`). Every 5 s `main.py` publishes one telemetry message with the readings and the decisions. Alarm changes are published once, when they happen. If the cloud is unreachable, watering and the fan keep working locally.

| Topic | Published by | Content |
|---|---|---|
| `gh/gh-0001/telemetry` | Pi, every 5 s | readings, pump/fan decisions and reasons, active alarms |
| `gh/gh-0001/status` | Pi, on alarm change | `TEMP_HIGH` / `SOIL_LOW` `RAISED` or `CLEARED` |
| `gh/gh-0001/realtime` | IoT rule (republish of telemetry) | same as telemetry, read by Grafana |

Telemetry example:

```json
{"device_id": "gh-0001", "ts": "2026-12-07T21:10:38.936+00:00", "soil_pct": 40.2, "temp_c": 23.1,
 "pump_s": 1.0, "pump_reason": "SOIL_LOW", "fan_s": 0.0, "fan_reason": "TEMP_OK", "alarms": []}
```

Status example:

```json
{"device_id": "gh-0001", "ts": "2026-12-07T22:10:05.004+00:00", "alarm": "TEMP_HIGH", "state": "RAISED", "temp_c": 27.3, "soil_pct": 41.0}
```

Alarms are edge-triggered with hysteresis: `TEMP_HIGH` is raised at 27 °C or more and cleared at 25 °C or less; `SOIL_LOW` is raised below 25 % and cleared at 30 % or more.

### Pi setup for MQTT

| Item | Location on the Pi | In Git? |
|---|---|---|
| Device certificate, private key, Amazon Root CA 1 | `certs/aws_client.crt`, `certs/aws_private.key` (chmod 600), `certs/aws_root.pem` | No (`.gitignore`) |
| Settings incl. `MQTT_ENDPOINT`, `CA_PATH`, `CERT_PATH`, `KEY_PATH` | `greenhouse.env` | No (`.gitignore`) |
| Path the service reads | `/etc/greenhouse/greenhouse.env` and `/etc/greenhouse/certs/` (links to the two items above) | No |
| Template with every variable | `edge/greenhouse.env.example` | Yes |

`bash edge/install.sh` creates the env file and the certs folder, installs the service and warns if the MQTT endpoint or a certificate file is missing. Certificate paths must be absolute.

### IoT rules (`iot/rules.sql`)

| Rule | SQL | Action |
|---|---|---|
| `gh_gh_0001_raw_to_s3` | `SELECT *, timestamp() AS ingest_timestamp, newuuid() AS record_id FROM 'gh/gh-0001/telemetry'` | S3 key `raw/telemetry/year=YYYY/month=MM/day=DD/<uuid>.json` built with `parse_time()` and `newuuid()` |
| `gh_gh_0001_realtime` | `SELECT * FROM 'gh/gh-0001/telemetry'` | Republish to `gh/gh-0001/realtime` |

### IoT policies (least privilege)

| Policy | Attached to | Allows |
|---|---|---|
| `gh-0001-pi-publish-policy` | the Pi's certificate | connect as `gh-0001`; publish to `telemetry` and `status` only |
| `gh-0001-grafana-subscribe-policy` | the Grafana certificate | connect as `gh-0001-grafana`; subscribe and receive on `realtime` and `status` only; no publish |

The permissive test policy used during development was removed.

### S3, Glue and Athena

| Resource | Name / setting |
|---|---|
| Buckets (Block Public Access on, encrypted) | `gh-0001-raw-<account-id>`, `gh-0001-curated-<account-id>`, `gh-0001-athena-<account-id>` |
| Glue job | `gh-0001-curate` (`glue/curate.py`): Glue 4.0, G.1X × 2 workers, 10 min timeout, job bookmarks enabled |
| Output | typed Parquet in `curated/telemetry/year=/month=/day=/`, deduplicated on `(device_id, ts)` |
| Nightly schedule | trigger `gh-0001-nightly`, `cron(0 5 * * ? *)` = 00:00 Toronto time |
| Catalog | crawler `gh-0001-curated-crawler` (`cron(30 5 * * ? *)`), database `gh_gh_0001`, table `gh_0001_telemetry` |
| Athena | workgroup `gh_gh_0001`, queries in `sql/athena_queries.sql` |

### Screenshots

| What | Image |
|---|---|
| MQTT test client: telemetry and a status message | ![MQTT test client](docs/img/d3-mqtt-test-client.png) |
| Raw JSON files in S3 by date | ![S3 raw](docs/img/d3-s3-raw.png) |
| Glue job run succeeded | ![Glue run](docs/img/d3-glue-run.png) |
| Athena query on the curated table | ![Athena](docs/img/d3-athena.png) |
| Nightly trigger activated | ![Trigger](docs/img/d3-glue-trigger.png) |
| Nightly runs on Dec 8, 9 and 10 | ![Nightly runs](docs/img/d3-glue-nightly-runs.png) |


# Screenshots
## Grafana Dashboard Mockup
<img width="1536" height="2408" alt="grafana dashboard mockup" src="https://github.com/user-attachments/assets/895d4e2b-c7e3-4ef1-ab7d-7558a308b119" />

## IOT Rule SQL
<img width="522" height="147" alt="IOT rule SQL" src="https://github.com/user-attachments/assets/5cf0e65b-5a60-4801-b42e-a920b3e82393" />

## S3 Buckets
<img width="977" height="175" alt="S3 Buckets" src="https://github.com/user-attachments/assets/e7f426d4-5e4a-43bf-96e1-3fc00575bdf2" />

## Glue Job
<img width="910" height="400" alt="glue job" src="https://github.com/user-attachments/assets/5c6f4f0c-8175-455c-8d45-e030203abc90" />

## Athena query result
<img width="1372" height="447" alt="Athena" src="https://github.com/user-attachments/assets/26d33f37-74e2-46e9-84eb-53dd93d912d1" />


# Troubleshooting and Known Limitations

- `/dev/spidev0.0` missing: enable SPI with `sudo raspi-config nonint do_spi 0` and reboot.
- Every reading 0 or 1023: check the MCP3008 power, ground and SPI wires.
- Temperature falls when the thermistor is warmed: the divider is the other way round; use `math.log(1 / (1 / value - 1))` in `calculate_temperature()`.
- Pump runs when it should be off: change `PUMP_ACTIVE_HIGH` in `/etc/greenhouse/greenhouse.env` and restart the service.
- Fan does not turn: raise `FAN_SPEED` (for example `0.6`); 0.2 may be too low to start the motor.
- `GPIO busy` when running a test script: stop the service first with `sudo systemctl stop greenhouse`.
- Resistive soil probes corrode over time; calibration should be repeated if readings drift.

# License and Credits

## License

This project was developed for academic purposes as part of the Smart Greenhouse project at Champlain College.

## Credits

- Champlain College for providing the sensors used in the project.
- Raspberry Pi and Python documentation for hardware and software guidance.
- AWS documentation for AWS IoT Core, S3, Glue, Athena, and EC2 implementation guidance.
- Grafana documentation for dashboard configuration and data source setup.
