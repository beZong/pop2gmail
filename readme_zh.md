[英文版 English Version Readme](readme.md)

# 簡介

本專案旨在解決 Gmail 即將停止 POP 查看外部信箱功能的限制，透過 Docker Compose 部屬的 Python 腳本將原始郵件 (Raw EML) 直接同步至 Gmail，確保 100% 格式完整且不觸發垃圾信檢查。

針對不支援 IMAP 與自動轉寄的 POP mail server，例如：台大計中（ccms.ntu.edu.tw），建立一套自託管的解決方案。

** 本專案以 ChatGPT 及 Gemini 協作開發

## 系統架構
```
POP3 -> Python -> IMAP
```

該系統透過 **Docker Compose** 部署 Python 腳本，包含以下主要功能：
  * **popfetch (Python)**：扮演抓取者的角色。它透過 POP3 SSL 連線至郵件伺服器（測試階段每 10 秒輪循），比對 `uids.json` 確保不重複抓取，並將新郵件內容透過 IMAP 推送到 gmail
  
  * **多設定檔支援**：主程式自動偵測 `mail*.py` 設定檔。
  * **IMAP 直接上傳**：繞過 SMTP，解決 SPF/DKIM 驗證問題。
  * **自動標籤化**：依設定自動將郵件「歸類至指定標籤」及「是否進入收件匣」。
  * **UID 可讀化**：`uids.json` 採字典格式，方便手動維護。
  * **首次運行跳過模式** ：可選擇對現有舊郵件進行索引，而無需同步數千條歷史郵件。

### 方案優點比較

| 特性 | SMTP 轉寄 (備選方案) | IMAP `append` (此方案) |
| :--- | :--- | :--- |
| **信件完整性** | 可能會被 SMTP 伺服器修改 Header | **100% 原始 EML 內容** |
| **垃圾信風險** | 極高 (SPF 不匹配) | **零** (直接寫入資料庫) |
| **寄件者顯示** | 顯示為轉寄者或原始寄件者(易報錯) | 顯示為原始寄件者，像你自己收的一樣 |
| **附件處理** | 需考慮 MIME 編碼 | 自動保留所有附件與格式 |

# 入門

## 1. 準備事項

* 來源 POP3 伺服器詳細資料（主機、使用者名稱、密碼）。

* 已啟用 IMAP 存取的目標 Gmail 帳戶。

* Google 應用程式密碼（16 位元）。

## 2. 如何取得 Gmail 應用程式密碼

要取得 Gmail 的 **16 位元應用程式密碼 (App Password)**，您必須先確保 Google 帳號已經開啟「兩步驟驗證」。這組密碼是專門給像 Python 腳本這種不支援 Google 登入介面的程式使用的。

以下是獲取步驟：

