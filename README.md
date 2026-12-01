# Cosmic Mail

Cosmic Mail is a static, browser-based email client with a Cosmic-inspired interface. It can create receive-only inboxes through the configured external mail relay and keeps a local encrypted copy of messages in the current browser.

## Features

- Every new mailbox uses DuckMail's public `@duckmail.sbs` domain. Cosmic Mail does not silently switch to another domain.
- DuckMail address names require at least 3 characters. The local encrypted-vault passcode requires at least 6 characters.

- Create up to five receive-only @duckmail.sbs addresses and switch between them.
- Refresh and automatically poll the active mailbox for incoming messages.
- Browse the Inbox, Starred, and Trash, and search downloaded message content, senders, recipients, and subjects.
- Download incoming attachments through the authenticated provider API after clicking Download.
- Compose or reply by opening a draft in the device's configured email app.
- Keep remote images blocked until the reader explicitly chooses to load them.
- Encrypt the local mailbox with AES-GCM (256-bit key), using a PBKDF2-SHA-256 key derived from the passcode.
- Store the encrypted vault in IndexedDB, with migration support for the earlier localStorage vault.
- Show connection status, handle offline/reconnect events, and abort stalled mail-service requests.

## Important limitations and privacy notes

True in-app sending from a Cosmic Mail address requires a separate outbound provider, a sender domain verified by its owner, and a server-side secret. Putting an outbound provider API key in this static frontend would expose it to every visitor.

- **Provider is receive-only:** DuckMail's published API explicitly says it has no email-sending endpoint. Cosmic Mail's Compose and Reply buttons therefore open a `mailto:` draft in the device's configured email app. That app sends from its own account, not from the temporary Cosmic Mail address. This is not in-app sending.
- **Attachments:** files can now be downloaded individually from message details. The app does not preview, execute, scan, or automatically open downloaded files. Only open files from senders you trust.
- **External services:** new inboxes use DuckMail through the configured relay endpoint in `app.js`; older saved Mail.tm inboxes remain supported. The relay and mail providers are separate services and may process connection data (including IP addresses), mailbox details, and message content under their own policies. Cosmic Mail cannot promise that those services keep no logs.
- **Local-only vault:** the encrypted mailbox is stored in this browser on this device. It does not sync through Cosmic Cloud or automatically move to another browser/device.
- **No passcode recovery:** the passcode is not uploaded by this app. If it is forgotten, the encrypted local vault cannot be unlocked.
- **Provider retention:** message retention is controlled by the external provider and can change. Cosmic Mail tries to download messages into the local vault, but a message may expire or be removed before it is collected. The local vault is not a guaranteed backup.
- **Not for sensitive mail:** this is a lightweight client built around third-party temporary-mail services, not a hardened or independently audited email provider.

## Run locally

The project has no build step or package dependencies. Serve this folder over HTTP or HTTPS (for example, `python -m http.server 8000`) and open `http://localhost:8000`. A secure browser context is required for the Web Crypto APIs used by the vault; localhost is treated as secure by modern browsers.

## Cosmic app integration

The `cosmic-app.json` file contains the registry entry for Cosmic's `apps/apps.json` format. Place the app files together at `apps/cosmic-mail/` and add that registry object when updating the Cosmic catalog. The HTML references local CSS and JavaScript with relative paths, so they continue to resolve from the nested app path and an embedded app view. No parent-app globals or Cosmic account credentials are required.

Cosmic Mail deliberately keeps its mailbox in its own encrypted IndexedDB vault. It does not replace, mirror, or alter Cosmic's existing account, profile, or cloud-save systems. Browser storage can be partitioned when an app is embedded; users may need to keep the app in the same browser context to retain its local vault.

## Validation

Run:

```sh
node --check app.js
python scripts/validate.py
```

GitHub Actions runs the syntax and structural checks on pushes and pull requests to `main`. It also runs a live DuckMail/CORS smoke test as an advisory check, because a third-party relay outage should not block unrelated app changes.
