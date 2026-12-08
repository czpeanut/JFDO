# JFDO 題庫練習

「單位知識」數學題庫的練習 App：列出每個知識點的練習進度、依掌握度抽題給學生練、自動收錄錯題並間隔複習，每題都附題庫原本的答案與詳解，看不懂還可以問 AI。

題目來源：Google Drive 資料夾 <https://drive.google.com/drive/folders/15ASwC48jb33o47Fm_syRNPSfeoJzLmF2>（目前有高一上第一～三章、高一下第一～四章，共 7 章 2399 題；高二上第二章只有目錄大綱，尚未匯入）。

## 功能

| 頁面 | 內容 |
|---|---|
| `/` 知識點練習 | 章 → 節 → 知識點 → 子知識點 → 題型的樹狀列表，每層都顯示做過幾題、掌握度、等級（未練習／待加強／進步中／已掌握）。勾選題型（或「待加強」「還沒練」「整章」快速選），選題數後開始練習；每個題型也可以按「練 ▶」直接練 5 題 |
| `/practice` 作答 | 選項題（可能多選）與是非題自動批改；**計算／填充題用學測選填格式**：答案式的分數線、根號、文字先印好，只留編號數字格（每格一個數字或負號），整題全對才算對（740 題）；文字答案、證明題等在紙上算好後「對答案」自評。批改後顯示答案、**題庫詳解**、問 AI；答錯可記錄錯因與筆記 |
| `/wrong-book` 錯題本 | 答錯自動收錄，隔天開始複習，到期答對就拉長間隔（1、2、4、7、15 天），連續答對 5 次算克服。可依章節、錯因篩選，一鍵複習到期題或重做 |
| `/progress` 學習進度 | 近 14 天作答量、各章各節各知識點掌握度、最需要加強的題型、練習紀錄（可續做）、回報有誤的題目、匯出／匯入備份 |
| `/habits` 學習習慣 | 心理學研究為基礎的學習行為剖析（移植自 Self-learning-sys）：作答節奏（Kagan 沉思／衝動型）、快速猜題、疏失或系統性錯誤、答錯後的調整、連錯、後段失速、自我評估（高把握錯誤）、求助方式、原地打轉、分散與交錯練習；歸納成作答模式並給出有研究依據的建議與給家長的話。偵測到衝動型作答會自動開啟「冷靜作答」。說明在 `docs/LEARNING-PROFILE.md` |

- 選題：弱的、剛錯的、沒練過的題型多出（`lib/plan.ts`）；題型內先出沒做過的（照原文件順序由淺入深）、再出做錯過的、最後才是最久沒做的（`lib/practice.ts`），不同題型交錯出。
- 掌握度：沿用 Self-learning-sys 的類 Elo 模型（`lib/mastery.ts`），依把握度打折：每題依「有把握／不太確定／用猜的」送出，猜對加分少、有把握卻錯扣比較多。
- 作答過快（3 秒內）送出會先提醒一次；冷靜作答開啟時，送出前顯示檢查口訣、題目出現 5 秒後才能送出。
- 紀錄存在瀏覽器 localStorage，一台裝置可以有多位學生。

## 題庫怎麼來的

PDF 裡的數學式是 Word 方程式，抽成文字會失真，所以 `scripts/import_pdf.py` 只用文字層找結構（節、知識點、子知識點、題型、題號、【答案】、【詳解】）和每題位置，**題目與詳解從 PDF 原樣裁成圖片**，數學式完全保真；圖一律去背（文字色＋透明背景），直接融入頁面底色，【答案】【詳解】標籤也抹掉。選項題的選項數與答案、是非題的答案從文字層判斷，用來自動批改。

計算／填充題的答案在 `source/answers.tsv`：第一、三章是從答案圖逐題人工轉寫的 LaTeX；其餘由 `scripts/docx_answers.py` 從 Word 檔（`source/docx/`）直接抽出（方程式轉 LaTeX，與人工轉寫的 793 題比對數字格一致率 97% 以上，題號對齊逐題檢查過），`scripts/build_fill.py` 依此產生選填格式（每個數字一格、負號一格、10 的次方底數固定；「或」分隔的多個答案不限順序），匯入時自動套用。新增章節時把 Word 檔放進 `source/docx/`，執行 `python3 scripts/docx_answers.py --merge source/docx/*.docx`（只補沒有的，人工轉寫的不覆蓋），再跑 `npm run bank`。

新增或更新章節：

```bash
npm run fetch      # 從 Google Drive 資料夾下載 PDF 到 source/（需要資料夾公開分享）
npm run bank       # 重建 public/bank/（需要 poppler 的 pdftotext、pdftoppm 與 Pillow）
npm test           # 檢查圖片都在、答案在選項範圍內等
```