### 第一步：開啟兩步驟驗證 (2-Step Verification)
如果您的帳號尚未開啟此功能，將無法看到應用程式密碼的選項。
1. 前往 [Google 帳號設定](https://myaccount.google.com/)。
2. 點擊左側選單的 **「安全性」 (Security)**。
3. 在「登入 Google 的方式」區塊中，找到 **「兩步驟驗證」** 並依照說明完成設定。

---

### 第二步：產生應用程式密碼
1. 開啟兩步驟驗證後，回到 **「安全性」** 頁面。
2. 在搜尋欄輸入 **「應用程式密碼」**，或在「兩步驟驗證」的最下方找到該選項。
3. **設定名稱**：給它一個好辨認的名字（例如：`pop2gmail for John`）。
4. 點擊 **「建立」 (Create)**。
5. **複製密碼**：螢幕會跳出一個黃色框框，裡面有一組 **16 個字元的序號**（例如：`abcd efgh ijkl mnop`）。

> **重要筆記：**
> * 這組密碼**只會出現這一次**。請立刻複製並貼上到您的 `mail_###.py` 中。
> * 輸入到程式時，中間的**空格可以省略**（例如 `abcdefghijklmnop`）。

---

### 第三步：檢查 Gmail IMAP 權限
為了讓 Python 能順利把信「推」進去，還需要確認 Gmail 允許 IMAP 連線：
1. 開啟 [Gmail 網頁版](https://mail.google.com/)。
2. 點擊右上角 **「設定 (齒輪)」** -> **「查看所有設定」**。
3. 切換到 **「轉寄和 POP/IMAP」** 標籤。
4. 找到 **「IMAP 存取」**，確認已勾選 **「啟用 IMAP」**。
5. 點擊頁面最下方的 **「儲存變更」**。

---

### 下一步建議
拿到密碼後，請將其填入 `mail_###.py` 的 `IMAP_PASS` 變數中。

``` py
CONFIG = {
    #  ...
    "IMAP_PASS": "xxxx xxxx xxxx xxxx", # Gmail 應用程式密碼，16位
    # ...
}
```

# 設定檔

系統架構為 **「主程式 + 多個設定檔」** 的模式。主程式會自動掃描 mail 開頭的設定檔（例如 mail_abc.py, mail_work.py），並根據每個檔案內的個別選項（如是否進收件匣、是否標記已讀）執行同步。

```python
CONFIG = {
    "NAME": "john@abc",
    # POP 來源    
    "POP_HOST": "ccms.ntu.edu.tw",
    "POP_USER": "pop_user_name",
    "POP_PASS": "MY POP password",
    
    # IMAP 目的地    
    "IMAP_SERVER": "imap.gmail.com",
    "IMAP_USER": "your_gmail@gmail.com",
    "IMAP_PASS": "xxxx xxxx xxxx xxxx", # Gmail 應用程式密碼 (有無空格皆可)

    # 選項設定
    "TARGET_LABEL": "john@abc",     # 標籤名稱, 識別匯入郵件
    "APPEND_INBOX": True,           # 是否列入收件匣
    "MARK_AS_READ": False,          # 是否標記為已讀
    "SKIP_EXISTING": True,          # 若為第一次執行，跳過所有舊信
}
```
## 特點說明

* 主程式會尋找所有以 `mail` 開頭並以 `.py` 結尾的檔案，並逐一執行。
1.  **獨立性**：您可以為A信箱設定 `APPEND_INBOX: True`，但為另一個廣告較多的信箱設定 `APPEND_INBOX: False`，讓它只出現在標籤裡。
2.  **安全性**：不同帳號的 `UID` 會加上 `NAME` 前綴（如 `john@abc_1234567890`），避免不同伺服器剛好有相同 UID 導致漏抓。
3.  **易擴充**：未來增加第三個信箱時，只需複製一個 `mail_xxx.py` 放到資料夾，不需動到主程式。

## 主要設定項

### NAME

* 其中的 `"NAME": "john@abc"` 用來識別不同的帳號設定, 及避免不同伺服器剛好有相同 UID 導致漏。
  * => **請留意「如何識別」，並且開始抓取郵件後，不要再修改這個欄位**
  
```python
CONFIG = {
    "NAME": "john@abc",
    # ...
}
```
### SKIP_EXISTING

當您新增一個信箱設定檔時，通常不希望程式把過去幾年累積的數千封舊信全部轉寄一次。

選項 `"SKIP_EXISTING": True`。當程式偵測到該 `NAME` 是**第一次出現在 `uids.json`** 時，會進入「快速掃描模式」：不執行 IMAP 上傳，直接將目前伺服器上所有的 UID 標記為已讀（存入 JSON），完成後再開始正常的輪詢。

#### 邏輯說明：

1.  **自動偵測第一次執行**：程式會檢查 `uids.json` 裡有沒有任何以該 `CONFIG["NAME"]` 開頭的 Key。
2.  **快速索引 (Skip Mode)**：
      * 如果是第一次執行且 `SKIP_EXISTING` 為 `True`。
      * 它會進入一個**快速循環**，遍歷 POP3 上所有的信件，抓取標題並直接填入 `uids.json`。
      * **不執行任何 IMAP 指令**（不會連線到 Gmail），所以速度極快。
      * 此模式下**沒有 `break`（一次處理完所有舊信）**。
3.  **後續處理**：
      * 下一個循環開始時，因為 `uids.json` 已經有了紀錄，它會判定為「非第一次執行」。
      * 這時就會回復到一般的運作模式。

#### 這樣設計的好處：

如果您想重新抓取某個信箱的所有舊信，只需：

1.  將 `uids.json` 內該信箱名稱開頭的紀錄全部刪除。
2.  將設定檔的 `SKIP_EXISTING` 改為 `False`。
3.  重啟容器。
    程式就會開始一封一封（每 10 秒一封）地幫您補回信件。

# 部署與維護

```batch
docker-compose.yml
Dockerfile
popfetch.py
mail_abc.py
readme ... .md
```

請在這些檔案的資料夾執行：

```bash
# 停止並移除舊容器
docker compose down

# 重新構建並啟動
docker compose up -d --build

# 列出執行中的容器執行緒
docker ps

# 觀察輸出日誌
docker logs -f popfetch
```
  
  * **啟動指令**：`docker compose up -d --build`。
  * **重置方式**：刪除 `data/uids.json` 即可重新觸發 `SKIP_EXISTING` 流程。

## 如何手動「Tweak (調整)」

  * **重新抓取某封信**：如果您發現某封信轉寄失敗，或您想測試重新抓取，只需打開 `uids.json`，找到該標題對應的一行並**整行刪除**。
  * **辨識來源**：透過 Key 前綴（如 `john@abc`）您可以輕易分辨這封信是來自哪一個配置檔。

# Future Plan

## Todo
* [x] debug switch
* [ ] new label handling
* [ ] json handling
* [ ] POP Error: b'-ERR over download quota'

## roadmap 
* [ ] fetch IMAP source
* [ ] handling large amount of mails ?
* [ ] VPS ?

# 背景
## 源起

從 **2026 年 1 月起**，Google 已正式停止 Gmail 在 **網頁版透過 POP/POP3 方式自動擷取第三方郵件帳戶的功能**（「查看其他帳戶的郵件／POP 擷取」）及 Gmailify 功能，這意味著過去用 Gmail 作為「統一收件匣」自動抓取不同服務（像 Outlook、Yahoo、企業域名等）郵件的做法將不再可行。([GreenGeeks](https://www.greengeeks.com/support/article/gmail-pop3-mail-fetching-discontinued/?utm_source=chatgpt.com))

### 什麼會失效
- Gmail 網頁版 **不再提供**「設定 → 帳戶與匯入 → 檢查其他帳戶（POP）」功能。  
- Gmailify（為外部信箱套用 Gmail 功能）也會停用，但你仍可在手機 App 加外部帳戶 ([Google 支援](https://support.google.com/mail/answer/16604719?utm_source=chatgpt.com))


## 簡單對照：舊 vs 替代

| 功能 | 舊 Gmail POP 擷取 | 替代方案 | 是否仍在 Gmail Webwork |
|------|---------------------|-----------|-------------------------|
| 自動抓取第三方信件 | ❌ 停用 | ✅ 自動轉寄 | 是（以 Gmail 本身接收轉寄信件） |
| 手機端看第三方信件 | ❌ POP | ✅ IMAP in Gmail App | 是（App） |
| 桌機整合多帳戶 | ❌ POP | ✅ 電子郵件客戶端 | 是（客戶端） |
| 批次同步 / 備份 | ❌ POP | ✅ imapsync / 同步工具 | 否（需外部工具） |

### 對照總結

| 方案 | 是否集中線上 Inbox | 是否免費 / 開源 | 技術要求 | 是否可持續抓取 POP/IMAP |
|------|----------------------|------------------|------------|-----------------------------|
| **CloudInbox (雲端聚合)** | ✅ Web Inbox | 部分免費（有付費方案） | 低 | ✅  
| **MailBridge (轉發到 Gmail)** | ❌ 不是 Inbox（靠 Gmail Inbox） | ❌（不是開源） | 低 | ✅  
| **自架 Fetchmail + 自架郵件伺服器** | ✅（需搭配 server/webmail UI） | ✔️ 開源 | 高 | ✅  

---

### AI 建議

- **想要最接近 Gmail 原本 POP3 自動聚合體驗 (Web inbox)**：
  → 使用像 [CloudInbox](https://cloudinbox.cloud/index_en.html?utm_source=chatgpt.com) 這種雲端聚合服務。 

- **想保持 Gmail 介面「統一收信」**：  
  → 使用 [mailbridge.app](https://mailbridge.app/?utm_source=chatgpt.com) 幫你抓取取 + 交給 Gmail 收。

- **想免費且完全自主掌控**：  
  → 自架抓取 + 郵件伺服器（fetchmail/OfflineIMAP + dovecot/mailcow/Zimbra 等）

## IFTTT 與傳統抓信替代方案比較

| 功能/需求 | IFTTT/類自動化 | POP/IMAP 客戶端 / 自架抓信 | 服務型抓信/轉寄 |
|------------|----------------|------------------------------|------------------|
| 主動抓取郵件（POP/IMAP） | ❌ 不支援 | ✔ 支援 | ✔（如 Zapier 的 IMAP trigger |
| 事件觸發與跨服務動作 | ✔ | ❌（需外部程式） | ✔（Zapier 可進一步處理） |
| 自動轉發到其他信箱 | ⚠️ 需先有轉寄 | ✔ | ✔ |  
| 自動通知 / 推播 | ✔ | ✔ | ✔ |  
| 開源/自架 | ⚠️ 可用類似工具如 n8n 自架 | ✔ | ❌（訂閱或付費） |

## IFTTT 或 n8n

| 方案 | 直接抓取 POP/IMAP | 觸發後處理 | 自動化整合 | 是否免費或自架 |
|------|------------------|-------------|---------------|----------------|
| **IFTTT** | ❌ | ✔ | ✔（有限）| ❌（可自架替代） |
| **Zapier (IMAP)** | ✔ | ✔ | ✔ | 部分免費 |
| **n8n (自架)** | ✔ | ✔ | ✔（完全） | ✔ | 
