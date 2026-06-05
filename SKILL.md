---
name: accessibility-rules
description: Use when preparing, auditing, organizing, or documenting a Taiwan website accessibility badge application from rule.html, including accessibility guidelines, success criteria, detection codes, audit evaluation codes, official detail pages, and evidence checklists.
metadata:
  short-description: Taiwan web accessibility badge rules
---

# 網站無障礙標章規範處理 Skill

## 使用時機

當需要依 `rule.html` 整理、檢查、稽核或準備網站無障礙標章申請資料時，使用本資料夾。

## 工作流程

1. 讀 `README.md` 確認文件結構與統計。
2. 讀 `01-design-process.md` 確認規劃、設計、檢測、自評、認證、稽核流程。
3. 依申請目標等級讀 `02-conformance-levels.md`，確認 A、AA、AAA 的處理範圍。
4. 逐項處理 `success-criteria/` 內的成功準則，先判斷是否適用，再處理相關檢測碼與稽核評量碼。
5. 在 `codes/` 的單項頁補上官方細節、檢測結果、修正紀錄、截圖或其他證據。
6. 使用 `official-detail-template.md` 補齊官方 Detail 頁的欄位；官方主標題與「訊息」欄位請分開保留。

## 資料範圍

- 指引：13
- 成功準則：78
- 檢測碼與稽核評量碼：240
- 原始 HTML 註解項目：3

## 注意事項

- `codes/` 中標示為「原始 HTML 註解項目」的項目需先確認是否仍適用，不要直接當作啟用項目。
- 官方 Detail 頁可能有空欄位、省略欄位、多段範例或官方文字差異。
- 一般 `curl` 與 Chrome headless 目前會被官方站 Cloudflare 驗證頁擋住；需用可讀取頁面的瀏覽工具或人工開頁補齊細節。
