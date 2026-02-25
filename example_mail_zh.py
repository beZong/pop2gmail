# mail_by.py

# 更名為 mail_###.py (不要以底線 _ 開頭)
# for production, set "DEBUG": False

CONFIG = {
    "NAME": "john@abc",

    # POP 來源
    "POP_HOST": "ccms.ntu.edu.tw",
    "POP_USER": "pop_user_name",
    "POP_PASS": "MY POP password",
    
    # IMAP 目的地 (gmail)
    "IMAP_SERVER": "imap.gmail.com",
    "IMAP_USER": "your_gmail@gmail.com",
    "IMAP_PASS": "xxxx xxxx xxxx xxxx", # Gmail 應用程式密碼 (有無空格皆可)

    # 選項設定
    "TARGET_LABEL": "john@abc",     # 標籤名稱, 識別匯入郵件
    "APPEND_INBOX": True,       # 是否列入收件匣
    "MARK_AS_READ": False,      # 是否標記為已讀
    "SKIP_EXISTING": True,      # 若為第一次執行，跳過所有舊信
}