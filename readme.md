# pop2gmail-pro

A self-hosted, lightweight Docker solution to synchronize Raw EML emails from POP3 servers (without IMAP or forwarding support) directly to Gmail.

[中文版 Chinese Version](readme_zh.md)

# Introduction

As of **January 2026**, Google has officially discontinued the ability for Gmail Web to fetch third-party emails via POP3 ("Check mail from other accounts"). This project provides a Dockerized Python solution to fill this gap.

It is specifically designed for mail servers like **NTU (ccms.ntu.edu.tw)** that:

  * Do not support IMAP.
  * Do not support automatic mail forwarding.
  * Are no longer accessible via Gmail's built-in POP fetcher.

\*\* This project was collaboratively developed with ChatGPT and Gemini.

------------------------------------------------------------------------

# System Architecture

```text
POP3 Server -> Python Fetcher (Docker) -> Gmail IMAP (Append)
```

The system uses **IMAP `append`** instead of SMTP forwarding to ensure:

  * **100% Data Integrity**: Raw EML headers and attachments are preserved.
  * **Zero Spam Risk**: Since emails are "pushed" directly into your Gmail account via IMAP, they bypass SPF/DKIM verification filters that often block traditional forwarding.

## Key Features

-   **popfetch (Python)**: Acts as the fetcher. It connects via POP3 SSL
    to the mail server (polling every 10 seconds during testing),
    compares against `uids.json` to prevent duplicates, and pushes new
    messages to Gmail via IMAP.

-   **Multi-config support**: The main program automatically detects
    `mail*.py` configuration files.

-   **Direct IMAP upload**: Bypasses SMTP to avoid SPF/DKIM issues.

-   **Automatic labeling**: Imported mail can be categorized under
    specific Gmail labels and optionally placed in Inbox.

-   **Readable UID**: `uids.json` as dictionary format for
    easier maintenance.

-   **First-Run Skip Mode**: Option to index existing old mail without syncing thousands of historical messages
------------------------------------------------------------------------

## Solution Comparison

| Feature | SMTP Forwarding | IMAP `append` (This Project) |
| :--- | :--- | :--- |
| **Message Integrity**  | Headers may be modified | **100% original EML preserved** |
| **Spam Risk** | High (SPF mismatch) | **None** (direct database write) |
| **Sender Identity** | Often shows your own address | Shows original sender |
| **Attachments** | Requires complex MIME handling | Preserved automatically |

-----

# Getting Started

## 1\. Prerequisites

  * Source POP3 server details (Host, User, Pass).
  * Target Gmail account with **IMAP Access Enabled**.
  * A Google **App Password** (16-digit).

------------------------------------------------------------------------

## 2\. How to obtain a Gmail App Password

To obtain a 16-character Gmail App Password, you must enable 2-Step
Verification in your Google Account.

### Step 1: Enable 2-Step Verification

1.  Visit https://myaccount.google.com/
2.  Go to **Security**
3.  Enable **2-Step Verification**

### Step 2: Generate App Password

1.  Return to Security page
2.  Search for **App Passwords**
3.  Name it (e.g., pop2gmail for John)
4.  Click Create
5.  Copy the 16-character password

> Note: The password is shown only once.

### Step 3: Enable IMAP in Gmail

1.  Open Gmail Web
2.  Settings → See all settings
3.  Forwarding and POP/IMAP
4.  Enable IMAP
5.  Save changes

------------------------------------------------------------------------

# Configuration

Create a file named `mail_abc.py` (or any name starting with `mail_`) in the project directory.

``` python
CONFIG = {
    "NAME": "john@abc",              # Unique identifier for this account
    
    # Source POP3 Settings
    "POP_HOST": "mail.example.com",
    "POP_USER": "pop_user_name",
    "POP_PASS": "MY POP password",

    # Destination Gmail IMAP Settings
    "IMAP_SERVER": "imap.gmail.com",
    "IMAP_USER": "your_gmail@gmail.com",
    "IMAP_PASS": "xxxx xxxx xxxx xxxx", # Gmail App Password (either with or without spaces)

    # Sync Options
    "TARGET_LABEL": "john@abc",     # Gmail Label name, to identify imported emails
    "APPEND_INBOX": True,           # Also show in the Inbox?
    "MARK_AS_READ": False,          # Mark as read upon import?
    "SKIP_EXISTING": True,          # Skip historical emails on the first run?
}
```

## Important Options:

  * **NAME**: Used to identify the account in `uids.json`. **Do not change this** once syncing has started to avoid duplicate downloads.
  * **SKIP\_EXISTING**: If `True`, the first time this `NAME` is detected, the script will index all current emails on the server into `uids.json` without uploading them to Gmail. This prevents syncing years of old mail.

-----

## SKIP_EXISTING Logic

When adding a new mailbox, you typically do not want to re-import
thousands of historical emails.

If `"SKIP_EXISTING": True` and the NAME is not found in `uids.json`, the
program enters skip mode:

-   Quickly indexes all POP UIDs
-   Does not upload to IMAP
-   Marks them as processed
-   Then resumes normal polling

To re-import old mail:

1.  Delete relevant NAME entries in `uids.json`
2.  Set SKIP_EXISTING to False
3.  Restart container

------------------------------------------------------------------------

# Deployment

## Files Structure

```text
.
├── docker-compose.yml
├── Dockerfile
├── popfetch.py
├── mail_abc.py        <-- Your config
└── data/
    └── uids.json      <-- Auto-generated tracking file
```

## Launch Commands

``` bash
# shut down docker containers
docker compose down

# Build and start the containers
docker compose up -d --build

# Start the containers
docker compose up -d

# Check running status
docker ps

# View real-time logs
docker logs -f popfetch
```

Reset: delete `data/uids.json`

------------------------------------------------------------------------

# Maintenance & Tweaking

## How to re-fetch a specific email?

1.  Open `data/uids.json`.
2.  Find the line containing the subject of the email you want to re-fetch.
3.  Delete that specific line (or entry) and save the file.
4.  The script will automatically pick it up in the next 10-second loop.

## How to reset an account?

1.  Delete all entries in `uids.json` starting with that account's `NAME`.
2.  Set `"SKIP_EXISTING": False` in your config.
3.  Restart the container.

------------------------------------------------------------------------

# Future Plans

## Todo

-   Debug switch

## Roadmap

-   IMAP source fetch support
-   VPS deployment guide

------------------------------------------------------------------------

# Background

Starting January 2026, Google discontinued Gmail web POP fetching of
third-party accounts and Gmailify.

This project provides a sustainable workaround using self-hosted POP →
IMAP synchronization.

# Alternative Solutions Comparison

  ---------------------------------------------------------------------------
  Solution      Web Inbox   Open Source  Technical Level  Continuous POP/IMAP
  ------------- ----------- ------------ ---------------- -------------------
  Cloud         Yes         Partial      Low              Yes
  Aggregators                                             

  Forwarding    Gmail Inbox No           Low              Yes
  Services                                                

  Self-hosted   Yes         Yes          High             Yes
  Mail Server                                             
  ---------------------------------------------------------------------------

------------------------------------------------------------------------

# Automation Tools Comparison

  Tool            Direct POP/IMAP Fetch   Automation   Self-hosted
  --------------- ----------------------- ------------ -------------
  IFTTT           No                      Yes          No
  Zapier (IMAP)   Yes                     Yes          Partial
  n8n             Yes                     Yes          Yes

\[cite[^]*?\]