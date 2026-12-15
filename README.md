# Gemini 網頁聊天對話機器人

這是一個使用 Python、Google Gemini API（`google-genai`）與 Streamlit 打造的網頁聊天機器人，支援多輪上下文對話、串流回覆顯示，以及自訂角色設定與語氣（System Prompt）。

## 功能特色

- **多輪對話記憶**：自動保留對話上下文，進行連續問答。
- **自訂角色設定（System Prompt）**：內建多種角色範本（繁體中文助理、Python 程式導師、英文練習夥伴等），也可自由撰寫自訂指示。
- **即時串流輸出**：文字逐字即時顯示，回覆更流暢。
- **網頁互動介面**：透過 Streamlit 啟動，開啟瀏覽器即可使用，可在側邊欄切換模型、調整溫度（Temperature）與設定 API Key。

## 環境需求

- Python 3.10 以上
- Google Gemini API Key（可至 [Google AI Studio](https://aistudio.google.com/apikey) 免費申請）

## 快速開始

1. **建立並啟用虛擬環境**（若尚未建立）：

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **安裝相依套件**：

   ```powershell
   pip install -r requirements.txt
   ```

3. **設定 API Key**（二選一）：
   - **方法 A（推薦）**：複製 `.env.example` 為 `.env`，並填入您的 `GEMINI_API_KEY`。
   - **方法 B**：啟動網頁後，直接在左側邊欄的「Gemini API Key」欄位輸入。

4. **啟動網頁應用程式**：

   ```powershell
   streamlit run app.py
   ```

   執行後瀏覽器會自動開啟 `http://localhost:8501`。

## 執行單元測試

```powershell
python -m unittest discover -s tests -v
```
