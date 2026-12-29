# 台美股・匯・債・利率 總經與市場分析

整合 **台美股市、匯率、美債殖利率與央行利率**（**10 年歷史**＋**台股三大法人買賣超**），全免 API Key、透過 **GitHub Actions 每個交易日自動更新**並發布於 GitHub Pages。

## 涵蓋指標
- **股市**：台股加權（`^TWII`）、台灣50（`0050.TW`）、三大法人（TWSE `BFI82U`）、S&P 500、Nasdaq、費半
- **匯市**：USD/TWD、美元指數（DXY）、USD/JPY、EUR/USD
- **債券**：美債 10Y / 2Y / 3M 殖利率、`10Y − 2Y` 利差（倒掛警戒）、`TLT`
- **利率**：Fed 聯邦資金利率（FRED）、台灣央行重貼現率、台美利差

## 快速開始

```powershell
cd C:\Users\William\.gemini\antigravity\scratch\macro-market-hub
python fetch_markets.py --years 10 --twse-days 365
python build_dashboard.py
```
