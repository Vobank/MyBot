# Security policy

MyBot is a local AI agent that can run commands, write files, take screenshots and control the mouse and keyboard of
the PC it runs on. Treat it like remote access to that PC. This page describes what the code does (checked against
`bot.py`, `vault.py` and `web/server.py` at the time of writing).

## What the bot can do

The model (a local Ollama model) chooses from tools defined in `bot.py`, among them: write/read/list files (relative
paths go to the `workspace` folder, but absolute paths are accepted), `run_command` (a shell command, `shell=True`,
5 minute timeout), web search and page fetch, screenshots and screen description, mouse clicks, typing text and
hotkeys, opening apps/URLs/files, and `fill_login` (types a saved login and password into the focused window).
The `skills/` folder holds extra tools in Python; skills are imported and executed in the bot's process, and the bot can
generate new skill files itself (self-improvement mode). Skills that look dangerous (a `DANGEROUS` flag or certain
keywords in the code) ask for confirmation in the console. In the console the bot can also rewrite its own `bot.py`
(after an explicit "ДА" confirmation, with a `bot.py.bak` backup).

## Who can command the bot

- **Console mode (`Запустить бота.bat`)**: whoever sits at that console. Two modes: "безопасный" asks before commands
  and PC control; "авто" runs everything without asking.
- **Web mode (`Запустить веб.bat`, `web/server.py`)**: the web UI sets `HEADLESS = True`, and in that mode every action
  is allowed without confirmation (`allowed()` returns true), and self-editing is disabled. The only protection is the
  web password. The server listens on `127.0.0.1:5000` only; reaching it from a phone is meant to go through your own
  reverse proxy, for example Tailscale Serve, which is not configured by this repository. Do not bind it to
  `0.0.0.0` or expose it to the internet without a proxy that adds its own authentication.
- The web login is a single shared password (minimum 8 characters, asked on first start or taken from
  `MYBOT_PASSWORD`), stored **in plain text** in `web/config.json` together with the session secret. After 5 wrong
  attempts the client address is blocked for 15 minutes (the address is `request.remote_addr`; behind a proxy that may
  be the proxy's address). The web UI can also show your screen (`/api/screen`) and ask the vision model about it.
- Content the bot reads (web pages, files, screen text) goes to the model and can contain instructions aimed at the
  model (prompt injection). In "авто" or web mode there is no confirmation step to stop an action the model was
  talked into.

## Password vault

- `vault.py` stores service/login/password records in `vault.enc` next to the code, encrypted with Fernet
  (AES-128-CBC + HMAC from the `cryptography` package). The key is derived from the master password with PBKDF2-HMAC-SHA256,
  200,000 iterations, and a **fixed salt that is the same in every installation** (`moybot-vault-salt-v1`). A strong
  master password matters; a weak one can be guessed offline by anyone who gets `vault.enc`.
- Passwords are added with `Добавить пароль.py` (hidden input) or imported from a file with `Импорт паролей.py`. An
  import file (for example a browser CSV export) contains passwords in plain text: delete it securely afterwards.
- In web mode the master password is **the same as the web password**, which is stored in plain text in
  `web/config.json` in the same folder tree. Anyone who can read the bot's folder can therefore open the vault. The
  vault protects against a stolen `vault.enc` alone, not against access to the whole folder.
- `fill_login` types the password into the focused window with keystrokes and does not return it to the model, but the
  action runs without confirmation in web mode, and the model decides which window is in focus.
- `.gitignore` excludes `web/config.json`, `memory.json`, `chats.json` and `*.bak*`, but it does not list `vault.enc`.
  Do not commit it. `web/chats.json` and `memory.json` store your conversations in plain text.

## Recommendations

1. Run it on a PC and Windows account you can afford to lose access to, ideally a separate standard (non-admin) account
   or a VM, with nothing important in the folders it can reach.
2. Prefer "безопасный" mode in the console. Treat web mode and "авто" as handing full control to the model.
3. Use a long, unique web password (it is also your vault master password). Keep the server on `127.0.0.1` and put
   authenticated access (such as Tailscale with ACLs) in front of it; never open port 5000 on the router.
4. Keep the vault small and do not store passwords you cannot afford to lose. Protect the disk with BitLocker or similar.
5. Review `skills/` before running; remove skills you do not understand. Be careful with generated skills.
6. Do not let the bot browse untrusted pages while a vault or logged-in sessions are available.

## Reporting a vulnerability

Please report security problems privately through GitHub: open the repository's **Security** tab and choose
**Report a vulnerability**, or go to https://github.com/Vobank/MyBot/security/advisories/new. Please do not open a
public issue for an exploitable problem. Include what you did, what you expected and what happened. Do not include real
passwords or vault files. Only the current version in the default branch is supported.
