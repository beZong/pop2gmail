print("""== pop2gmail == Last modified: 2026/02/24 20:26:51
    """)

import poplib
import imaplib
import email
import time
import os
import json
import glob
import importlib.util
from email.header import decode_header
from email.utils import parsedate_to_datetime

UID_FILE = "/data/uids.json"

def get_imap_time(msg):
    try:
        date_str = msg.get("Date")
        if date_str:
            dt = parsedate_to_datetime(date_str)
            return dt.strftime("%d-%b-%Y %H:%M:%S %z")
    except: pass
    return None

def decode_mime_header(s):
    if not s: return ""
    try:
        parts = decode_header(str(s))
        return "".join([d.decode(c or "utf-8", errors="ignore") if isinstance(d, bytes) else d for d, c in parts])
    except: return str(s)

def load_uids():
    """讀取 UID 字典，若檔案不存在或格式錯誤則回傳空字典"""
    if os.path.exists(UID_FILE):
        with open(UID_FILE, "r", encoding="utf-8") as f:
            try: 
                data = json.load(f)
                return data if isinstance(data, dict) else {}
            except: return {}
    return {}

def save_uids(uids_dict):
    """將 UID 字典存入檔案，使用 indent 增加可讀性"""
    os.makedirs(os.path.dirname(UID_FILE), exist_ok=True)
    with open(UID_FILE, "w", encoding="utf-8") as f:
        # sort_keys=True 讓檔案內容更有序
        json.dump(uids_dict, f, ensure_ascii=False, indent=4, sort_keys=True)

def process_config(cfg, known_uids):
    name_prefix = cfg['NAME']
    print(f"--- Processing: {name_prefix} ---", flush=True)
    
    # 檢查是否為該 CONFIG NAME 的第一次執行
    is_first_run = not any(key.startswith(f"{name_prefix}_") for key in known_uids)
    skip_mode = is_first_run and cfg.get("SKIP_EXISTING", False)

    if skip_mode:
        print(f"  [First Run] SKIP_EXISTING is True. Indexing all current mails without uploading...", flush=True)
    try:
        # 連接 POP3
        pop_conn = poplib.POP3_SSL(cfg['POP_HOST'])
        pop_conn.user(cfg['POP_USER'])
        pop_conn.pass_(cfg['POP_PASS'])
        
        resp, listings, _ = pop_conn.uidl()
        
        # 決定 IMAP 標記 (已讀/未讀)
        imap_flags = '\\Seen' if cfg.get('MARK_AS_READ', True) else ''

        for item in listings:
            num, uid = item.decode().split()
            # 加上配置名稱作為 UID 前綴，防止不同帳號 UID 衝突
            unique_key = f"{name_prefix}_{uid}"
            
            if unique_key not in known_uids:
                # 抓取郵件內容以獲取 Subject 作為紀錄
                _, lines, _ = pop_conn.retr(num)
                raw_bytes = b"\n".join(lines)
                msg = email.message_from_bytes(raw_bytes)
                subject = decode_mime_header(msg.get("Subject"))

                if skip_mode:
                    # 模式 A：僅索引不傳送
                    known_uids[unique_key] = f"[SKIPPED] {subject}"
                    print(f"  [Skip] Indexed: {subject}", flush=True)
                else:
                    # 模式 B：正常同步
                    orig_time = get_imap_time(msg)
                    internal_date = f'"{orig_time}"' if orig_time else imaplib.Time2Internaldate(time.time())

                    try:
                        mail_imap = imaplib.IMAP4_SSL(cfg['IMAP_SERVER'])
                        mail_imap.login(cfg['IMAP_USER'], cfg['IMAP_PASS'])
                        
                        if cfg.get('APPEND_INBOX', True):
                            mail_imap.append("INBOX", imap_flags, internal_date, raw_bytes)
                        
                        result, folders = mail_imap.list(pattern=f'"{cfg["TARGET_LABEL"]}"')
                        if not folders: mail_imap.create(cfg["TARGET_LABEL"])
                        mail_imap.append(cfg["TARGET_LABEL"], imap_flags, internal_date, raw_bytes)
                        
                        mail_imap.logout()
                        known_uids[unique_key] = subject
                        print(f"  [OK] {subject}", flush=True)
                    except Exception as imap_err:
                        print(f"  IMAP Error: {imap_err}", flush=True)
                        continue # 發生錯誤則不存入 UID，下次重試

                # 如果不是跳過模式，保留「一次一封」的 break 邏輯 (可視需求移除)
                if not skip_mode:
                    save_uids(known_uids)
                    break 
        
        # 跳過模式完成後，一次性存檔
        if skip_mode:
            save_uids(known_uids)
            print(f"  [Done] All existing mails indexed.", flush=True)

        pop_conn.quit()
    except Exception as e:
        print(f"  POP Error: {e}", flush=True)

# 主迴圈
print("=== MULTI-CONFIG IMAP SYNC (With SKIP Option) STARTED ===", flush=True)
while True:
    # 搜尋目錄下所有 mail*.py 檔案
    config_files = glob.glob("mail*.py")
    for f_path in config_files:
        # 每次重新 Load UIDs 確保手動修改後能即時反映
        known_uids = load_uids() 
        spec = importlib.util.spec_from_file_location("config", f_path)
        cfg_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_module)
        if hasattr(cfg_module, 'CONFIG'):
            process_config(cfg_module.CONFIG, known_uids)
    time.sleep(10)