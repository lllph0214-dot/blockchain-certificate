# 基於區塊鏈的數位證明驗證系統

這是一個防假證書平台 MVP。它可以用 demo 模式在本機展示，也可以填入 Sepolia 設定後把證書 Hash 寫到 Ethereum Sepolia 測試鏈。

## 專案結構

```text
frontend/
  index.html        # 使用者介面
  styles.css        # 版面樣式
  app.js            # 發證、驗證、QR Code、掃描邏輯
backend/
  main.py           # FastAPI API
  blockchain.py     # Web3.py / Sepolia 上鏈邏輯
  storage.py        # 本地 JSON 資料儲存
  requirements.txt  # Python 套件
contracts/
  CertificateRegistry.sol
.env.example        # Sepolia 設定範例
```

## Demo 模式啟動

Demo 模式不需要 MetaMask、不需要測試 ETH，適合先展示完整流程。

```powershell
D:
cd \區塊鏈
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

然後開啟：

```text
D:\區塊鏈\frontend\index.html
```

## Sepolia 線上鏈模式

### 1. 準備 MetaMask

1. 安裝 MetaMask。
2. 建立一個專題用錢包。
3. 切換到 Sepolia testnet。
4. 到 Sepolia faucet 領測試 ETH。

### 2. 取得 RPC URL

可以用 Infura、Alchemy 或其他 Ethereum RPC 服務建立 Sepolia endpoint。

範例格式：

```text
https://sepolia.infura.io/v3/YOUR_PROJECT_ID
```

### 3. 部署智能合約

1. 打開 Remix IDE。
2. 新增 `CertificateRegistry.sol`。
3. 貼上 `contracts/CertificateRegistry.sol` 的內容。
4. 編譯 Solidity `0.8.20` 或以上版本。
5. 用 MetaMask 連到 Sepolia。
6. Deploy 合約。
7. 複製部署後的合約地址。

### 4. 建立 .env

把 `.env.example` 複製成 `.env`：

```powershell
copy .env.example .env
```

然後編輯 `.env`：

```text
CHAIN_ID=11155111
SEPOLIA_RPC_URL=https://sepolia.infura.io/v3/YOUR_PROJECT_ID
PRIVATE_KEY=YOUR_METAMASK_PRIVATE_KEY_WITHOUT_0X
CONTRACT_ADDRESS=YOUR_DEPLOYED_CONTRACT_ADDRESS
```

注意：`PRIVATE_KEY` 不要給別人，也不要放到 GitHub。

### 5. 安裝依賴

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 6. 重新啟動後端

如果後端正在跑，先按 `Ctrl + C` 關掉，再重新啟動：

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

確認狀態：

```text
http://127.0.0.1:8000/api/blockchain/status
```

如果成功，會看到：

```json
{
  "mode": "sepolia",
  "connected": true,
  "chain_id": 11155111
}
```

## 系統流程圖

```mermaid
flowchart TD
    A[發證單位] --> B[輸入證書資料]
    B --> C[FastAPI 產生 SHA-256 Hash]
    C --> D{是否設定 Sepolia}
    D -->|是| E[寫入 Sepolia 智能合約]
    D -->|否| F[Demo 本地儲存]
    E --> G[產生 QR Code]
    F --> G
    G --> H[使用者掃描或輸入證書 ID]
    H --> I[查詢 API / 區塊鏈]
    I --> J[顯示有效或無效]
```

## 系統架構圖

```mermaid
flowchart LR
    U[使用者 / 發證單位] --> FE[HTML / CSS / JavaScript 前端]
    FE --> API[FastAPI 後端 API]
    API --> DB[本地 JSON 資料]
    API --> WEB3[Web3.py]
    WEB3 --> ETH[Sepolia Ethereum 測試鏈]
    ETH --> SC[CertificateRegistry 智能合約]
```

## 核心原理

系統不把整張證書放到鏈上，而是把證書資料產生的 SHA-256 Hash 寫入鏈上。Hash 是證書的數位指紋，只要姓名、證書名稱、日期或發證單位被改動，Hash 就會不同，因此可以用來判斷證書是否被竄改。

## 部署成其他人可用的線上網站

這個專案現在已經支援「前端 + 後端同一個網址」。部署後，別人只要打開 Render 或 Railway 給你的網址，就能使用發證、驗證與 QR Code 功能。

### Render 部署方式

1. 把整個 `D:\區塊鏈` 資料夾上傳到 GitHub repository。
2. 到 Render 建立帳號。
3. 選 `New Web Service`。
4. 連接你的 GitHub repository。
5. Render 會讀取 `render.yaml`，自動使用：

```text
Build Command: pip install -r backend/requirements.txt
Start Command: uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

6. 按 Deploy。
7. 部署完成後，Render 會給你一個網址，例如：

```text
https://blockchain-certificate-verifier.onrender.com
```

打開這個網址就會看到防假證書驗證平台。

### 線上 Demo 模式

如果沒有設定 `.env` 或環境變數，網站會跑 demo 模式。這可以讓其他人直接測試發證和驗證，但資料存在雲端主機的本地檔案中，免費平台重啟後可能會清空。

### 線上 Sepolia 模式

如果你要線上版本真的寫入 Sepolia，請在 Render 的 Environment Variables 加入：

```text
CHAIN_ID=11155111
SEPOLIA_RPC_URL=你的 Sepolia RPC URL
PRIVATE_KEY=你的專題錢包私鑰，不要加 0x
CONTRACT_ADDRESS=你的 Sepolia 合約地址
```

注意：不要把 `.env` 上傳到 GitHub。私鑰只能放在 Render 的 Environment Variables。

## 不用 Remix：用 Python 直接部署 Sepolia 合約

如果你不想使用 Remix，可以用內建腳本部署合約。

### 1. 建立 .env

```powershell
D:
cd \區塊鏈
copy .env.example .env
```

編輯 `.env`，先填這三個：

```text
CHAIN_ID=11155111
SEPOLIA_RPC_URL=你的 Sepolia RPC URL
PRIVATE_KEY=你的專題錢包私鑰，不要加 0x
CONTRACT_ADDRESS=
```

`CONTRACT_ADDRESS` 先留空，部署腳本會自動填入。

### 2. 安裝部署工具

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. 部署智能合約到 Sepolia

```powershell
.\.venv\Scripts\python.exe scripts\deploy_contract.py
```

成功後會顯示：

```text
Contract deployed: 0x...
Updated D:\區塊鏈\.env with CONTRACT_ADDRESS.
```

它也會顯示 Etherscan 交易連結，你可以打開確認鏈上紀錄。

### 4. 啟動網站

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

打開：

```text
http://127.0.0.1:8000
```

此時右上角應該會顯示：

```text
API 已連線｜Sepolia
```

### 5. A 發給 B 證書

A 在發證區輸入：

```text
姓名：B 的姓名
證書名稱：例如 區塊鏈專題完成證書
發證日期：日期
發證單位：A 的單位
```

按「建立證書」後，系統會：

```text
產生證書 ID
產生 SHA-256 Hash
呼叫 Sepolia 智能合約
把證書 ID + Hash + 發證單位寫到鏈上
回傳交易 Hash
產生 QR Code
```

### 6. 查驗

任何人可以用：

```text
證書 ID
QR Code
```

查驗結果會顯示有效或無效。Sepolia 模式下，也會顯示 Etherscan 交易連結。
