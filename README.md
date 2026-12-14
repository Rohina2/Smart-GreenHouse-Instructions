# RD Smart GreenHouse

<img src="docs/img/logo.png" alt="RD Smart GreenHouse logo: a greenhouse with a sprout and the sun" width="140">

A small-scale smart greenhouse kit built around a Raspberry Pi 5 that measures air temperature and soil moisture, waters and ventilates automatically, streams telemetry to AWS IoT Core every 5 s, stores it for analytics, and shows everything on a Grafana dashboard.

**Bringing a new unit online?** Follow [Provision a New Unit](#provision-a-new-unit). It needs only the Device ID printed on the box.

# Solution Overview
## Architecture
<img width="2720" height="1840" alt="smart_greenhouse_architecture_v2 (1)" src="https://github.com/user-attachments/assets/d0a1d6bc-234b-4ea3-906c-537716f0f84f" />


# List of Components
## Hardware
Prices in CAD. Items marked *est.* were supplied by Champlain College; their price is an estimated retail price.

| Item | Price ($) |
|---|---|
| Raspberry Pi 5 Kit | 200.00 |
| ADC module (MCP3008) | 6.00 *est.* |
| Soil moisture sensor | 4.00 *est.* |
| Temperature sensor (Adeept NTC thermistor module) | 3.00 *est.* |
| 5V relay module | 4.00 *est.* |
| Water pump + tubing | 8.00 *est.* |
| Fan + DC motor driver module | 8.00 *est.* |
| Jumper wires | 5.00 *est.* |
| Breadboard | 6.00 *est.* |
| Enclosure (Greenhouse body) | 4.00 |
| Water reservoir | 1.50 |
| Soil + plant | 1.50 |
| **Total** | **251.00** |

## Services and Accounts

| Service / account | Used for |
|---|---|
| AWS Academy Learner Lab account | Hosts every cloud resource. The stack reuses its `LabRole`, `LabInstanceProfile` and `vockey` key pair. |
| AWS CloudFormation | Creates the whole per-unit stack from the Device ID |
| AWS IoT Core | Device registry, X.509 certificates, least-privilege policies, MQTT broker and rules |
| Amazon S3 | Raw, curated and Athena-results buckets |
| AWS Glue | Spark job (raw JSON to Parquet), nightly trigger, crawler and Data Catalog |
| Amazon Athena | SQL on the curated data, for history panels |
| Amazon EC2 + Elastic IP | Grafana server |
| Grafana OSS (Athena and MQTT plugins) | Dashboard, alarms and the "Water now" button |
| GitHub | Repository, Git Flow and pull requests; the teacher is a collaborator |

# Product Identity

**RD Smart GreenHouse** is our team's product name. The logo, a greenhouse sheltering a sprout under the sun, is our own design (`docs/img/logo.svg`; the original sketch is `docs/img/logo-original.jpg`).

| Device label (90 x 50 mm, on the greenhouse) | Quick-start card (one page, US Letter) |
|---|---|
| <img src="docs/product/label-gh-0001.png" alt="Device label gh-0001" width="360"> | <img src="docs/product/quick-start-gh-0001.png" alt="Quick-start card gh-0001" width="360"> |
| [label-gh-0001.pdf](docs/product/label-gh-0001.pdf) | [quick-start-gh-0001.pdf](docs/product/quick-start-gh-0001.pdf) |

The quick-start card shows what the kit does, the Device ID with a QR code to our set-up guide (`https://github.com/Rohina2/Smart-GreenHouse-Instructions`), the box contents, safety checks before powering on, the five steps (place the unit, fill the reservoir to the marked line, plug in both adapters, provision it from the README, open the dashboard) and how the unit works on its own (control rules, cooldown, alarms).

To print the label and card for another unit:

```bash
pip install "qrcode[pil]" reportlab svglib
python docs/product/make_print_materials.py --device-id gh-0042
```

Print the PDFs at 100 % (no "fit to page").

# Provision a New Unit

Every unit ships with a Device ID printed on its label (for example `gh-0042`). One CloudFormation stack, driven only by that ID, creates everything in the cloud: the IoT thing, both IoT policies (attached to the certificates for you), the IoT rules, the three S3 buckets, the Glue job, its nightly trigger and crawler, the Athena workgroup and the Grafana server.

**You need:**
- An AWS Academy Learner Lab account. The stack reuses its `LabRole`, `LabInstanceProfile` and `vockey` key pair. Region `us-east-1`.
- Access to this GitHub repository (it is private).
- The unit: a Raspberry Pi with Raspberry Pi OS and network access, plus the greenhouse.
- A computer on the same network as the Pi, to open the dashboard.

> **Where each step runs**
> - **Steps 1 to 5: AWS CloudShell.** In the AWS console, click the `>_` icon at the top. CloudShell already has the `aws` command and is signed in to your account. The commands do not work in an ordinary terminal or on the Pi.
> - **Steps 6 and 7: on the Pi.**
> - **Step 8: in your browser**, except 8.3, which runs in CloudShell. Each command block in step 8 says where it runs.

## 1. Get the code into CloudShell and set the Device ID

1. **Download the code.** On this repository's GitHub page, check that the branch selector (top left) shows **`main`**, then click **Code > Download ZIP**. This saves `Smart-GreenHouse-main.zip` on your computer.
2. **Upload it to CloudShell.** In CloudShell, choose **Actions > Upload file** and pick that ZIP. It lands in your CloudShell home folder.
3. **Unzip it and set the Device ID:**

```bash
cd ~ && unzip -q -o Smart-GreenHouse-main.zip && cd Smart-GreenHouse-main
DEVICE_ID=gh-0042            # <-- the ID printed on the label of the unit
STACK="greenhouse-$DEVICE_ID"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

The ID may use lowercase letters, digits and hyphens (up to 32 characters). Every resource name is derived from it.

CloudShell closes after about 20 minutes without activity, and its variables are lost. Your files stay. If that happens, run the four lines above again before you continue.

## 2. Create the two device certificates

One for the Pi, one for Grafana. Each gets its own least-privilege policy in step 3.

```bash
mkdir -p ~/certs-$DEVICE_ID
aws iot create-keys-and-certificate --set-as-active \
  --certificate-pem-outfile ~/certs-$DEVICE_ID/pi.crt \
  --private-key-outfile ~/certs-$DEVICE_ID/pi.key \
  --query certificateArn --output text > ~/certs-$DEVICE_ID/pi.arn
aws iot create-keys-and-certificate --set-as-active \
  --certificate-pem-outfile ~/certs-$DEVICE_ID/grafana.crt \
  --private-key-outfile ~/certs-$DEVICE_ID/grafana.key \
  --query certificateArn --output text > ~/certs-$DEVICE_ID/grafana.arn
curl -sS -o ~/certs-$DEVICE_ID/AmazonRootCA1.pem https://www.amazontrust.com/repository/AmazonRootCA1.pem
```

The private keys cannot be downloaded again later. Keep this folder until step 6, and never commit these files.

## 3. Deploy the stack

**a. Fill in your two values.** Replace `FILL-ME-IN` between the quotes; keep the quotes.

```bash
cd ~/Smart-GreenHouse-main

# Public IP of YOUR computer, for example 203.0.113.25 (no /32).
# Open https://checkip.amazonaws.com in the browser of your computer (not in CloudShell).
MY_IP='FILL-ME-IN'

# Grafana admin password: at least 12 characters, only letters, digits and ! @ # % + = _ -
GRAFANA_PASSWORD='FILL-ME-IN'
```

Each value must start and end with `'`. If a quote is missing, bash shows a `>` prompt and waits: press **Ctrl+C**, then type the line again.

**b. Look up the network and check everything.** Copy as is:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query 'Vpcs[0].VpcId' --output text)
SUBNET_ID=$(aws ec2 describe-subnets \
  --filters Name=vpc-id,Values=$VPC_ID Name=availability-zone,Values=us-east-1a \
  --query 'Subnets[0].SubnetId' --output text)

