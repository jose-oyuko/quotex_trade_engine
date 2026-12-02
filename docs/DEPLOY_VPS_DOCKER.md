# Deploying to a VPS with Docker, step by step

This is the exact route used on 2026-11-24 to put the application on the Linode server (Ubuntu, 1 GB of
memory) with Docker, including every problem met on the way and how it was solved. Follow it top to
bottom on a fresh server, or jump to the part you need. [DOCKER.md](DOCKER.md) explains *why* the container
is built the way it is; this file is the *how*.

Throughout:

- `SERVER_IP` is your server's address (Linode → Linodes → your server → "Public IP"). The address and
  user name of the current server are in your own notes, not in this repository.
- `quotex` is the normal (non-root) user on the server. Use your own if it differs.
- **On your PC** means a PowerShell or Windows Terminal window on your Windows computer.
  **On the server** means inside the SSH session.
- Never paste a key, a password, a token or the setup code into a chat, an issue or a screenshot.

## What you end up with

```
 your PC / phone                         the VPS
 ┌───────────────┐   SSH tunnel   ┌──────────────────────────────────────────┐
 │ browser       │ ═════════════> │ 127.0.0.1:8000  ──>  Docker container    │
 │ 127.0.0.1:8001│   (encrypted)  │  (nothing else      "app": API, engine,  │
 └───────────────┘                │   can reach it)      dashboard            │
                                  │                     volume qte-data:     │
                                  │                      database, logs      │
                                  │ ~/quotex_trade_engine/.env: SECRET_KEY   │
                                  └──────────────────────────────────────────┘
```

