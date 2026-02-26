LAST_MODIFIED = """== pop2gmail == Last modified: 2026/02/26 08:24:51
    """

import poplib
import imaplib
import email
import time
import os
import json
import glob
import importlib.util
import sys
from datetime import datetime
from email.header import decode_header
from email.utils import parsedate_to_datetime

# === 核心修復：解決 line too long 錯誤 ===
poplib._MAXLINE = 2048576  # 設定為 2MB，足以處理極長標頭或附件 

UID_FILE = "/data/uids.json"

class Logger(object):
    """自定義 Logger，將 print 的內容同時輸出至終端機與當天的 log 檔案"""
    def __init__(self):
        self.terminal = sys.stdout

    def write(self, message):
        self.terminal.write(message)
        # 產生 log_yymmdd.txt 檔名
        log_filename = f"/data/log_{datetime.now().strftime('%y%m%d')}.txt"
        with open(log_filename, "a", encoding="utf-8") as f:
            f.write(message)

    def flush(self):
        self.terminal.flush()

# 取代系統預設輸出
sys.stdout = Logger()
print(LAST_MODIFIED, flush=True)

def get_imap_time(msg):
    """提取郵件原始時間，保留正確排序"""
    try:
        date_str = msg.get("Date")
        if date_str:
            dt = parsedate_to_datetime(date_str)
            return dt.strftime("%d-%b-%Y %H:%M:%S %z")
    except: pass
    return None

def decode_mime_header(s):
    """處理中文標題解碼"""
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

def process_config(cfg, known_uids, debug_mode):
    name_prefix = cfg['NAME']
    print(f"--- Processing: {name_prefix} (Debug: {debug_mode}) ---", flush=True)
    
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

                # 存檔點
                save_uids(known_uids)

                # 偵測是否需要在處理完一封信後中斷 (Debug 模式需 break)
                if not skip_mode and debug_mode:
                    break 
        # 跳過模式完成後，一次性存檔
        if skip_mode:
            save_uids(known_uids)
            print(f"  [Done] All existing mails indexed.", flush=True)

        pop_conn.quit()
    except Exception as e:
        error_msg = str(e)
        # 將錯誤向上拋出，讓主迴圈決定是否觸發冷卻模式
        raise Exception(error_msg)

# 主迴圈
print(f"=== MULTI-CONFIG IMAP SYNC STARTED AT {datetime.now()} ===", flush=True)
while True:
    # 檢查資料夾下是否有檔名為 DEBUG 的檔案
    debug_mode = os.path.exists("DEBUG")
    
    # 搜尋目錄下所有 mail*.py 檔案
    config_files = glob.glob("mail*.py")
    quota_triggered = False

    for f_path in config_files:
        # 每次重新 Load UIDs 確保手動修改後能即時反映
        known_uids = load_uids() 
        spec = importlib.util.spec_from_file_location("config", f_path)
        cfg_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_module)
        
        if hasattr(cfg_module, 'CONFIG'):
            try:
                process_config(cfg_module.CONFIG, known_uids, debug_mode)
            except Exception as e:
                error_str = str(e)
                print(f"  POP Error: {error_str}", flush=True)
                # 偵測流量超出限制 (b'-ERR over download quota')
                if "over download quota" in error_str.lower():
                    quota_triggered = True

    if quota_triggered:
        # 觸發流量防禦：強制休息 30 分鐘（1800 秒）
        print(f"  [QUOTA ALERT] 觸發流量限制！進入冷卻防禦模式，休息 30 分鐘...", flush=True)
        time.sleep(1800)
    else:
        # 根據模式決定延遲時間：Debug 10秒 / Normal 60秒
        loop_delay = 10 if debug_mode else 60
        time.sleep(loop_delay)