ls cloud/cloudformation/greenhouse-stack.yaml ~/certs-$DEVICE_ID/pi.arn ~/certs-$DEVICE_ID/grafana.arn
MY_IP=$(echo "${MY_IP%%/*}" | tr -d ' ')   # accepts 203.0.113.25 or 203.0.113.25/32
echo "ID=$DEVICE_ID  STACK=$STACK  VPC=$VPC_ID  SUBNET=$SUBNET_ID  IP=$MY_IP"
[[ $MY_IP =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] && [ "$GRAFANA_PASSWORD" != FILL-ME-IN ] && [ ${#GRAFANA_PASSWORD} -ge 12 ] \
  && echo "OK: ready to deploy" || echo "STOP: fill in MY_IP (like 203.0.113.25) and GRAFANA_PASSWORD (12+ characters) in step a"
```

Continue only if:
- `ls` lists the three files.
- `echo` shows a value after every `=`.
- The last line says `OK: ready to deploy`.

If something is empty, CloudShell has probably restarted: run step 1's lines again, then this step. Do not repeat step 2: its files are still in `~/certs-<DeviceId>/`.

**c. Deploy.** Copy as is:

```bash
aws cloudformation deploy --stack-name "$STACK" \
  --template-file cloud/cloudformation/greenhouse-stack.yaml \
  --parameter-overrides \
    DeviceId="$DEVICE_ID" \
    PiCertificateArn="$(cat ~/certs-$DEVICE_ID/pi.arn)" \
    GrafanaCertificateArn="$(cat ~/certs-$DEVICE_ID/grafana.arn)" \
    VpcId="$VPC_ID" PublicSubnetId="$SUBNET_ID" \
    SshAllowedCidr="$MY_IP/32" GrafanaAllowedCidr="$MY_IP/32" \
    GrafanaAdminPassword="$GRAFANA_PASSWORD"
```

It takes about 5 minutes and ends with `Successfully created/updated stack`. Grafana keeps installing for a few more minutes after that.

Passing the two certificate ARNs is what attaches the right policies:

| Certificate | Policy (created by the stack) | Allows |
|---|---|---|
| Pi | `<DeviceId>-pi-publish-policy` | connect as `<DeviceId>`; publish to `gh/<DeviceId>/telemetry` and `/status` only |
| Grafana | `<DeviceId>-grafana-subscribe-policy` | connect as `<DeviceId>-grafana`; subscribe and receive on `gh/<DeviceId>/realtime` and `/status` only |

Do not attach any policy from the `iot/` folder by hand. Those files are reference copies.

## 4. Upload the Glue script

The nightly job reads its script from the raw bucket the stack just created:

```bash
aws s3 cp cloud/glue/curate.py s3://$DEVICE_ID-raw-$ACCOUNT/scripts/curate.py
```

## 5. Prepare the Pi's files and note the Grafana URL

**a. Pack everything the Pi needs into one file.** That is its certificate, its private key, the Amazon root certificate and the MQTT endpoint. Copy as is:

```bash
cd ~
aws iot describe-endpoint --endpoint-type iot:Data-ATS \
  --query endpointAddress --output text > certs-$DEVICE_ID/endpoint.txt
tar czf pi-files-$DEVICE_ID.tar.gz -C certs-$DEVICE_ID pi.crt pi.key AmazonRootCA1.pem endpoint.txt
echo "Download this file: $HOME/pi-files-$DEVICE_ID.tar.gz"
aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='GrafanaUrl'].OutputValue" --output text
```

The last line prints the **Grafana URL**. Note it for step 8.

**b. Download it.** In CloudShell, choose **Actions > Download file**. Paste the full path printed after `Download this file:`, for example `/home/cloudshell-user/pi-files-gh-0042.tar.gz`, then click **Download**.

**c. Put it on the Pi,** in the Pi user's `Downloads` folder. Choose one:
- **Easiest:** do steps 1 to 5 in a web browser **on the Pi itself** (its desktop, or through VNC). The download then lands straight in `~/Downloads` on the Pi.
- **From another computer:** copy it over the network with `scp`.

  > **Path reminder:** run `scp` **on the computer that downloaded the file**, not on the Pi or in CloudShell. The command copies it:
  > - **from** that computer's Downloads folder: `C:\Users\<you>\Downloads` on Windows, `~/Downloads` on macOS and Linux;
  > - **to** the Pi's Downloads folder: `/home/<pi-user>/Downloads`, which `:Downloads/` at the end of the command means.
  >
  > Give the **full path** of the file, as below. Typing only `pi-files-...tar.gz` fails with `No such file`, unless the terminal is already in the Downloads folder.

  Replace `<DeviceId>`, `<pi-user>` (run `whoami` on the Pi) and `<pi-ip>` (run `hostname -I` on the Pi), then run the line for your system:
  ```powershell
  # Windows (PowerShell)
  scp $HOME\Downloads\pi-files-<DeviceId>.tar.gz <pi-user>@<pi-ip>:Downloads/
  # for example: scp $HOME\Downloads\pi-files-gh-0042.tar.gz pi@192.168.1.50:Downloads/
  ```
  ```bash
  # macOS or Linux (Terminal)
  scp ~/Downloads/pi-files-<DeviceId>.tar.gz <pi-user>@<pi-ip>:Downloads/
  # for example: scp ~/Downloads/pi-files-gh-0042.tar.gz pi@192.168.1.50:Downloads/
  ```
  It asks for the Pi user's password.

  If it still says `No such file`, list what the browser saved (`dir $HOME\Downloads\pi-files*` on Windows, `ls ~/Downloads/pi-files*` on macOS or Linux). Browsers sometimes add ` (1)` to the name.

The file contains the Pi's private key. Keep it private, and delete it once step 6 is done.

## 6. Set up the Pi

On a new Pi, enable SPI once and install the service:

```bash
sudo raspi-config nonint do_spi 0 && sudo reboot
git clone https://github.com/Rohina2/Smart-GreenHouse && cd Smart-GreenHouse/edge
bash install.sh          # creates the env file with a random API key
```

Then, on any Pi (new or already running), install the file from step 5.

> **Path reminder:** run these commands **in a terminal on the Pi**, not in CloudShell or on your computer. The file from step 5 must be at:
>
> `~/Downloads/pi-files-<DeviceId>.tar.gz`
>
> That is `/home/<pi-user>/Downloads/` on the Pi, for example `/home/pi/Downloads/pi-files-gh-0042.tar.gz` if the Pi user is `pi`. Run `whoami` on the Pi to see yours.

**a. Check that the file is there.** Set `DEVICE_ID` to the same ID as in step 1:

```bash
DEVICE_ID=gh-0042            # <-- the same ID as in step 1
ls -l ~/Downloads/pi-files-$DEVICE_ID.tar.gz
```

Continue only if `ls` lists the file.
- If it says `No such file or directory`, the file is not in the right place: repeat step 5c.
- If it was saved under another name (for example with ` (1)`), rename it with `mv`.

**b. Install it.** Copy the whole block as is, from `(` to `)`. It stops at the first error, and then nothing is deleted, so you can fix the problem and run it again.

```bash
( set -e
  cd ~/Downloads && mkdir -p pi-files && tar xzf pi-files-$DEVICE_ID.tar.gz -C pi-files

  cp pi-files/pi.crt             /etc/greenhouse/certs/aws_client.crt
  cp pi-files/pi.key             /etc/greenhouse/certs/aws_private.key
  cp pi-files/AmazonRootCA1.pem  /etc/greenhouse/certs/aws_root.pem
  chmod 600 /etc/greenhouse/certs/*

  # /etc/greenhouse belongs to root, hence sudo; --follow-symlinks keeps a linked env file as a link
  sudo sed -i --follow-symlinks \
       -e "s|^DEVICE_ID=.*|DEVICE_ID=$DEVICE_ID|" \
       -e "s|^MQTT_ENDPOINT=.*|MQTT_ENDPOINT=$(cat pi-files/endpoint.txt)|" \
       -e "s|^TOPIC_|#TOPIC_|" /etc/greenhouse/greenhouse.env
  sudo systemctl restart greenhouse

  rm -rf pi-files pi-files-$DEVICE_ID.tar.gz   # the key is now installed; remove the copies
  echo "OK: the Pi now runs as $DEVICE_ID"
)
```

If it stops, the last lines show why. The most common cause is that the file is not in `~/Downloads` (see 6a).

The topics are built from `DEVICE_ID`, so leave `TOPIC_*` unset: the `sed` line comments them out.

Finally, note two values for the dashboard's "Water now" button in step 8:

```bash
grep '^API_KEY=' /etc/greenhouse/greenhouse.env   # the Pi's API key (keep it private)
hostname -I                                       # the Pi's IP address (first value)
```

## 7. Check that it works

On the Pi, run `journalctl -u greenhouse -f`. You should see one `MQTT connected: Success` and then a reading every 5 s, with no `MQTT disconnected` or `not sent (rc=4)` lines.

If it keeps connecting and disconnecting, the certificate's policy does not match what the Pi does. Check that `DEVICE_ID` on the Pi equals the stack's `DeviceId`, and that step 3 was given `PiCertificateArn`.

Then, in CloudShell:

```bash
aws s3 ls s3://$DEVICE_ID-raw-$ACCOUNT/raw/telemetry/ --recursive | tail -3   # new files every 5 s
aws glue start-job-run --job-name $DEVICE_ID-curate                         # first curated data (about 2 min)
aws glue start-crawler --name $DEVICE_ID-curated-crawler                    # after the job succeeds
```

Once the crawler is done (about 1 minute), print the exact Athena names for this unit. Copy as is:

```bash
aws glue get-crawler --name $DEVICE_ID-curated-crawler --query 'Crawler.[State,LastCrawl.Status]' --output text   # wait for: READY  SUCCEEDED
ID_=${DEVICE_ID//-/_}
echo "Workgroup: gh_$ID_   Database: gh_$ID_   Table: ${ID_}_telemetry"
echo "Query:     SELECT * FROM ${ID_}_telemetry ORDER BY ts DESC LIMIT 20;"
aws glue get-tables --database-name gh_$ID_ --query 'TableList[].Name' --output text   # must list the table
```

For `gh-0042`, that prints workgroup and database `gh_gh_0042` and table `gh_0042_telemetry`. Only the database and workgroup get the extra `gh_`.

In the Athena console, choose that workgroup and database, then run the printed query. From then on, the nightly trigger runs the job at 00:00 every night.

## 8. Open the dashboard

The stack has already created both data sources: **Athena** (ready to use) and **MQTT** (needs the endpoint and certificates). The dashboard file connects to them by their fixed UIDs, `greenhouse-athena` and `greenhouse-mqtt`, so do not delete and re-create them.

1. **Sign in.** Open the Grafana URL from step 5 and sign in as `admin` with the password from step 3.
2. **Finish the MQTT data source the stack created.** Do **not** add a new one: the dashboard only uses this one, through its ID `greenhouse-mqtt`. Open it at:

   `http://<grafana-ip>:3000/connections/datasources/edit/greenhouse-mqtt`

   (Or go to **Connections > Data sources** and click the one named **MQTT**.) Then fill in:
   - **URI:** `tls://<endpoint>:8883`. Get the endpoint with `cat ~/certs-$DEVICE_ID/endpoint.txt` (🖥️ CloudShell).
   - **Client ID:** `<DeviceId>-grafana`, for example `gh-0042-grafana`. It must be exactly this: AWS IoT refuses any other ID and closes the connection.
   - **TLS client auth:** on. Paste in the three certificate texts. To get them, print each one and copy everything from `-----BEGIN` to `-----END ...-----` included. 🖥️ **Run in: CloudShell**
     ```bash
     cat ~/certs-$DEVICE_ID/grafana.crt          # -> Client certificate
     cat ~/certs-$DEVICE_ID/grafana.key          # -> Client key
     cat ~/certs-$DEVICE_ID/AmazonRootCA1.pem    # -> CA certificate
     ```

   Then click **Save & test**.
3. **Make this unit's copy of the dashboard.** `cloud/grafana/dashboard.json` is a template. Fill in the Pi's address and API key from step 6. Steps a, b and c run in **CloudShell**, in the project folder from step 1.

   **Didn't note the Pi's IP or API key in step 6?** Get them again. 🍓 **Run in: a terminal on the Pi**
   ```bash
   hostname -I | awk '{print "PI_IP:   " $1}'                              # the Pi's IP address
   grep '^API_KEY=' /etc/greenhouse/greenhouse.env | sed 's/^/API_KEY: /'   # the Pi's API key (keep it private)
   ```
   Or from another computer on the same network, reach the Pi by its name instead of its IP (`hostname` on the Pi shows the name). 💻 **Run in: a terminal on your computer**
   ```bash
   ssh <pi-user>@<pi-name>.local "hostname -I; grep '^API_KEY=' /etc/greenhouse/greenhouse.env"
   ```

   **a. Fill in.** 🖥️ **Run in: CloudShell.** Replace `FILL-ME-IN` between the quotes; keep the quotes. In the first line, use the project folder from step 1 if yours has another name. `ls -d ~/*/cloud ~/*/*/cloud` finds it.
   ```bash
   cd ~/Smart-GreenHouse-main

   # IP of the Pi: first value of hostname -I on the Pi, for example 192.168.1.50
   PI_IP='FILL-ME-IN'

   # API key of the Pi: the text after API_KEY= (step 6, or the lookup above)
   API_KEY='FILL-ME-IN'
   ```
   Each value must start and end with `'`. If a quote is missing, bash shows a `>` prompt and waits: press **Ctrl+C**, then type the line again.

   **b. Check the values.** 🖥️ **Run in: CloudShell.** Copy as is. You can run this block again at any time:
   ```bash
   PI_IP=$(echo "$PI_IP" | sed -E 's#^https?://##; s#[:/].*##' | tr -d ' ')   # also accepts http://192.168.1.50:8080
   API_KEY=$(echo "$API_KEY" | sed 's/^API_KEY=//' | tr -d ' ')            # also accepts the whole API_KEY=... line
   BAD=0
   [ -n "$DEVICE_ID" ] && echo "ok     Device ID:  $DEVICE_ID" \
     || { echo "WRONG  Device ID is empty: CloudShell restarted, set DEVICE_ID again (step 1)"; BAD=1; }
   [[ $PI_IP =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] && echo "ok     Pi address: http://$PI_IP:8080" \
     || { echo "WRONG  PI_IP is '$PI_IP': set it again in step a"; BAD=1; }
   [ "$API_KEY" != FILL-ME-IN ] && [ ${#API_KEY} -ge 16 ] && echo "ok     API key:    ${API_KEY:0:4}... (${#API_KEY} characters)" \
     || { echo "WRONG  API_KEY is missing or too short (${#API_KEY} characters): set it again in step a"; BAD=1; }
   [[ ! $API_KEY =~ ^(REPLACE|put-a-long) ]] \
     || { echo "WRONG  API_KEY is a placeholder: make a real key on the Pi (below), then step a"; BAD=1; }
   [ -f cloud/grafana/dashboard.json ] && echo "ok     Template:   $PWD/cloud/grafana/dashboard.json" \
     || { echo "WRONG  Not in the project folder: cd into it (step a, first line)"; BAD=1; }
   [ $BAD = 0 ] && echo "OK: values look right" || echo "STOP: fix the WRONG lines above, then run this block again"
   ```
   Continue only if the last line says `OK: values look right` and the Device ID and Pi address are the ones you expect. Otherwise each `WRONG` line says what to fix. The API key from `install.sh` is 48 characters long.

   If the API key is a placeholder (it starts with `REPLACE` or `put-a-long`), the Pi was never given a real key. Make one, then use it in step a. 🍓 **Run in: a terminal on the Pi**
   ```bash
   sudo sed -i --follow-symlinks "s|^API_KEY=.*|API_KEY=$(openssl rand -hex 24)|" /etc/greenhouse/greenhouse.env
   sudo systemctl restart greenhouse
   grep '^API_KEY=' /etc/greenhouse/greenhouse.env
   ```

   **c. Make the file and check it.** 🖥️ **Run in: CloudShell.** Copy as is:
   ```bash
   sed -e "s/gh-0001/$DEVICE_ID/g" -e "s/gh_0001/${DEVICE_ID//-/_}/g" \
       -e "s|__PI_ADDRESS__|http://$PI_IP:8080|" -e "s|__API_KEY__|$API_KEY|" \
       cloud/grafana/dashboard.json > ~/dashboard-$DEVICE_ID.json
   grep -o '__[A-Z_]*__' ~/dashboard-$DEVICE_ID.json | sort -u          # must print nothing
   grep -o '"endpoint": "[^"]*"' ~/dashboard-$DEVICE_ID.json            # the "Water now" target
   grep -o "gh/$DEVICE_ID/realtime" ~/dashboard-$DEVICE_ID.json | sort -u   # the real-time topic
   python3 -m json.tool ~/dashboard-$DEVICE_ID.json > /dev/null \
     && echo "OK: download this file: $HOME/dashboard-$DEVICE_ID.json"
   ```
   Download the printed file with **Actions > Download file**. It contains the API key: never commit it.
4. **Import it.** Go to **Dashboards > New > Import** and upload that file. Every panel connects on its own.
5. **Try "Water now".** Pick the duration in the **Water now: seconds** selector at the top of the dashboard (1, 2 or 3 s, default 3), then click the button. The button sends its request from your browser, so the computer viewing the dashboard must be on the same network as the Pi. A success message appears and the Pi's log shows `MANUAL_API`. Within 5 s, the **Last watering request** panel next to the button shows the result: `ACCEPTED: 3 s at …`, or `REFUSED: …` with the reason. The pump refuses a new run while it is running, and for 60 s after it started (the cooldown); Grafana then also shows a generic "An error has occurred".
6. **Add a Viewer account** for anyone who only needs to look: **Administration > Users > New user**, role Viewer. Send the credentials privately.

## Updating an existing unit's stack without replacing Grafana

`GrafanaAmiId` defaults to the latest Amazon Linux 2023 image. When that image changes, a stack update replaces the Grafana server, and its dashboards and users are lost. To keep a live server:

1. **Pin its current image in an SSM parameter:**
   ```bash
   aws ssm put-parameter --name /greenhouse/<DeviceId>/grafana-ami --type String \
     --data-type aws:ec2:image --value <current-ami-id>
   ```
2. **Update through a change set.** Pass `GrafanaAmiId=/greenhouse/<DeviceId>/grafana-ami` and `UsePreviousValue=true` for every other parameter.
3. **Check the change set before running it.** `GrafanaInstance` may be listed as **Modify**: its startup script changed, so the server stops and restarts for a minute and keeps its disk, dashboards and IP. Do not run the change set if `GrafanaInstance` shows **Replacement: True**.

A startup script runs only on a server's first boot. An existing server therefore keeps its current data sources, and the dashboard already on it keeps working.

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
| `edge/greenhouse/sensors.py` | Reads sensor values and converts them into usable measurements. |
| `edge/greenhouse/actuators.py` | Controls the water pump and ventilation fan. |
| `edge/greenhouse/config.py` | Reads all settings from environment variables. |
| `edge/greenhouse/decision.py` | Decision table, pump cooldown and alarms. |
| `edge/greenhouse/api.py` | REST API (`POST /pump` with `X-API-Key`). |
| `edge/greenhouse/mqtt_client.py` | MQTT over TLS to AWS IoT Core (publish only). |
| `edge/greenhouse/main.py` | 5 s loop, logging, publishing, starts the API. |
| `edge/tests/test_decision_api.py` | Unit tests for decisions, alarms, API, settings and telemetry (no Pi needed). |
| `edge/tests/test_sensors.py`, `test_relay.py`, `test_fan.py` | Hardware checks for the sensors, relay and fan (run on the Pi). |
| `edge/install.sh`, `edge/systemd/greenhouse.service` | Installs the service that starts at boot. |
| `edge/greenhouse.env.example` | Every setting with its default. |
| `cloud/cloudformation/greenhouse-stack.yaml` | The one template that creates the whole cloud stack from the Device ID. |
| `cloud/glue/curate.py` | Glue job: raw JSON to deduplicated Parquet. |
| `cloud/grafana/dashboard.json` | Grafana dashboard (template filled in at step 8 of the provisioning). |
| `sql/athena_queries.sql` | Athena queries on the curated data. |
| `iot/` | Reference copies of the IoT rules and policies (the stack creates the real ones). |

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

First attempt of the hardware setup (Deliverable 1):

<img src="docs/img/first-attempt-1.jpeg" alt="Hardware setup, first attempt (1)" width="420"> <img src="docs/img/first-attempt-2.jpeg" alt="Hardware setup, first attempt (2)" width="420">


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

### Settings

All settings come from environment variables (`config.py`). On the Pi they live in `/etc/greenhouse/greenhouse.env` (owned by the Pi user, `chmod 600`, never committed). `edge/greenhouse.env.example` lists every variable with its default.

### How to run the Pi code

```bash
sudo raspi-config nonint do_spi 0 && sudo reboot      # once: enable SPI
git clone https://github.com/Rohina2/Smart-GreenHouse && cd Smart-GreenHouse/edge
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
| `POST /pump` while the pump is running or in its 60 s cooldown | 409 |
| `POST /pump` with `seconds` outside 1–3 | 422 |

```bash
curl -i -X POST http://<pi-ip>:8080/pump -H "X-API-Key: <API_KEY>" -H "Content-Type: application/json" -d '{"seconds": 2}'
curl -i -X POST http://<pi-ip>:8080/pump -H "Content-Type: application/json" -d '{"seconds": 2}'
```

## 6. Cloud: AWS IoT Core and Data Pipeline

Every cloud resource is created by one CloudFormation template, `cloud/cloudformation/greenhouse-stack.yaml`, from a single parameter: `DeviceId`. Each unit gets its own stack (region `us-east-1`); see [Provision a New Unit](#provision-a-new-unit).

The names below are those of our own unit, `gh-0001`. For another unit, replace `gh-0001` with its Device ID, and `gh_0001` with the ID written with `_`.

### MQTT from the Pi

The Pi connects to AWS IoT Core over MQTT with TLS on port 8883, using client ID `gh-0001` and its own device certificate (`edge/greenhouse/mqtt_client.py`). Every 5 s `main.py` publishes one telemetry message with the readings and the decisions. Alarm changes are published once, when they happen. If the cloud is unreachable, watering and the fan keep working locally.

| Topic | Published by | Content |
|---|---|---|
| `gh/gh-0001/telemetry` | Pi, every 5 s | readings, pump/fan decisions and reasons, active alarms (as a list and as `temp_high`/`soil_low` flags, 1 = raised) |
| `gh/gh-0001/status` | Pi, on alarm change | `TEMP_HIGH` / `SOIL_LOW` `RAISED` or `CLEARED` |
| `gh/gh-0001/realtime` | IoT rule (republish of telemetry) | same as telemetry, read by Grafana |

Telemetry example:

```json
{"device_id": "gh-0001", "ts": "2026-12-07T21:10:38.936+00:00", "soil_pct": 40.2, "temp_c": 23.1,
 "pump_s": 1.0, "pump_reason": "SOIL_LOW", "fan_s": 0.0, "fan_reason": "TEMP_OK", "alarms": [],
 "temp_high": 0, "soil_low": 0, "manual_request": "ACCEPTED: 3 s at 21:09:58"}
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

Both policies are created by the stack and attached to the certificates whose ARNs are passed at deploy time (see [Provision a New Unit](#provision-a-new-unit)). The Pi only publishes: manual watering reaches it through its REST API, not MQTT.

| Policy | Attached to | Allows |
|---|---|---|
| `gh-0001-pi-publish-policy` | the Pi's certificate | connect as `gh-0001`; publish to `telemetry` and `status` only |
| `gh-0001-grafana-subscribe-policy` | the Grafana certificate | connect as `gh-0001-grafana`; subscribe and receive on `realtime` and `status` only; no publish |

The files in `iot/` are reference copies for reading only, with `REGION` and `ACCOUNT_ID` placeholders; never attach them by hand. `iot/policy-test-permissive.json` (`iot:*` on `*`) was used only during early testing and is no longer attached to any certificate.

### S3, Glue and Athena

| Resource | Name / setting |
|---|---|
| Buckets (Block Public Access on, encrypted) | `gh-0001-raw-<account-id>`, `gh-0001-curated-<account-id>`, `gh-0001-athena-<account-id>` |
| Glue job | `gh-0001-curate` (`cloud/glue/curate.py`, read from `s3://<raw bucket>/scripts/curate.py`): Glue 4.0, G.1X × 2 workers, 10 min timeout, job bookmarks enabled: each run reads only the raw files that arrived since the last run |
| Output | typed Parquet appended to `curated/telemetry/year=/month=/day=/`, deduplicated on `(device_id, ts)` within the run and against data curated earlier |
| Nightly schedule | trigger `gh-0001-nightly`, `cron(0 5 * * ? *)` = 00:00 Toronto time |
| Catalog | crawler `gh-0001-curated-crawler` (`cron(30 5 * * ? *)`), database `gh_gh_0001`, table `gh_0001_telemetry` |
| Athena | workgroup `gh_gh_0001`, queries in `sql/athena_queries.sql` |

### Screenshots

| What | Image |
|---|---|
| MQTT test client: telemetry and a status message | ![MQTT test client](docs/img/d3-mqtt-test-client.png) |
| IoT rule SQL | <img width="522" alt="IoT rule SQL" src="https://github.com/user-attachments/assets/5cf0e65b-5a60-4801-b42e-a920b3e82393" /> |
| The three S3 buckets | <img width="600" alt="S3 buckets" src="https://github.com/user-attachments/assets/e7f426d4-5e4a-43bf-96e1-3fc00575bdf2" /> |
| Raw JSON files in S3 by date | ![S3 raw](docs/img/d3-s3-raw.png) |
| Glue job | <img width="600" alt="Glue job" src="https://github.com/user-attachments/assets/5c6f4f0c-8175-455c-8d45-e030203abc90" /> |
| Glue job run succeeded | ![Glue run](docs/img/d3-glue-run.png) |
| Athena query on the curated table | ![Athena](docs/img/d3-athena.png) |
| Athena query result | <img width="600" alt="Athena query result" src="https://github.com/user-attachments/assets/26d33f37-74e2-46e9-84eb-53dd93d912d1" /> |
| Nightly trigger activated | ![Trigger](docs/img/d3-glue-trigger.png) |
| Nightly run of `gh-0001-curate` on Dec 8 (started 00:36, succeeded) | ![Nightly run on Dec 8](docs/img/d3-glue-nightly-runs.png) |

## 7. Grafana Dashboard

Grafana OSS runs on the EC2 instance created by the stack (Amazon Linux 2023, Elastic IP, ports 3000 and 22 only from your own IP). Its startup script installs the Athena and MQTT plugins, sets the admin password from `GrafanaAdminPassword`, turns off anonymous access and sign-up, and creates both data sources. The dashboard is in the repo as `cloud/grafana/dashboard.json` (see step 8 of [Provision a New Unit](#provision-a-new-unit)).

| Row | Panels | Data |
|---|---|---|
| Real-time monitoring (last 15 min, refresh 5 s) | temperature and soil moisture now; pump and fan seconds; temperature chart with lines at 24, 28 and 30 °C; soil moisture chart 0–100 % with lines at 25 and 50 %; pump and fan timelines (ON when seconds > 0, reason on hover); alarm timeline (`TEMP_HIGH` and `SOIL_LOW`, OK or ALARM); outdoor temperature | MQTT, topic `gh/<DeviceId>/realtime` |
| Historical data (time picker, default 7 days) | hourly average temperature and soil moisture; pump and fan seconds per day; data completeness (messages per day vs 17 280) | Athena, curated table |
| Control | "Water now / Arroser maintenant" button with the **Water now: seconds** selector (1–3 s, default 3); **Last watering request** panel next to it: `ACCEPTED: 3 s at …` in green, or `REFUSED: cooldown, try again in 42 s` in red | `POST /pump` on the Pi, sent from the browser |

The Temperature and Soil Moisture values also change colour at the alarm thresholds (27 °C, 25 %).


# Screenshots

Screenshots of the cloud side (IoT rule, buckets, Glue, Athena) are in [section 6](#6-cloud-aws-iot-core-and-data-pipeline).

## Grafana Dashboard Mockup (Deliverable 1)
<img width="768" alt="grafana dashboard mockup" src="https://github.com/user-attachments/assets/895d4e2b-c7e3-4ef1-ab7d-7558a308b119" />


# Troubleshooting and Known Limitations

- `/dev/spidev0.0` missing: enable SPI with `sudo raspi-config nonint do_spi 0` and reboot.
- Every reading 0 or 1023: check the MCP3008 power, ground and SPI wires.
- Temperature falls when the thermistor is warmed: the divider is the other way round; use `math.log(1 / (1 / value - 1))` in `calculate_temperature()`.
- Pump runs when it should be off: change `PUMP_ACTIVE_HIGH` in `/etc/greenhouse/greenhouse.env` and restart the service.
- Fan does not turn: raise `FAN_SPEED` (for example `0.6`); 0.2 may be too low to start the motor.
- `GPIO busy` when running a test script: stop the service first with `sudo systemctl stop greenhouse`.
- Resistive soil probes corrode over time; calibration should be repeated if readings drift.

### "Water now" shows "An error has occurred"

Press **F12** in the browser, open **Console**, click the button again and read the red line:

- **`CORS request did not succeed`, `Status code: (null)`**: the browser could not reach the Pi.
  - The Pi's IP has probably changed. It changes when the Pi joins another Wi-Fi network, or gets a new address from the router. Run `hostname -I` on the Pi. If the address differs from the button's endpoint, edit the dashboard: **Water now** panel > select the button > **API > Endpoint** > `http://<new-ip>:8080/pump`, then save. Or redo step 8.3 and import the file again with **Overwrite**.
  - Also check that the computer showing the dashboard is on the same network as the Pi. The browser calls the Pi directly.
  - To keep the address from changing, reserve it for the Pi in the router (DHCP reservation).
- **`CORS preflight response did not succeed`, `Status code: 400`**: the Pi runs an old version of `edge/greenhouse/api.py`. Update the code and run `sudo systemctl restart greenhouse`.
- **Status `401`**: the API key in the button does not match the Pi's `API_KEY` (step 6).
- **Status `409`**: the pump is running, or in its 60 s cooldown. Wait a minute.
- **Status `422`**: the duration is not 1, 2 or 3 s.

Quick test from the Pi itself:

```bash
curl -s -w ' [%{http_code}]\n' http://$(hostname -I | awk '{print $1}'):8080/health
```

It should end with `[200]`.

# License and Credits

## License

Released under the [MIT License](LICENSE). This project was developed for academic purposes as part of the Smart Greenhouse project at Champlain College.

## Credits

- Champlain College for providing the sensors used in the project.
- Raspberry Pi and Python documentation for hardware and software guidance.
- AWS documentation for AWS IoT Core, S3, Glue, Athena, and EC2 implementation guidance.
- Grafana documentation for dashboard configuration and data source setup.