- The application runs in one container that restarts by itself after a crash or a reboot.
- Its port is published to the server's `127.0.0.1` only: the internet cannot reach it. You reach it
  through an SSH tunnel (step 11). To reach it from any device, at a public web address through Caddy,
  continue with [Making it public](#making-it-public-phase-33) after step 11.
- Your data lives in a Docker *volume* (`qte-data`) that survives rebuilds and upgrades.
- The key that encrypts your stored logins lives in a separate file, `.env`, next to `compose.yaml`.

---

## 0. Before you start (on your PC)

1. **The code you want must be on GitHub.** The server downloads it from there, not from your PC.
   In the repository folder:

   ```
   git status -sb
   ```

   If the first line says `ahead N`, those commits are only on your PC: `git push` first.

2. **An SSH key.** You already have one at `C:\Users\Administrator\.ssh\id_ed25519`. For a new server, add
   the public half (`id_ed25519.pub`) when creating the Linode (Linode → Create → "SSH Keys"), or later
   with `ssh-copy-id`-style copying into `~/.ssh/authorized_keys` on the server.

3. **A GitHub token**, because the repository is private and GitHub refuses account passwords for
   `git clone`/`git pull`. GitHub → your picture → Settings → Developer settings → Personal access
   tokens → **Fine-grained tokens** → Generate new token:
   - Repository access: *Only select repositories* → `quotex_trade_engine`
   - Permissions → Repository permissions → **Contents: Read-only**
   - Copy the token into your password manager. When git asks for a password, paste the token.

## 1. Log in to the server

On your PC:

```
ssh quotex@SERVER_IP
```

The first time, it asks whether to trust the server's fingerprint: type `yes`. With the key in place there
is no password (unless your key has a passphrase). `exit` leaves the server.

A brand-new Linode only has `root`. Make the normal user once, as root:

```
adduser quotex
usermod -aG sudo quotex
mkdir -p /home/quotex/.ssh && cp ~/.ssh/authorized_keys /home/quotex/.ssh/
chown -R quotex:quotex /home/quotex/.ssh && chmod 700 /home/quotex/.ssh
```

Then log in as `quotex` and do everything below as that user, never as root.

## 2. Use tmux, so a dropped connection cannot interrupt anything

On 2026-11-24 the SSH connection dropped (`client_loop: send disconnect: Connection reset`) in the middle
of the build, which cancelled it. Inside `tmux`, commands keep running when the connection drops.

```
sudo apt update && sudo apt install -y tmux
tmux new -s deploy
```

- Connection dropped? Log in again and type `tmux attach -t deploy`: you are back where you were.
- To leave tmux on purpose and keep it running: **Ctrl+B**, then **D**.
- Copying text with the mouse inside tmux: hold **Shift** while you drag.

## 3. Look at the server first

```
free -h                     # memory and swap
df -h /                     # free disk space
sudo ss -ltnp | grep 8000   # is anything already using port 8000?
systemctl list-units | grep -i quotex   # an older, non-Docker setup?
```

What you need: about **4 GB free disk** (2 GB swap + 1.5 GB for the image and build), and nothing on port
8000.

If an older systemd service of this application exists (from [DEPLOYMENT.md](DEPLOYMENT.md)), it holds
port 8000 and the container will not start. Stop it and stop it starting at boot:

```
sudo systemctl disable --now quotex-trade-engine
```

(Use the name `systemctl list-units` showed.)

## 4. Swap (needed on a 1 GB server)

Building the image installs the Python packages and builds the dashboard; at its peak that wants more than
1.5 GB of memory. The Linode came with 495 MB of swap, which is not enough. Add 2 GB more (it adds to the
existing swap; nothing is replaced):

```
swapon --show               # make sure /swapfile is not already in the list
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h
```

`free -h` should now show about **2.5Gi** of swap. The `/etc/fstab` line keeps it after a reboot.

If `/swapfile` already existed, use another name (for example `/swapfile2`) in all four commands.

Once running, the application itself uses only 150-300 MB; the swap is the safety net for builds.

## 5. Install Docker

Docker's own installer for Ubuntu:

```
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker quotex
exit
```

`usermod` lets `quotex` use Docker without `sudo`; it only takes effect after logging in again. So log in
again (`ssh quotex@SERVER_IP`, then `tmux new -s deploy` or `tmux attach -t deploy`) and check:

```
docker version
docker compose version
```

Both should print versions without a "permission denied".

## 6. Get the code

If there is **no** `~/quotex_trade_engine` folder yet:

```
cd ~
git clone https://github.com/jose-oyuko/quotex_trade_engine.git
cd quotex_trade_engine
```

If the folder **already exists** (from an older setup):

```
cd ~/quotex_trade_engine
git pull
```

Git asks for a user name (your GitHub user name) and a password: paste the **token** from step 0, not
your GitHub password. (Nothing is shown while you paste: that is normal.)

To avoid typing the token on every `git pull` later, `git config --global credential.helper store` keeps it
in `~/.git-credentials` on the server, readable only by `quotex`. Only do this on a server only you use.

## 7. Build the image

```
docker compose build
```

The first build takes a few minutes: it downloads the base images, installs the Python packages
(`uv sync`) and builds the dashboard (`npm run build`). It ends with `Image quotex-trade-engine:local Built`.
Later builds reuse what did not change and take seconds to a couple of minutes.

Check:

```
docker images | grep quotex
```

You should see `quotex-trade-engine   local   ...   428MB` (the size will vary a little).

If the build stopped because the connection dropped, just run `docker compose build` again inside tmux:
the finished parts are cached.

## 8. The key to your stored logins

Everything you store on the dashboard's Settings page (Telegram, Quotex, Deriv logins) is encrypted with
`SECRET_KEY`. Keep the key in a file of its own, `.env` next to `compose.yaml`, instead of letting the
container keep it in the data volume beside the database. This command makes a fresh key and writes it
straight into `.env`, so it never needs to be copied or pasted:

```
cd ~/quotex_trade_engine
printf 'SECRET_KEY=%s\n' "$(docker compose run -T --rm --no-deps app python -c 'from app.vault.crypto import generate_key; print(generate_key())' 2>/dev/null | tail -n 1)" > .env && chmod 600 .env
```

Check it without showing the key:

```
wc -c .env           # about 56: a key is there
cut -c1-11 .env      # prints SECRET_KEY=
```

A very small number from `wc -c` means the key is missing: run the command again.

**Save a copy of the key off the server** (your password manager), apart from any backup of the
database. Show it once, copy it with the mouse (in Windows Terminal selecting copies, or Ctrl+Shift+C;
in tmux hold Shift while dragging), then wipe the screen:

```
cat .env
clear
```

Lose the key and the stored logins cannot be read: you type them in again on the Settings page; nothing
else is lost.

**Remove the spare key.** Any container started before `.env` existed (for example the key command itself,
the very first time) made a key of its own in the volume. With `.env` present it is never used; delete it
so only one key exists:

```
docker compose run --rm --no-deps --entrypoint rm app -f /data/secret_key
```

Never put the key in a chat or a screenshot. If that happens before you have stored any logins, simply
make a new one with the command above (nothing is encrypted with it yet). After logins are stored,
changing the key means typing those logins in again.

## 9. Start it

```
docker compose up -d
docker compose ps
```

Wait 10-20 seconds and run `docker compose ps` again. The STATUS column should say **Up ... (healthy)**.

- `(health: starting)`: still starting, wait a little.
- **`Restarting (1)`**: the application stops with an error and Docker keeps restarting it. See
  [Troubleshooting](#troubleshooting): read the log.

## 10. The setup code

The first start, with an empty database, prints a one-time code for creating the owner account:

```
docker compose logs app | grep owner_setup_required
```

Note the code (never paste it anywhere). If nothing is printed, the application is not running (step 9),
or the owner account already exists (then you log in with its password).

## 11. Open the dashboard from your PC

On your PC, in a **new** terminal window, start the tunnel and leave it running:

```
ssh -N -L 8001:127.0.0.1:8000 quotex@SERVER_IP
```

It prints nothing; that is normal. Ctrl+C closes it. Then open **<http://127.0.0.1:8001>** in your browser.

Why 8001: your PC's own copy of the application uses port 8000. The tunnel takes port 8001 on your PC and
carries it to port 8000 on the server. If your local app is not running, `-L 8000:127.0.0.1:8000` and
<http://127.0.0.1:8000> work as well.

In the browser:

1. Create the owner account with the setup code from step 10 and a strong password.
2. **Settings**: store the logins (Telegram, Quotex and/or Deriv) and log in. The server has none of the
   ones on your PC: they are typed in again here.
3. Leave the account on **demo** until you have watched it work for a while (see the checklist in
   [DEPLOYMENT.md](DEPLOYMENT.md)).
4. The server has no price history: for backtests, download prices on the Backtest page.

Quotex: Cloudflare blocked Quotex's sign-in from this server before. That depends on the server's address,
not on Docker; Deriv is not affected.

## 12. Day to day

On the server, in `~/quotex_trade_engine`:

| What | Command |
|---|---|
| Is it running and healthy? | `docker compose ps` |
| The log, live (Ctrl+C stops watching, not the app) | `docker compose logs -f app` |
| The last 50 lines of the log | `docker compose logs app --tail 50` |
| Restart (the engine you left running comes back) | `docker compose restart app` |
| Stop it (the data stays) | `docker compose down` |
| Start it again | `docker compose up -d` |
| Forgot the owner password | `docker compose exec app python -m scripts.owner` |
| How much memory it uses | `docker stats --no-stream` |

**Never run `docker compose down -v`**: the `-v` deletes the volume, that is your database.

The container restarts by itself after a crash and after the server reboots (`restart: unless-stopped`).

### Updating to new code

On your PC: commit and `git push`. Then on the server:

```
cd ~/quotex_trade_engine
git pull
docker compose up -d --build
docker compose ps
```

**Take a backup first (see Backups below) before the update that brings Phase 34.** It changes the
database's layout: every record gets an owner, you. It is automatic and was tested, but it is a
change to your history, and a backup is what lets you go back.

The database is brought up to date automatically when the container starts. If that fails, the container
stops with the error in `docker compose logs app` and nothing runs on a half-updated database.

### Backups

A backup made while it runs is consistent. It must be written into the volume (the rest of the container is
read-only), then copied out:

```
docker compose exec app python -m scripts.backup --to /data/backups --no-secrets
docker compose cp app:/data/backups ./backups-from-docker
```

Then, on your PC, copy it off the server:

```
scp -r quotex@SERVER_IP:quotex_trade_engine/backups-from-docker .
```

`--no-secrets` leaves out the stored logins. Keep the `.env` key apart from the backups. A restore is
described in [OPERATIONS.md](OPERATIONS.md) and [DOCKER.md](DOCKER.md).

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| `client_loop: send disconnect: Connection reset` | The SSH connection dropped (network). | Log in again; `tmux attach -t deploy`. If you were not in tmux, rerun the last command inside tmux; a build continues from its cache. |
| The build hangs, or the log shows `Killed` | Out of memory. | `sudo dmesg -T \| grep -i -E "out of memory\|oom" \| tail` confirms it. Add swap (step 4). |
| `permission denied ... docker.sock` | The `docker` group is not active yet. | Log out and in again after step 5. |
| `git` says authentication failed | A GitHub password was used, or the token expired or lacks access. | Use a fine-grained token with Contents: Read-only on this repository (step 0). |
| `docker compose ps` says `Restarting (1)` | The application exits with an error. | `docker compose logs app --tail 40`; the last lines say why (no secret is ever printed there). |
| `ModuleNotFoundError: No module named 'httpx'` | Happened on 2026-11-24: two packages the Deriv code needs were listed only as development tools, so the image did not contain them. Fixed in commit `8f05efd`. | `git pull` and `docker compose up -d --build`. |
| `port is already allocated` / `address already in use` | Something else on the server uses port 8000 (often the old systemd service). | Step 3: find it with `sudo ss -ltnp \| grep 8000` and stop it. |
| No setup code in the log | Not running, or the owner already exists. | Steps 9-10; or log in; or reset the password with `scripts.owner`. |
| The tunnel says `bind ... Address already in use` (on your PC) | Port 8001 on your PC is taken. | Use another, e.g. `-L 8002:127.0.0.1:8000` and <http://127.0.0.1:8002>. |
| The browser says the page cannot be reached | The tunnel window was closed, or the container is down. | Restart the tunnel; check `docker compose ps` on the server. |
| Settings says a stored login "cannot be read" | The key changed (or `.env` went missing). | Restore `.env` from your saved copy, or type the logins in again. |

## Starting again, or moving to another server

- **Fresh start on the same server, keeping nothing:** `docker compose down -v` (deletes the database),
  delete `.env`, then steps 8-11.
- **Moving to a new server, keeping the data:** make a backup *with* secrets on the old server, copy it and
  your `.env` to the new one, do steps 1-8 there but put the old `.env` in place instead of making a new
  key, restore the backup as in [DOCKER.md](DOCKER.md), then start.

## Making it public (Phase 33)

Steps 1-11 keep the dashboard reachable only through the SSH tunnel. This part puts it on a public web
address, `https://<your-ip-with-dashes>.sslip.io`, that opens on any phone or computer, with a valid
padlock. Why it is built this way: decision D-86 in [DECISIONS.md](DECISIONS.md).

```
 any browser ──https (443)──> Caddy ──private Docker network──> the application (still 127.0.0.1:8000)
 you         ──SSH tunnel───────────────────────────────────────> the application (the back door stays)
```

- **Caddy** is a small web server (about 30 MB of memory) that gets and renews the HTTPS certificate by
  itself, sends `http://` visitors to `https://`, and adds security headers. It runs in its own container,
  defined in `compose.public.yaml`.
- **sslip.io** is a free service that turns an IP address into a web name: `203-0-113-10.sslip.io`
  points at `203.0.113.10` (an example address: use your server's, with dashes instead of dots). That is what lets Caddy get a real certificate without a domain. When you
  buy a domain, one setting changes (see "Switching to a domain" below).
- The application accepts the public name, and believes what Caddy says about the visitor (their real
  address and that they came over HTTPS) only from Caddy's own fixed address, `10.213.33.10`.

**Until the multi-user phases exist, the public page leads to your owner account.** Your password is
then what protects your broker accounts from the whole internet. Before you start, make it long and
unique (Account page → change password). Five wrong passwords from one address lock that address for 15
minutes.

### P1. The firewall: only SSH, 80 and 443

On the server:

```
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443
sudo ufw enable
sudo ufw status verbose
```

`ufw enable` asks "Command may disrupt existing ssh connections. Proceed?": `y` is safe, because SSH was
allowed on the line before. The status should list `22/tcp (OpenSSH)`, `80/tcp` and `443` as ALLOW.

If you also use a **Linode Cloud Firewall** (Linode → Firewalls), it must allow TCP 80 and 443 (and 443 UDP
if you like) inbound too, or Caddy cannot get its certificate.

Docker opens the ports it publishes in its own way, past `ufw`. That is fine here: the only ports
published to the world are Caddy's 80 and 443; the application's port is published to `127.0.0.1` only.
Step P6 checks it from outside.

### P2. SSH: keys only

Your server is about to be better known. Make SSH refuse passwords, so only your key gets in.

**First check your key works:** open a *second* window on your PC and log in
(`ssh quotex@SERVER_IP`). It must log in without asking for the server password. Keep that window open
until the end of this step.

Then, on the server:

```
printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin prohibit-password\n' | sudo tee /etc/ssh/sshd_config.d/10-keys-only.conf
sudo sshd -t && sudo systemctl restart ssh
```

`sshd -t` checks the settings first; if it prints an error, nothing is restarted. The file name starts with
`10-` so it wins over Ubuntu's own `50-cloud-init.conf`, which may say `PasswordAuthentication yes`.

Now, in a **third** window, log in again: it must still work. If it does not, use the window you kept open
to undo it: `sudo rm /etc/ssh/sshd_config.d/10-keys-only.conf && sudo systemctl restart ssh`. (If you
lose every window, Linode's web console, "Launch LISH Console" on the server's page, still gets you in.)

### P3. The public name

In `~/quotex_trade_engine`, add two lines to the `.env` beside `compose.yaml` (the one that holds
`SECRET_KEY`). Use your server's address with dashes instead of dots:

```
cd ~/quotex_trade_engine
echo 'PUBLIC_HOST=203-0-113-10.sslip.io' >> .env
echo 'COMPOSE_FILE=compose.yaml:compose.public.yaml' >> .env
cut -d= -f1 .env                      # shows SECRET_KEY, PUBLIC_HOST, COMPOSE_FILE (not the key)
getent hosts 203-0-113-10.sslip.io # must print your server's address
```

`COMPOSE_FILE` makes every plain `docker compose ...` command use both files, so the day-to-day commands
of step 12 stay exactly the same, and you cannot forget Caddy. Check:

```
docker compose config --services      # must list: app and caddy
```

### P4. Start it

```
git pull
docker compose up -d --build
docker compose ps
```

Both `app` (healthy) and `caddy` (Up) must be listed. Then watch Caddy get its certificate:

```
docker compose logs caddy | grep -E "certificate obtained|error"
```

`certificate obtained successfully` is what you want (it takes a few seconds). Errors are in
[Troubleshooting](#troubleshooting-the-public-address) below.

### P5. Open it

On any device: **`https://203-0-113-10.sslip.io`** (your address with dashes). Log in with your owner
account. The padlock must be there without a warning.

### P6. Check it from outside

From your PC (PowerShell), with your own name and address:

```
curl.exe -I https://203-0-113-10.sslip.io/          # HTTP/1.1 200 (or HTTP/2 200), with strict-transport-security
curl.exe -I http://203-0-113-10.sslip.io/           # 308 Permanent Redirect to https://
curl.exe -I https://203-0-113-10.sslip.io/docs      # 404: the API pages are for the tunnel only
Test-NetConnection 203.0.113.10 -Port 8000          # TcpTestSucceeded : False  (the app is not reachable)
```

On your phone, **switch Wi-Fi off** and open the address over mobile data: that is the real outside test.

Then check the application sees visitors' real addresses (this is what makes the login lock per visitor):
log in once with a wrong password, then on the server:

```
docker compose logs app | grep login_failed | tail -1
```

The `client` must be the address of the device you used (for your PC, what <https://ifconfig.me> shows),
**not** `10.213.33.x`. If it shows `10.213.33.1`, tell me: every visitor would then share one lock.

The SSH tunnel of step 11 still works as before, and is the only way to `/docs`.

### Switching to a domain later

1. At your domain registrar, add an **A record**: name `trade` (or whatever you like), value your server's
   address. Wait until `getent hosts trade.yourdomain.com` on the server prints the address.
2. In `~/quotex_trade_engine/.env`, change the `PUBLIC_HOST` line to `PUBLIC_HOST=trade.yourdomain.com`
   (`nano .env`).
3. `docker compose up -d`: both containers restart with the new name, and Caddy gets its certificate.

Logins are kept (the browser has to log in once more, because the cookie belonged to the old name).

### Going back to private

1. In `.env`, delete the `PUBLIC_HOST` and `COMPOSE_FILE` lines.
2. `docker compose up -d --remove-orphans`: the app runs without the public name, and Caddy is removed.
3. Optionally close the ports: `sudo ufw delete allow 80/tcp && sudo ufw delete allow 443`.

### Troubleshooting the public address

| What you see | Why | What to do |
|---|---|---|
| `required variable PUBLIC_HOST is missing a value` | `COMPOSE_FILE` includes the public file, but `PUBLIC_HOST` is not in `.env`. | Step P3. |
| Caddy's log: `timeout during connect` or `Connection refused` while getting the certificate | Let's Encrypt cannot reach the server on port 80 or 443. | Step P1: `ufw` and the Linode Cloud Firewall must allow 80 and 443. |
| Caddy's log: `too many certificates` or `rateLimited` | sslip.io is shared by many people, and Let's Encrypt limits certificates per name. | Wait: Caddy tries again by itself and also tries its second provider (ZeroSSL). A domain of your own ends it for good. |
| The browser warns the certificate is not valid | Caddy has not got one yet (see its log), or you typed the IP address instead of the name. | Use the `sslip.io` name; check `docker compose logs caddy`. |
| `{"error": {"code": "host_not_allowed"}}` | The name you typed is not `PUBLIC_HOST` exactly. | Use the same name, or change `PUBLIC_HOST`. |
| `502 Bad Gateway` | Caddy runs, the application does not. | `docker compose ps`; `docker compose logs app --tail 40`. |
| The page opens, but logging in does nothing or logs you out at once | The cookie is HTTPS-only behind Caddy; a request reached the app without going through Caddy's HTTPS. | Always use `https://` and the name; tell me if it happens there. |
| `ssh: Permission denied (publickey)` after P2 | The key is not the one the server knows. | Use the window kept open, or Linode's LISH console, to undo P2. |
