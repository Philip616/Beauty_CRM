# 🏥 美容診所管理與 AI 肌膚分析系統 (Beauty Clinic CRM & AI Skin Analysis)

本專案是一款專為美容診所設計的整合型管理系統（CRM）。系統結合了**電腦視覺（Computer Vision）**與**生成式 AI（Gemini 2.5 Flash）**，提供病患建檔、單日預約排程管理，以及極具臨床參考價值的定量與定性 AI 肌膚分析服務。

---

- **開發語言**：Python 3.12+
- **套件與環境管理**：[uv](https://github.com/astral-sh/uv) (極速 Python 套件管理器)
- **使用者介面**：[Gradio 5](https://gradio.app/)
- **影像處理與 CV**：OpenCV-Python-Headless, Scikit-learn (FastICA), NumPy
- **資料庫與 ORM**：SQLAlchemy (SQLite 驅動)
- **AI 整合**：Google GenAI, Python-Dotenv

---

## 快速開始 (Local Development)

### 1. 安裝環境管理器 `uv`
本專案全面使用 `uv` 進行依賴項與虛擬環境管理。若尚未安裝 `uv`，請在終端機執行：
```bash
# macOS / Linux
curl -LsSf https://astral-sh/uv/install.sh | sh
```

### 2. 複製專案與安裝依賴項
```bash
# 複製專案 (請依實際路徑調整)
cd beauty_sys

# 使用 uv 一鍵安裝依賴項並建立虛擬環境 (.venv)
uv sync
```

### 3. 配置環境變數
在專案根目錄下，將 `.env.example` 複製為 `.env`：
```bash
cp .env.example .env
```
編輯 `.env` 並填入您的 Google API Key：
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

### 4. 啟動應用程式
使用 `uv` 執行主程式：
```bash
uv run src/app.py
```
啟動成功後，終端機會顯示本機存取網址，預設為：  
👉 **`http://localhost:7860`**

---

## 🐳 Docker 容器化部署 (Production Deployment)

本專案支援 Docker 與 Docker Compose 部署，並透過**磁碟卷映射（Volume Mapping）**實現 SQLite 資料庫與生成熱力圖的持久化儲存。

### 方式 A：使用 Docker Compose 一鍵部署（推薦）

確保您的主機已安裝 Docker 與 Docker Compose。

1. **配置主機 `.env` 檔案**：
   比照本機開發，在專案目錄下建立包含真實 `GOOGLE_API_KEY` 的 `.env` 檔案。

2. **一鍵啟動**：
   ```bash
   docker-compose up -d --build
   ```

3. **查看運作狀態**：
   ```bash
   docker-compose ps
   ```

4. **關閉服務**：
   ```bash
   docker-compose down
   ```

> [!NOTE]
> * **資料持久化**：Docker Compose 會自動將容器內的 `/app/data` 對應到宿主機根目錄下的 `./data`。資料庫檔案 `beauty_crm.db` 與所有分析照片均安全地儲存在此處，即便容器重啟或刪除重建，資料依然保留。
> * **自動初始化**：容器啟動時，會透過 `entrypoint.sh` 自動偵測並初始化 SQLite 資料表，免去手動操作。

---

### 方式 B：使用原生 Docker 映像檔編譯與啟動

1. **編譯映像檔**：
   ```bash
   docker build -t beauty_crm:latest .
   ```

2. **啟動容器**（對應 Port 7860 並載入環境變數與持久化目錄）：
   ```bash
   docker run -d \
     -p 7860:7860 \
     --env-file .env \
     -v $(pwd)/data:/app/data \
     --name beauty_crm_app \
     beauty_crm:latest
   ```
