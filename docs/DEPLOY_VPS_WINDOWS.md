# Hosting on a Windows VPS, with a public web address

This is the route used on 2026-12-08 on a "forex" Windows VPS. The application runs directly on Windows
(no Docker) as a Windows service, and **Caddy**, a second service, puts it on a public HTTPS address.
Both start by themselves when the VPS restarts. For a Linux server, see
[DEPLOY_VPS_DOCKER.md](DEPLOY_VPS_DOCKER.md) instead.

```
 any browser ──https (443)──> Caddy (service "caddy") ──> the application (service "qte")
                                                            127.0.0.1:8000, not reachable from outside
```

Throughout:

- `203.0.113.10` is an example: use your VPS's IP address. `203-0-113-10.sslip.io` is the same address
  with dashes; [sslip.io](https://sslip.io) turns it into a free web name, so Caddy can get a real
  certificate without a domain.
- **PowerShell** means PowerShell opened with **Run as administrator**, not Command Prompt (CMD). If the
  line does not start with `PS`, type `powershell` and press Enter.
- **The app folder** is the one that holds `backend`, `frontend` and `package.json`. Go there with
  `cd "C:\path\to\quotex_trade_engine"`.
- Never paste a password, a key, a code or the contents of `.env` into a chat or a screenshot.

**Run the same sessions and groups in one place only.** Two copies of the application (your PC and the
VPS, or two servers) each place their own trades.

## Contents

1. [Set it up](#set-it-up) (once)
2. [Day to day: check, restart, logs](#day-to-day)
3. [Stop](#stop)
4. [Update](#update)
5. [Backups](#backups)
6. [Troubleshooting](#troubleshooting)

## Set it up

### 1. Check that ports 80 and 443 can be opened

On the VPS, in PowerShell:

```powershell
ipconfig
```

The **IPv4 Address** should be your public IP. If it starts with `10.`, `192.168.` or `172.16.` to
`172.31.`, the VPS is behind the provider's router: ask the provider for a public IP, or to forward ports
80 and 443.

A port number after the IP in your Remote Desktop address (`203.0.113.10:33890`) does not matter if
`ipconfig` shows the public IP: the provider has only moved Remote Desktop.

Open the ports in Windows, then listen on one of them for a moment:

```powershell
New-NetFirewallRule -DisplayName "Web" -Direction Inbound -Protocol TCP -LocalPort 80,443 -Action Allow
$l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Any, 80); $l.Start(); Read-Host "Listening. Press Enter to stop"; $l.Stop()
```

On **your own PC**, in PowerShell:

```powershell
Test-NetConnection 203.0.113.10 -Port 80
```

`TcpTestSucceeded : True` means it is open. Press Enter on the VPS, and repeat with `443`. If it says
`False`, the provider's own firewall (in your account on their website: Firewall, Network or Security)
has to allow inbound TCP 80 and 443, or their support has to.

### 2. Install the tools

```powershell
winget install --id Git.Git -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id astral-sh.uv -e
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Close PowerShell and open it again. Without `winget`, download Git, Node.js (22 or newer) and uv from
their websites.

### 3. Get the application

```powershell
mkdir C:\apps; cd C:\apps
git clone https://github.com/jose-oyuko/quotex_trade_engine.git
cd quotex_trade_engine
npm start -- --prepare-only
```

The repository is private: Git opens a window to sign in to GitHub. `--prepare-only` installs everything,
builds the dashboard, creates the database and creates `backend\.env` with the key to your stored logins.

### 4. Settings in `backend\.env`

```powershell
notepad backend\.env
```

Add these lines and save. If there is already an `ENVIRONMENT=` line, change that one. Leave `HOST` at
`127.0.0.1` and do not set `ALLOW_PUBLIC_BIND`.

```
ENVIRONMENT=production
PUBLIC_HOSTS=203-0-113-10.sslip.io
TRUSTED_PROXY=127.0.0.1
```

**Copy the whole file somewhere safe** (a password manager), apart from your backups: its `SECRET_KEY` is
what reads your stored logins.

### 5. Your account, before it is public

Run `npm start` and open <http://127.0.0.1:8000> on the VPS.

- A new installation shows **Create the owner account**; the setup code is in the `npm start` window, on
  the line `owner_setup_required`.
- Choose a **long password you use nowhere else**: it is what protects your broker accounts from the whole
  internet.
- On **Settings**, store the logins and log in. The account stays on **DEMO**.

Then press **Ctrl+C**: the service takes over.

### 6. The application as a service (NSSM)

Download [NSSM](https://nssm.cc/download), unzip it, and copy `win64\nssm.exe` to `C:\apps`. Then, **in the
app folder**:

```powershell
$b = "$PWD\backend"
C:\apps\nssm.exe install qte "$b\.venv\Scripts\python.exe" "-m app"
C:\apps\nssm.exe set qte AppDirectory $b
C:\apps\nssm.exe set qte AppStopMethodConsole 20000
C:\apps\nssm.exe start qte
```

`AppStopMethodConsole` gives the application up to 20 seconds to stop tidily (it writes what it has to the
database) instead of NSSM's 1.5 seconds before forcing it. NSSM also starts the application again if it
crashes.

Open <http://127.0.0.1:8000> to check: the login page, with no `npm start` window open.

### 7. Caddy: the public address

Download [Caddy](https://caddyserver.com/download) (Windows amd64) and save it as `C:\caddy\caddy.exe`.
Create its settings file (put your name on the line with `sslip.io`):

```powershell
@'
{
	admin off
}

203-0-113-10.sslip.io {
	header Strict-Transport-Security "max-age=31536000"
	header X-Frame-Options "DENY"
	reverse_proxy 127.0.0.1:8000
}
'@ | Set-Content -Encoding ascii C:\caddy\Caddyfile

C:\caddy\caddy.exe run --config C:\caddy\Caddyfile
```

Wait for `certificate obtained successfully`, then press **Ctrl+C** and make Caddy a service:

```powershell
sc.exe create caddy start= auto binPath= "C:\caddy\caddy.exe run --config C:\caddy\Caddyfile"
sc.exe failure caddy reset= 86400 actions= restart/5000/restart/5000/restart/5000
sc.exe start caddy
```

The second line starts Caddy again if it ever stops by itself. The spaces after `start=`, `binPath=`,
`reset=` and `actions=` are needed.

### 8. Check it

- On your phone, with **Wi-Fi off**, open `https://203-0-113-10.sslip.io`: the login page, with a padlock
  and no warning. After logging in, Settings shows the brokers connected and the badge says **DEMO**.
- From your PC: `Test-NetConnection 203.0.113.10 -Port 8000` must say `False`.
- Restart the VPS once, wait two minutes, and open the address again.

## Day to day

All in PowerShell on the VPS. You do not need any window left open, and signing out of Remote Desktop
stops nothing.

| You want to | Command |
|---|---|
| See whether both are running | `Get-Service qte, caddy` |
| Restart the application | `Restart-Service qte` |
| Restart Caddy (also after changing the Caddyfile) | `Restart-Service caddy` |
| Watch the log (Ctrl+C stops watching, not the app) | in the app folder: `Get-Content backend\data\logs\engine.log -Tail 50 -Wait` |
| Find the setup code | `Select-String owner_setup_required backend\data\logs\engine.log \| Select-Object -Last 1` |
| Forgot your dashboard password | in the app folder: `npm run owner:reset` |

After any restart of the application:

- An engine you left running starts again by itself, **on the DEMO account**. To trade real money again,
  switch on the Settings page.
- A session that was running carries on if its window is still open.
- Trades that were open stay open at the broker. Deriv trades get their real result; **Quotex trades are
  marked `unknown`**, so look at them on Quotex.
- A kill switch that was on stays on.

Restart when nothing is trading where you can.

## Stop

Choose how much to stop:

| You want to | Do this | What still runs |
|---|---|---|
| Stop all new orders **now** | **Kill switch** on the Live page (works from your phone) | Everything; no new orders |
| Stop trading | Settings page: **Stop** the engine | The dashboard |
| Close the public address | `Stop-Service caddy` | The application keeps trading |
| Stop the application | `Stop-Service qte` | Caddy (the address answers `502`) |

A service stopped with `Stop-Service` **starts again when the VPS restarts**. To keep both stopped:

```powershell
Stop-Service qte, caddy
C:\apps\nssm.exe set qte Start SERVICE_DEMAND_START
sc.exe config caddy start= demand
```

To start them again, and from then on with the VPS:

```powershell
C:\apps\nssm.exe set qte Start SERVICE_AUTO_START
sc.exe config caddy start= auto
Start-Service qte, caddy
```

To remove the services altogether (your data stays in the app folder):

```powershell
Stop-Service qte, caddy
C:\apps\nssm.exe remove qte confirm
sc.exe delete caddy
```

## Update

First push the new code to GitHub from your PC. Then, on the VPS, **when nothing is trading**, in
PowerShell in the app folder:

```powershell
Stop-Service qte
git log -1 --format=%h              # note this: the version you have now
npm run backup                      # note the folder it prints
git pull
npm --prefix frontend install       # new dashboard packages, if there are any
npm start -- --prepare-only         # builds the dashboard and updates the database
Start-Service qte
```

Run them one at a time and read each result. If one fails, do not go on: the application is stopped, and
the message says why.

Then open the dashboard, check the page you expect to have changed, and check that the badge and the
engine are as you want them (after a restart the account is DEMO). Caddy does not need updating or
restarting.

### Going back to the version before

Only if an update broke something. Restoring the backup loses what was recorded after it.

```powershell
Stop-Service qte
git checkout <the version you noted>
npm run backup -- --restore "$PWD\backups\<the folder you noted>" --yes
npm --prefix frontend install
npm start -- --prepare-only
Start-Service qte
```

Keep the `$PWD\` in front: without it the command looks for the folder inside `backend\` and does not
find it. Before the next update, run `git checkout main`.

## Backups

In the app folder. A backup is safe to make while the application runs.

```powershell
npm run backup                      # into backups\quotex-<date>-<time>\
npm run backup -- --no-secrets      # the same, without the stored logins
```

Now and then copy the newest folder to your PC (Remote Desktop can copy and paste files): a backup on the
VPS does not survive losing the VPS. A backup with the logins in it is as sensitive as your passwords, and
`backend\.env` is not in it (step 4). More in [OPERATIONS.md](OPERATIONS.md), "Backups".

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| `'Test-NetConnection' is not recognized` | Command Prompt, not PowerShell. | Type `powershell`, press Enter, run it again. |
| The page cannot be reached | Caddy is not running, or ports 80/443 are closed. | `Get-Service caddy`; step 1. |
| `502 Bad Gateway` | Caddy runs, the application does not. | `Get-Service qte`; `Start-Service qte`; the log. |
| `qte` is `Paused`, or stops again at once | The application exits with an error, often a mistake in `backend\.env`. | `Stop-Service qte`, then in the app folder `npm run backend`: the window says what is wrong. Ctrl+C, fix, `Start-Service qte`. |
| `Port 8000 is already in use` | The service is running while you run `npm start`. | `Stop-Service qte` first. |
| `This host name is not served` | The name you typed is not the one in `PUBLIC_HOSTS`. | Use that name, or change `.env` and `Restart-Service qte`. |
| No certificate, or a browser warning | Let's Encrypt cannot reach ports 80/443, or the name in the Caddyfile is wrong. | `Stop-Service caddy`, run `C:\caddy\caddy.exe run --config C:\caddy\Caddyfile` and read the messages; Ctrl+C; `Start-Service caddy`. |
| The VPS got a new IP address | The `sslip.io` name belongs to the address. | Put the new name in `backend\.env` and `C:\caddy\Caddyfile`; `Restart-Service qte, caddy`. |

Problems with Quotex, Telegram or Deriv themselves: [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