檔名要包含「高一上第一章…」這種格式（例：`01單位知識高一上第一章實數與指對數.pdf`）。產生的 `public/bank/` 要 commit（部署時不跑匯入）。

### 原文件的問題（匯入時發現）

| 題目 | 問題 | 處理 |
|---|---|---|
| 第一章 E-1 題型四 第 4 題 | 沒有附答案和詳解（空白的【答案】【詳解】跑到第 5 題裡） | 不收 |
| 第一章 I-2 題型二 第 1 題 | 詳解後面夾了一題沒有題號的題目（答案 10^2.5），原本題庫把第 1 題的答案與詳解誤植成這一題的 | 拆成第 1、1b 兩題（`source/splits.tsv`） |
| 第三章知識點 E、第五章知識點 E／F／J、第六章知識點 E、第七章知識點 E／F | 知識點底下沒有分子知識點、直接出題；匯入程式以前會整批漏掉（共 78 題） | 補一層同名子知識點（代號 `E-0`），照常收錄 |
| 第五章 C-2 | 有兩個「題型三」（多組不相鄰排列、錯位排列），兩題型的題目 id 相撞 | 第二個改成題型五 |
| 第五章（排列組合與機率） | 仍是草稿：536 個題號中 376 個只有題號或是編輯備註（例：「不一定全都要是渡船，改搭計程車…也行」） | 沒有答案也沒有詳解的不收，收錄 160 題 |
| 第一章 I-2 題型三 第 3 題 | 不是題目，是給工程師的編輯說明「這部分請工程師操作時，隨機抽選拼成小題」 | 略過；第 1、2 題照常出 |
| 第一章 A-1 題型二 第 5 題等 14 題 | 【答案】是空的（證明題或答案寫在詳解裡） | 照常出題，對答案時顯示詳解 |

轉寫答案時發現的問題（完整清單在 `source/answer-issues.tsv`）：

| 題目 | 問題 | 處理 |
|---|---|---|
| 第一章 F-2 題型六 第 3 題 | 答案「−5<x≦<4」不等式符號重複 | 改為自評 |
| 第一章 G-1 題型一 第 1 題 | 答案「1／−5」負號寫在分母 | 記為 −1/5 |
| 第一章 I-2 題型三 第 2 題 | 答案「10^1..2552」小數點重複 | 記為 10^1.2552 |
| 第三章 G-1 題型一 第 3 題 | 答案 (4)「0,−63)」少了左括號 | 記為 (0,−63) |
| 第三章 H-4 題型一 第 5 題 | 第 (2) 小題「中心(3,17)」應為 (−1,17) | 改為自評 |

## App（雙平台安裝）

網站是可安裝的 PWA：Android 一鍵安裝、iPhone／iPad 用 Safari「加入主畫面」，全螢幕開啟；在學習進度頁下載題庫後可以離線練習。說明在 `docs/APP.md`。

## 部署

| 方式 | 網址 | 功能 | 怎麼更新 |
|---|---|---|---|
| **GitHub Pages**（已設定） | <https://czpeanut.github.io/JFDO/> | 全部功能，**但沒有「問 AI」與整站通行碼**（靜態網頁沒有伺服器） | 推到 `main` 就自動建置發佈（`.github/workflows/pages.yml` → `gh-pages` 分支） |
| **Vercel**（要問 AI 時） | Vercel 給的網址 | 全部功能 | Vercel → Add New Project → 匯入 `czpeanut/JFDO`，Environment Variables 設 `GEMINI_API_KEY`（建議再設 `SITE_ACCESS_CODE`）；之後推 `main` 自動部署 |

GitHub Pages 第一次部署後，若網址打不開：repo 的 Settings → Pages → Source 選「Deploy from a branch」、分支選 `gh-pages` ／ `/(root)`（只需要設一次）。

## 開發

```bash
npm install
npm run dev        # http://localhost:3000
npx tsc --noEmit && npx next lint && npm test && npm run build
```

| 環境變數 | 說明 |
|---|---|
| `GEMINI_API_KEY` | 問 AI（選用；沒設時其他功能照常） |
| `GEMINI_SOLVE_MODEL` | 問 AI 的模型，預設 `gemini-3.7-flash`（與 student-app 詳解相同） |
| `SITE_ACCESS_CODE` | 整站通行碼（選用；設了之後裝置要先輸入一次，避免外人用掉 AI 額度） |

版型沿用 student-app v2 分頁的設計系統（`app/industry.css`）。技術棧與 student-app、Self-learning-sys 相同：Next.js 14 App Router + TypeScript + Tailwind。`lib/gemini.ts`、`components/SolutionView.tsx`、`components/GeometryFigure.tsx`、`components/MathText.tsx` 是 student-app 的快照。
