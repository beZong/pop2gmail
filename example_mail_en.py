# mail_by.py

# rename to mail_###.py (without leading _ )
# for production, set "DEBUG": False

CONFIG = {
    "NAME": "john@abc",              # Unique identifier for this account

    # POP 來源
    "POP_HOST": "mail.example.com",
    "POP_USER": "pop_user_name",
    "POP_PASS": "MY POP password",
    
    # IMAP 目的地 (gmail)
    "IMAP_SERVER": "imap.gmail.com",
    "IMAP_USER": "your_gmail@gmail.com",
    "IMAP_PASS": "xxxx xxxx xxxx xxxx", # Gmail App Password (either with or without spaces)

    # 選項設定
    "TARGET_LABEL": "john@abc",     # Gmail Label name, to identify imported emails
    "APPEND_INBOX": True,           # Also show in the Inbox?
    "MARK_AS_READ": False,          # Mark as read upon import?
    "SKIP_EXISTING": True,          # Skip historical emails on the first run?
}