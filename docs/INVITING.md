# Inviting people

Written for the owner (the admin). Part 2 is for the person you invite: copy it into the message you send
with their link.

Every person has an account of their own: their own brokers and Telegram, their own groups, trades and
engine, and their own choice between demo and real money. You see only whether their account is active
and whether their engine is running. There is no e-mail: you make a link and send it yourself.

## 1. For you

### Before the first invitation
- The server has a public address (`DEPLOY_VPS_DOCKER.md`, "Making it public"). The link must open from
  the other person's phone or computer.
- Check the legal side (see the plan, Phases 34–37): letting other people trade through your server may
  touch Quotex's and Deriv's terms. That is your decision, not the application's.
- Deriv is the safer broker for invited people: Quotex's login from one server address has been blocked
  before. Each person needs their **own** Telegram API id and hash (from my.telegram.org) to read their
  signal groups.

### Inviting someone
1. Open **Users** (top menu, only you see it).
2. Under **Invite someone**: write who it is for (only you see it: their Telegram name, say) and choose how
   long the link works (1 hour to 30 days; 3 days is the default). Click **Make an invitation link**.
3. A box shows the link **once**: the application keeps only a hash of it, so it cannot show it again.
   **Copy the link**, or **Copy the message** (a ready-made text), and send it yourself, for example by
   Telegram.
4. The person opens it, chooses a username and a password, and is in. The list **Invitations** shows what
   became of each link: waiting, used (and by whom), expired or cancelled. A waiting one can be cancelled.

A link works once. If it is lost or sent to the wrong person, cancel it and make another.

### The Telegram bot (optional)
With a bot set up (OPERATIONS, "The Telegram bot"), the invitation also has a second address,
`https://t.me/<bot>?start=…`. It is the **same** invitation: whichever address is used first uses it up.
Send it by hand, once; the person opens it, presses **Start**, and the bot replies with their sign-up
link and remembers their Telegram. Telegram only lets a bot write to somebody who has pressed Start, so
this first contact cannot be skipped.

A person who is connected needs no help with a forgotten password: **Forgot the password?** sends the link
to their Telegram at once (the page answers everybody the same, so nobody can tell who is connected).
For a connected person the Users page also has **Send by Telegram** next to **Reset link**; if Telegram
refuses (they blocked the bot) it says so and you copy a link instead. The bot also tells a connected
person when their account is deactivated or reactivated. It never sends trades, balances or signals.

### When somebody forgets their password
- On the login page they use **Forgot the password?** and type their username. You then see them under
  **Waiting for a password link** on the Users page (with their Telegram name, if they gave one).
- Click **Make a reset link** and send it, the same way. It works once and for one hour. Using it sets
  their new password and logs out every other browser of theirs. You can also make a reset link for anybody
  at any time with **Reset link** on their row, without a request.
- Your own forgotten password is changed on the machine: `npm run owner:reset` (on the server:
  `docker compose exec app python -m scripts.owner`).

### Managing people
Each row of **People** shows: active or deactivated, when they were last seen, whether their engine runs,
on the demo or the REAL account, and which brokers are connected.
- **Deactivate**: signs them out at once everywhere, closes their live pages, stops their engine (trades
  already open at the broker settle there) and refuses their login. Their data stays.
- **Reactivate**: they can log in again; their engine stays off until they start it.
- **Sign out**: logs them out everywhere without deactivating.
- You cannot deactivate yourself, and a reset link is not made for the admin.

How many engines may run at once is `MAX_RUNNING_ENGINES` (see OPERATIONS, "Several people").

## 2. For the person you invite (paste this with the link)

> You have been invited to Quotex Trade Engine. Open the link, choose a username and a password (anything
> you like; the link works once), and you are in.
>
> What you get is an account of your own. Nobody else sees your trades, groups or logins; the person who
> invited you sees only whether your account is active and whether your engine is running.
>
> To start:
> 1. It begins on the **demo** account, with nothing connected. Open **Settings**.
> 2. Store your own broker login: **Deriv** (an app id and a demo token, from developers.deriv.com) or
>    **Quotex** (your email and password).
> 3. For signals from Telegram groups: your own Telegram API id and hash (from my.telegram.org, "API
>    development tools"), then log in with your phone number.
> 4. Add a group (**Groups**), then start your engine on **Settings**. Watch it on the demo account for a
>    while before you think about real money.
> 5. Real money is your own decision: **Settings** → allow it with your password, then switch the account.
>    Nobody can do that for you or stop you.
> 6. If the Account page has **Connect Telegram**, use it: forgotten-password links then reach you on
>    Telegram by themselves. Without it, use **Forgot the password?** on the login page and the person who
>    invited you sends a new link.
