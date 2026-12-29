#!/usr/bin/env python3
"""Build interactive 台美股・匯・債・利率 總經與市場分析網站.

Reads data/market_data.json produced by fetch_markets.py.
Outputs data/dashboard.html & docs/index.html.
"""

from __future__ import annotations

import json
from pathlib import Path

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-Hant" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>台美股・匯・債・利率 總經與市場分析</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='88'%3E%F0%9F%92%B9%3C/text%3E%3C/svg%3E" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
  <style>
    :root { --bg:#f4f6f9;--surface:#fff;--surface2:#f8fafc;--border:#e5e7eb;--text:#111827;--muted:#6b7280;--accent:#2563eb;--grid:rgba(15,23,42,.08);--up:#dc2626;--down:#059669; }
    html[data-theme="dark"] { --bg:#0b1120;--surface:#111827;--surface2:#1e293b;--border:#263348;--text:#f3f4f6;--muted:#9ca3af;--accent:#60a5fa;--grid:rgba(148,163,184,.16);--up:#f87171;--down:#34d399; }
    *{box-sizing:border-box}
    body{margin:0;font-family:'Segoe UI','Microsoft JhengHei',system-ui,sans-serif;background:var(--bg);color:var(--text);line-height:1.5}
    .wrap{max-width:1280px;margin:0 auto;padding:18px 16px 40px}
    header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}
    h1{margin:0;font-size:24px}.sub{font-size:12.5px;color:var(--muted);margin-top:2px}
    .tabs,.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:12px}
    .tabs{border-bottom:1px solid var(--border);padding-bottom:10px;margin-bottom:14px}
    button,select{font:inherit;font-size:13px;padding:6px 12px;border-radius:8px;border:1px solid var(--border);background:var(--surface);color:var(--text);cursor:pointer}
    button.active{background:var(--accent);color:#fff;border-color:var(--accent)}
    .kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:14px}
    .kpi{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:10px 12px}
    .kpi .lbl,.kpi .note{font-size:11.5px;color:var(--muted)}.kpi .val{font-size:19px;font-weight:700;margin:2px 0}
    .card{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:14px 16px;margin-bottom:16px}
    .grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:16px}
    .chart-wrap{position:relative;height:340px;width:100%}.chart-wrap.sm{height:270px}
    .hidden{display:none !important}
    footer{text-align:center;font-size:12px;color:var(--muted);margin-top:16px}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>💹 台美股・匯・債・利率 總經與市場分析</h1>
      <div class="sub" id="subTitle"></div>
    </div>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
      <div id="rangeBtns" style="display:flex;gap:4px;">
        <button data-r="90" onclick="setRange(90)">3M</button>
        <button data-r="180" onclick="setRange(180)">6M</button>
        <button data-r="365" class="active" onclick="setRange(365)">1Y</button>
        <button data-r="1095" onclick="setRange(1095)">3Y</button>
        <button data-r="1825" onclick="setRange(1825)">5Y</button>
        <button data-r="9999" onclick="setRange(9999)">10Y</button>
      </div>
      <div style="display:flex;gap:4px;align-items:center;font-size:12.5px;">
        <input type="date" id="customStart" onchange="applyCustomRange()" style="font:inherit;font-size:12px;padding:5px 7px;border-radius:8px;border:1px solid var(--border);background:var(--surface);color:var(--text);" />
        <span style="color:var(--muted);">～</span>
        <input type="date" id="customEnd" onchange="applyCustomRange()" style="font:inherit;font-size:12px;padding:5px 7px;border-radius:8px;border:1px solid var(--border);background:var(--surface);color:var(--text);" />
      </div>
      <button id="themeBtn" onclick="toggleTheme()">🌙 深色</button>
    </div>
  </header>

  <div class="kpi-grid" id="kpiGrid"></div>

  <div class="tabs">
    <button class="active" data-tab="ov" onclick="switchTab('ov')">📌 市場總覽</button>
    <button data-tab="eq" onclick="switchTab('eq')">📈 股市與三大法人</button>
    <button data-tab="sec" onclick="switchTab('sec')">📊 類股漲跌幅</button>
    <button data-tab="fx" onclick="switchTab('fx')">💱 匯市與原物料</button>
    <button data-tab="bond" onclick="switchTab('bond')">🏦 債券殖利率與利差</button>
    <button data-tab="rate" onclick="switchTab('rate')">🏛️ 利率循環比較</button>
    <button data-tab="corr" onclick="switchTab('corr')">🔀 跨資產連動對比</button>
  </div>

  <!-- TAB 0: 市場總覽 -->
  <section id="tab-ov">
    <div class="kpi-grid" id="signalGrid" style="grid-template-columns:repeat(auto-fit,minmax(230px,1fr));margin-bottom:16px;"></div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
        <h3 style="margin:0;">📊 關鍵資產位階表（距離 52 週高點 ＆ 近 5 年歷史百分位）</h3>
        <span class="sub">百分位越高代表越接近近 5 年高點（純客觀統計，不構成投資建議）</span>
      </div>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>資產</th>
              <th>最新報價</th>
              <th>單日漲跌</th>
              <th>距離 52 週高點</th>
              <th>近 5 年百分位</th>
              <th style="min-width:140px;">位階視覺化</th>
            </tr>
          </thead>
          <tbody id="posBody"></tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h3 style="margin:0 0 8px;">😱 VIX 恐慌指數走勢（20 警戒 / 30 高度恐慌）</h3>
      <div class="chart-wrap sm"><canvas id="vixChart"></canvas></div>
    </div>
  </section>

  <!-- TAB 1: 股市與三大法人 -->
  <section id="tab-eq" class="hidden">
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <h3 style="margin:0;">台美股市指數正規化走勢（區間起點 = 100）</h3>
        <span class="sub">^TWII / 0050.TW / S&amp;P 500 / Nasdaq / 費半</span>
      </div>
      <div class="chart-wrap"><canvas id="eqChart"></canvas></div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <h3 style="margin:0;">台股三大法人買賣超（億元）</h3>
        <select id="instSel" onchange="renderInst()">
          <option value="foreign">外資及陸資（柱狀＋累計）</option>
          <option value="trust">投信（柱狀＋累計）</option>
          <option value="dealer">自營商（柱狀＋累計）</option>
          <option value="total">三大法人合計（柱狀＋累計）</option>
        </select>
      </div>
      <div class="chart-wrap sm"><canvas id="instChart"></canvas></div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <h3 style="margin:0;">📉 均線（MA20 / MA60 / MA200）與歷史回檔圖</h3>
        <select id="maSel" onchange="renderMaDrawdown()">
          <option value="TWII">台股加權 (^TWII)</option>
          <option value="TW0050">台灣50 (0050.TW)</option>
          <option value="SPX">S&amp;P 500 (^GSPC)</option>
          <option value="NDX">Nasdaq (^IXIC)</option>
          <option value="SOX">費城半導體 (^SOX)</option>
          <option value="GOLD">黃金期貨 (GC=F)</option>
          <option value="TLT">美國 20Y 長債 (TLT)</option>
        </select>
      </div>
      <div class="chart-wrap sm" style="margin-bottom:12px;"><canvas id="maChart"></canvas></div>
      <div class="chart-wrap sm" style="height:175px;"><canvas id="ddChart"></canvas></div>
    </div>
  </section>

  <!-- TAB 2: 類股漲跌幅 -->
  <section id="tab-sec" class="hidden">
    <div class="controls">
      <span style="font-size:13px;color:var(--muted);">漲跌幅週期：</span>
      <button class="sp-btn" data-p="1D" onclick="setSecPeriod('1D')">1D</button>
      <button class="sp-btn" data-p="1W" onclick="setSecPeriod('1W')">1W</button>
      <button class="sp-btn active" data-p="1M" onclick="setSecPeriod('1M')">1M</button>
      <button class="sp-btn" data-p="3M" onclick="setSecPeriod('3M')">3M</button>
      <button class="sp-btn" data-p="6M" onclick="setSecPeriod('6M')">6M</button>
      <button class="sp-btn" data-p="YTD" onclick="setSecPeriod('YTD')">YTD</button>
      <button class="sp-btn" data-p="1Y" onclick="setSecPeriod('1Y')">1Y</button>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3 style="margin:0 0 8px;">🇹🇼 台股 10 大板塊漲跌幅排行（%）<span class="sub" style="font-weight:400;margin-left:6px;">點擊長條加入下方對比</span></h3>
        <div class="chart-wrap"><canvas id="secTwBar" style="cursor:pointer;"></canvas></div>
      </div>
      <div class="card">
        <h3 style="margin:0 0 8px;">🇺🇸 美股 11 大類股 SPDR 漲跌幅排行（%）<span class="sub" style="font-weight:400;margin-left:6px;">點擊長條加入下方對比</span></h3>
        <div class="chart-wrap"><canvas id="secUsBar" style="cursor:pointer;"></canvas></div>
      </div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <h3 style="margin:0;">📈 選取板塊 vs. 大盤基準線（起點 = 100）</h3>
        <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
          <span id="secPickHint" class="sub">點擊上方長條可複選（最多 5 個板塊）</span>
          <button onclick="clearSecPicks()" style="font-size:12px;padding:4px 9px;">清除選取</button>
        </div>
      </div>
      <div id="secPickPills" style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px;"></div>
      <div class="chart-wrap"><canvas id="secPickChart"></canvas></div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <h3 style="margin:0;">類股輪動正規化曲線（起點 = 100）</h3>
        <div style="display:flex;gap:6px;">
          <button id="secLineTwBtn" class="active" onclick="setSecLineMkt('TW')">台股板塊</button>
          <button id="secLineUsBtn" onclick="setSecLineMkt('US')">美股 11 類股</button>
        </div>
      </div>
      <div class="chart-wrap"><canvas id="secLineChart"></canvas></div>
    </div>
  </section>

  <!-- TAB 3: 匯市走勢 -->
  <section id="tab-fx" class="hidden">
    <div class="card">
      <div class="controls">
        <button id="fxNormBtn" class="active" onclick="setFxMode('norm')">正規化比較（起點=100）</button>
        <button id="fxRawBtn" onclick="setFxMode('raw')">原始匯率（USD/TWD）</button>
      </div>
      <div class="chart-wrap"><canvas id="fxChart"></canvas></div>
    </div>
    <div class="grid-2">
      <div class="card"><h3 style="margin:0 0 8px;">USD/JPY</h3><div class="chart-wrap sm"><canvas id="jpyChart"></canvas></div></div>
      <div class="card"><h3 style="margin:0 0 8px;">EUR/USD</h3><div class="chart-wrap sm"><canvas id="eurChart"></canvas></div></div>
    </div>
    <div class="grid-2">
      <div class="card"><h3 style="margin:0 0 8px;">🥇 黃金期貨（GC=F，USD/oz）</h3><div class="chart-wrap sm"><canvas id="goldChart"></canvas></div></div>
      <div class="card"><h3 style="margin:0 0 8px;">🛢️ 原油期貨（WTI vs. 布蘭特，USD/bbl）</h3><div class="chart-wrap sm"><canvas id="oilChart"></canvas></div></div>
    </div>
  </section>

  <!-- TAB 3: 債券殖利率與利差 -->
  <section id="tab-bond" class="hidden">
    <div class="card">
      <h3 style="margin:0 0 8px;">美國公債殖利率（10Y / 2Y / 3M，%）</h3>
      <div class="chart-wrap"><canvas id="yieldChart"></canvas></div>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3 style="margin:0 0 8px;">10Y − 2Y 利差（&lt; 0% 為倒掛警戒區）</h3>
        <div class="chart-wrap sm"><canvas id="spreadChart"></canvas></div>
      </div>
      <div class="card">
        <h3 style="margin:0 0 8px;">美國 20Y 長債 ETF（TLT）</h3>
        <div class="chart-wrap sm"><canvas id="tltChart"></canvas></div>
      </div>
    </div>
  </section>

  <!-- TAB 4: 利率循環比較 -->
  <section id="tab-rate" class="hidden">
    <div class="card">
      <h3 style="margin:0 0 8px;">Fed 聯邦資金利率 vs. 台灣央行重貼現率（%）</h3>
      <div class="chart-wrap"><canvas id="rateChart"></canvas></div>
    </div>
    <div class="card">
      <h3 style="margin:0 0 8px;">台美利差（Fed − 台灣重貼現率，%）</h3>
      <div class="chart-wrap sm"><canvas id="rateDiffChart"></canvas></div>
    </div>
  </section>

  <!-- TAB 5: 跨資產連動對比 -->
  <section id="tab-corr" class="hidden">
    <div class="card">
      <div class="controls">
        <select id="corrA" onchange="renderCorr()"></select>
        <span style="color:var(--muted);">vs.</span>
        <select id="corrB" onchange="renderCorr()"></select>
        <span id="corrBadge" style="font-weight:700;margin-left:8px;"></span>
      </div>
      <div class="chart-wrap"><canvas id="corrChart"></canvas></div>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
        <h3 style="margin:0;">🔥 跨資產相關係數熱力矩陣（Pearson r，隨上方時間區間動態重算）</h3>
        <span class="sub">紅＝正相關（同向）｜藍＝負相關（反向避險）｜點擊格子可帶入上方雙軸圖</span>
      </div>
      <div style="overflow-x:auto;"><table id="corrMatrix" style="font-size:11.5px;"></table></div>
    </div>
  </section>

  <footer>資料來源：Yahoo Finance、FRED（聖路易聯準銀行）、臺灣證券交易所（BFI82U）、中央銀行公告｜僅供資訊整理，不構成投資建議</footer>
</div>
<script>
const P = __PAYLOAD__;
const LABELS = {
  TWII:'台股加權 (^TWII)', TW0050:'台灣50 (0050.TW)', SPX:'S&P 500', NDX:'Nasdaq', SOX:'費城半導體',
  USDTWD:'USD/TWD', DXY:'美元指數 (DXY)', USDJPY:'USD/JPY', EURUSD:'EUR/USD',
  US10Y:'美債 10Y (%)', US2Y:'美債 2Y (%)', US3M:'美債 3M (%)', T10Y2Y:'10Y-2Y 利差 (%)',
  TLT:'20Y 長債 ETF (TLT)', FEDRATE:'Fed 聯邦資金利率 (%)',
  GOLD:'黃金期貨 (GC=F)', WTI:'WTI 原油 (CL=F)', BRENT:'布蘭特原油 (BZ=F)', VIX:'VIX 恐慌指數'
};
let curDays = 365, customStart = '', customEnd = '', curTab = 'ov', fxMode = 'norm', secPeriod = '1M', secLineMkt = 'TW', charts = {};
let secPicks = [{ mkt:'TW', sym:'00891.TW' }, { mkt:'US', sym:'XLK' }];

(function(){ const s=localStorage.getItem('mmh_theme')||'light'; document.documentElement.setAttribute('data-theme',s); updateBtn(); })();
function toggleTheme(){ const n=document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark'; document.documentElement.setAttribute('data-theme',n); localStorage.setItem('mmh_theme',n); updateBtn(); renderActive(); }
function updateBtn(){ document.getElementById('themeBtn').textContent=document.documentElement.getAttribute('data-theme')==='dark'?'☀️ 淺色':'🌙 深色'; }
function css(n){ return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }
function fmt(n,d=2){ return n==null?'-':Number(n).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d}); }
function destroy(k){ if(charts[k]){ charts[k].destroy(); charts[k]=null; } }
function baseScales(){ return {x:{ticks:{color:css('--muted'),maxTicksLimit:10},grid:{color:css('--grid')}},y:{ticks:{color:css('--muted')},grid:{color:css('--grid')}}}; }

function cutoffDate(days){
  if(days >= 9000) return '2000-01-01';
  const dt = new Date(Date.now() - days * 86400000);
  return dt.toISOString().slice(0, 10);
}
function getDateBounds(){
  if(customStart && customEnd){
    return customStart <= customEnd ? [customStart, customEnd] : [customEnd, customStart];
  }
  return [cutoffDate(curDays), '9999-12-31'];
}
function filterSeries(key, days=null){
  const [s, e] = days != null ? [cutoffDate(days), '9999-12-31'] : getDateBounds();
  return (P.series[key] || []).filter(p => p[0] >= s && p[0] <= e);
}
function syncDateInputs(){
  const sEl = document.getElementById('customStart'), eEl = document.getElementById('customEnd');
  if(!sEl || !eEl) return;
  const all = P.series.SPX || P.series.TWII || [];
  const minD = all.length ? all[0][0] : '2016-01-01';
  const maxD = all.length ? all[all.length-1][0] : new Date().toISOString().slice(0,10);
  sEl.min = minD; sEl.max = maxD; eEl.min = minD; eEl.max = maxD;
  if(customStart && customEnd){ sEl.value = customStart; eEl.value = customEnd; }
  else { sEl.value = curDays >= 9000 ? minD : cutoffDate(curDays); eEl.value = maxD; }
}
function applyCustomRange(){
  const s = document.getElementById('customStart').value;
  const e = document.getElementById('customEnd').value;
  if(!s || !e) return;
  customStart = s; customEnd = e;
  document.querySelectorAll('#rangeBtns button').forEach(b=>b.classList.remove('active'));
  renderActive();
}
function alignSeries(keys, normalize=false){
  const sets = keys.map(k => filterSeries(k));
  const dateSet = new Set();
  sets.forEach(arr => arr.forEach(p => dateSet.add(p[0])));
  const dates = Array.from(dateSet).sort();
  const maps = sets.map(arr => { const m={}; arr.forEach(p => m[p[0]]=p[1]); return m; });
  const data = keys.map((k, i) => {
    const raw = dates.map(d => maps[i][d] ?? null);
    if(!normalize) return raw;
    const base = raw.find(v => v != null && v !== 0);
    return raw.map(v => (v != null && base) ? Number((v / base * 100).toFixed(2)) : null);
  });
  return { dates, data };
}
function latestVal(key){
  const arr = P.series[key] || [];
  if(!arr.length) return [null, null];
  const last = arr[arr.length-1], prev = arr.length>1 ? arr[arr.length-2] : null;
  const pct = prev && prev[1] ? ((last[1]-prev[1])/prev[1]*100) : null;
  return [last[1], pct, last[0]];
}
function cbcOnDate(dStr){
  let r = P.cbc_steps[0][1];
  for(const [d, v] of P.cbc_steps){ if(d <= dStr) r = v; }
  return r;
}

function renderKpis(){
  document.getElementById('subTitle').textContent = `最後更新：${P.updated_at}｜台美股市・匯市・美債殖利率・央行利率（10 年歷史＋三大法人）`;
  const items = [
    ['TWII','台股加權',0], ['SPX','S&P 500',1], ['SOX','費半',1],
    ['USDTWD','USD/TWD',3], ['DXY','美元指數',2],
    ['US10Y','美債 10Y',2,'%'], ['T10Y2Y','10Y−2Y 利差',2,'%'], ['GOLD','黃金',0,''], ['WTI','WTI 原油',2,''], ['FEDRATE','Fed 利率',2,'%']
  ];
  const cards = items.map(([k,lbl,dec,suf='']) => {
    let [v, pct, d] = latestVal(k);
    let notePrefix = '';
    if(k==='FEDRATE' && v==null){ [v, pct, d] = latestVal('US3M'); notePrefix = '3M 代理 · '; }
    const invWarn = (k==='T10Y2Y' && v!=null && v<0);
    const col = invWarn ? '#dc2626' : (k==='T10Y2Y' ? '#059669' : '');
    const pTxt = pct!=null ? `${pct>=0?'+':''}${pct.toFixed(2)}%` : '';
    return `<div class="kpi"><div class="lbl">${lbl}</div><div class="val" style="${col?'color:'+col:''}">${v!=null?fmt(v,dec)+suf:'-'}</div><div class="note">${notePrefix}${invWarn?'⚠️ 殖利率倒掛':(pTxt?pTxt+' · ':'')}${d||''}</div></div>`;
  });
  const cbc = P.cbc_steps[P.cbc_steps.length-1][1];
  cards.push(`<div class="kpi"><div class="lbl">台灣重貼現率</div><div class="val">${cbc.toFixed(3)}%</div><div class="note">中央銀行公告</div></div>`);
  document.getElementById('kpiGrid').innerHTML = cards.join('');
}

function setRange(days){
  curDays = days;
  customStart = ''; customEnd = '';
  document.querySelectorAll('#rangeBtns button').forEach(b=>b.classList.toggle('active', Number(b.dataset.r)===days));
  syncDateInputs();
  renderActive();
}
function switchTab(t){
  curTab = t;
  document.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('active', b.dataset.tab===t));
  ['ov','eq','sec','fx','bond','rate','corr'].forEach(id=>document.getElementById('tab-'+id).classList.toggle('hidden', id!==t));
  renderActive();
}
function renderActive(){
  if(curTab==='ov') renderOverview();
  if(curTab==='eq'){ renderEq(); renderInst(); renderMaDrawdown(); }
  if(curTab==='sec') renderSectors();
  if(curTab==='fx') renderFx();
  if(curTab==='bond') renderBond();
  if(curTab==='rate') renderRate();
  if(curTab==='corr') renderCorr();
}
function renderOverview(){
  // 1. Objective market temperature signal cards
  const [vixV] = latestVal('VIX');
  const vixInfo = vixV==null ? ['無資料（重抓後顯示）','#6b7280'] : vixV>=30 ? ['高度恐慌 (≥30)','#dc2626'] : vixV>=20 ? ['波動偏高 (20–30)','#d97706'] : vixV>=15 ? ['正常區間 (15–20)','#2563eb'] : ['低波動平靜 (<15)','#059669'];
  const [spV] = latestVal('T10Y2Y');
  const spInfo = spV==null ? ['-','#6b7280'] : spV<0 ? ['倒掛警戒 (<0%)','#dc2626'] : spV<0.5 ? ['偏平緩 (0–0.5%)','#d97706'] : ['正常正斜率 (≥0.5%)','#059669'];
  const instDates = Object.keys(P.twse_inst || {}).sort();
  const f5 = instDates.slice(-5).reduce((s,d)=>s+((P.twse_inst[d]||{}).foreign||0),0);
  const f20 = instDates.slice(-20).reduce((s,d)=>s+((P.twse_inst[d]||{}).foreign||0),0);
  const fCol = f5>=0 ? '#dc2626' : '#059669';
  const usSec = (P.sectors||{}).US || {};
  const rXlk = calcReturn((usSec.XLK||{}).pts, '1M');
  const rDef = ((calcReturn((usSec.XLP||{}).pts, '1M')||0) + (calcReturn((usSec.XLU||{}).pts, '1M')||0)) / 2;
  const rotDiff = (rXlk!=null) ? (rXlk - rDef) : null;
  const rotTxt = rotDiff==null ? '-' : rotDiff>=0 ? '科技領先（Risk-On）' : '防禦領先（Risk-Off）';
  const rotCol = rotDiff==null ? '#6b7280' : rotDiff>=0 ? '#dc2626' : '#2563eb';
  document.getElementById('signalGrid').innerHTML = `
    <div class="kpi" style="border-left:4px solid ${vixInfo[1]}"><div class="lbl">😱 VIX 恐慌指數</div><div class="val" style="color:${vixInfo[1]}">${vixV!=null?fmt(vixV,2):'-'}</div><div class="note">${vixInfo[0]}</div></div>
    <div class="kpi" style="border-left:4px solid ${spInfo[1]}"><div class="lbl">🏦 美債 10Y−2Y 利差</div><div class="val" style="color:${spInfo[1]}">${spV!=null?fmt(spV,2)+'%':'-'}</div><div class="note">${spInfo[0]}</div></div>
    <div class="kpi" style="border-left:4px solid ${fCol}"><div class="lbl">💰 外資近 5 日淨買賣超</div><div class="val" style="color:${fCol}">${f5>=0?'+':''}${fmt(f5,1)} 億</div><div class="note">近 20 日累計：${f20>=0?'+':''}${fmt(f20,1)} 億</div></div>
    <div class="kpi" style="border-left:4px solid ${rotCol}"><div class="lbl">🔄 美股 1M 科技 vs. 防禦</div><div class="val" style="color:${rotCol};font-size:17px;">${rotTxt}</div><div class="note">${rotDiff!=null?`科技 ${rXlk>=0?'+':''}${rXlk.toFixed(1)}% vs 防禦 ${rDef>=0?'+':''}${rDef.toFixed(1)}%`:'-'}</div></div>`;

  // 2. Key asset percentile & distance from 52w high table
  const watch = [
    ['TWII','台股加權',0,''],['TW0050','台灣50',2,''],['SPX','S&P 500',1,''],
    ['NDX','Nasdaq',1,''],['SOX','費半',1,''],['USDTWD','USD/TWD',3,''],
    ['DXY','美元指數',2,''],['GOLD','黃金期貨',0,''],['WTI','WTI 原油',2,''],
    ['US10Y','美債 10Y',2,'%'],['TLT','長債 TLT',2,''],['VIX','VIX 恐慌',2,'']
  ];
  const cut5y = cutoffDate(1825), cut1y = cutoffDate(365);
  document.getElementById('posBody').innerHTML = watch.map(([k, lbl, dec, suf]) => {
    const all = P.series[k] || [];
    if(!all.length) return '';
    const last = all[all.length-1][1], prev = all.length>1 ? all[all.length-2][1] : last;
    const chg = prev ? (last-prev)/prev*100 : 0;
    const y1 = all.filter(p=>p[0]>=cut1y).map(p=>p[1]);
    const hi52 = y1.length ? Math.max(...y1) : last;
    const dd52 = hi52 ? (last-hi52)/hi52*100 : 0;
    const y5 = all.filter(p=>p[0]>=cut5y).map(p=>p[1]);
    const pctile = y5.length ? Math.round(y5.filter(v=>v<=last).length / y5.length * 100) : 50;
    const barCol = pctile>=80 ? '#dc2626' : pctile<=20 ? '#059669' : '#2563eb';
    return `<tr>
      <td><b>${lbl}</b></td>
      <td>${fmt(last,dec)}${suf}</td>
      <td style="color:${chg>=0?'#dc2626':'#059669'};font-weight:600">${chg>=0?'+':''}${chg.toFixed(2)}%</td>
      <td style="color:${dd52<-10?'#059669':'var(--muted)'}">${dd52.toFixed(2)}%</td>
      <td><b>${pctile}%</b></td>
      <td><div style="background:var(--surface2);border-radius:999px;height:10px;overflow:hidden;border:1px solid var(--border);"><div style="width:${pctile}%;height:100%;background:${barCol};"></div></div></td>
    </tr>`;
  }).join('');

  // 3. VIX chart
  const vixArr = filterSeries('VIX');
  destroy('vix');
  if(vixArr.length){
    charts.vix = new Chart(document.getElementById('vixChart'), {
      type:'line', data:{ labels:vixArr.map(x=>x[0]), datasets:[
        { label:'VIX', data:vixArr.map(x=>x[1]), borderColor:'#7c3aed', backgroundColor:'#7c3aed22', fill:true, pointRadius:0, tension:0.15 },
        { label:'警戒線 (20)', data:vixArr.map(()=>20), borderColor:'#d97706', borderDash:[4,4], pointRadius:0 },
        { label:'恐慌線 (30)', data:vixArr.map(()=>30), borderColor:'#dc2626', borderDash:[4,4], pointRadius:0 }
      ]}, options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{labels:{color:css('--text')}}}, scales:baseScales() }
    });
  }
}
function setSecPeriod(p){
  secPeriod = p;
  document.querySelectorAll('.sp-btn').forEach(b=>b.classList.toggle('active', b.dataset.p===p));
  renderSectors();
}
function setSecLineMkt(m){
  secLineMkt = m;
  document.getElementById('secLineTwBtn').classList.toggle('active', m==='TW');
  document.getElementById('secLineUsBtn').classList.toggle('active', m==='US');
  renderSectors();
}
function calcReturn(pts, period){
  if(!pts || pts.length < 2) return null;
  const last = pts[pts.length-1];
  let ref = pts[0];
  if(period === '1D'){ ref = pts[pts.length-2]; }
  else if(period === 'YTD'){ const yr = last[0].slice(0,4); const found = pts.find(x=>x[0].startsWith(yr)); if(found) ref = found; }
  else {
    const daysMap = {'1W':7,'1M':30,'3M':90,'6M':180,'1Y':365};
    const dt = new Date(new Date(last[0]).getTime() - (daysMap[period]||30)*86400000).toISOString().slice(0,10);
    const found = pts.find(x => x[0] >= dt);
    if(found) ref = found;
  }
  return ref && ref[1] ? Number(((last[1]-ref[1])/ref[1]*100).toFixed(2)) : null;
}
function toggleSecPick(mkt, sym){
  const idx = secPicks.findIndex(x => x.mkt === mkt && x.sym === sym);
  if(idx >= 0) secPicks.splice(idx, 1);
  else if(secPicks.length < 5) secPicks.push({ mkt, sym });
  renderSecPickChart();
}
function clearSecPicks(){ secPicks = []; renderSecPickChart(); }
function periodCutoffDate(pts, period){
  if(!pts || !pts.length) return '2000-01-01';
  const last = pts[pts.length-1][0];
  if(period === '1D') return pts.length >= 2 ? pts[pts.length-2][0] : last;
  if(period === 'YTD') return last.slice(0,4) + '-01-01';
  const daysMap = {'1W':7,'1M':30,'3M':90,'6M':180,'1Y':365};
  return new Date(new Date(last).getTime() - (daysMap[period]||30)*86400000).toISOString().slice(0,10);
}
function renderSecBar(canvasId, chartKey, groupObj, mkt){
  destroy(chartKey);
  const items = Object.entries(groupObj || {}).map(([sym, obj]) => ({
    sym,
    label: obj.label || sym,
    ret: calcReturn(obj.pts, secPeriod),
  })).filter(x => x.ret != null).sort((a,b) => b.ret - a.ret);
  charts[chartKey] = new Chart(document.getElementById(canvasId), {
    type:'bar',
    data:{ labels:items.map(x=>x.label), datasets:[{ label:`${secPeriod} (%)`, data:items.map(x=>x.ret), backgroundColor:items.map(x=>x.ret>=0?'#dc2626bb':'#059669bb'), borderRadius:3 }] },
    options:{
      indexAxis:'y', responsive:true, maintainAspectRatio:false,
      plugins:{legend:{display:false}},
      onClick: (evt, els) => { if(els && els.length){ const it = items[els[0].index]; if(it) toggleSecPick(mkt, it.sym); } },
      scales:{ x:{ticks:{color:css('--muted')},grid:{color:css('--grid')}}, y:{ticks:{color:css('--text')},grid:{display:false}} }
    }
  });
}
function renderSecPickChart(){
  const secs = P.sectors || { TW:{}, US:{} };
  const palette = ['#dc2626','#2563eb','#059669','#d97706','#7c3aed'];
  const pillsEl = document.getElementById('secPickPills');
  if(pillsEl){
    pillsEl.innerHTML = secPicks.map((pk, i) => {
      const lbl = ((secs[pk.mkt]||{})[pk.sym]||{}).label || pk.sym;
      const flag = pk.mkt === 'TW' ? '🇹🇼' : '🇺🇸';
      return `<span onclick="toggleSecPick('${pk.mkt}','${pk.sym}')" style="background:${palette[i%palette.length]};color:#fff;font-size:12px;padding:3px 10px;border-radius:999px;cursor:pointer;">${flag} ${lbl} ✕</span>`;
    }).join('');
  }
  destroy('secPick');
  if(!secPicks.length){
    document.getElementById('secPickHint').textContent = '請點擊上方長條圖任一類股即可繪製曲線';
    return;
  }
  document.getElementById('secPickHint').textContent = `已選 ${secPicks.length}/5 個板塊｜虛線為大盤基準線（${secPeriod}）`;
  const hasTw = secPicks.some(p => p.mkt === 'TW');
  const hasUs = secPicks.some(p => p.mkt === 'US');
  const refPts = ((secs[secPicks[0].mkt]||{})[secPicks[0].sym]||{}).pts || [];
  const cut = periodCutoffDate(refPts, secPeriod);

  const seriesList = secPicks.map((pk, i) => {
    const obj = (secs[pk.mkt]||{})[pk.sym] || {};
    const arr = (obj.pts || []).filter(p => p[0] >= cut);
    return { label: `${pk.mkt==='TW'?'TW ':'US '}${obj.label||pk.sym}`, arr, color: palette[i%palette.length], dash: [] };
  });
  if(hasTw) seriesList.push({ label:'基準：台股加權 (^TWII)', arr:(P.series.TWII||[]).filter(p=>p[0]>=cut), color:'#4b5563', dash:[5,4] });
  if(hasUs) seriesList.push({ label:'基準：S&P 500 (^GSPC)', arr:(P.series.SPX||[]).filter(p=>p[0]>=cut), color:'#9ca3af', dash:[3,3] });

  const dateSet = new Set();
  seriesList.forEach(s => s.arr.forEach(p => dateSet.add(p[0])));
  const dates = Array.from(dateSet).sort();
  const datasets = seriesList.map(s => {
    const mp = {}; s.arr.forEach(p => mp[p[0]] = p[1]);
    const raw = dates.map(d => mp[d] ?? null);
    const base = raw.find(v => v != null && v !== 0);
    return {
      label: s.label,
      data: raw.map(v => (v != null && base) ? Number((v / base * 100).toFixed(2)) : null),
      borderColor: s.color, borderDash: s.dash, borderWidth: s.dash.length ? 1.5 : 2,
      pointRadius: 0, tension: 0.15, spanGaps: true
    };
  });
  charts.secPick = new Chart(document.getElementById('secPickChart'), {
    type:'line', data:{ labels:dates, datasets },
    options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text'),boxWidth:12}}}, scales:baseScales() }
  });
}
function renderSectors(){
  const secs = P.sectors || { TW:{}, US:{} };
  renderSecBar('secTwBar', 'secTw', secs.TW, 'TW');
  renderSecBar('secUsBar', 'secUs', secs.US, 'US');
  renderSecPickChart();
  // Normalized rotation lines
  const grp = secs[secLineMkt] || {};
  const [sBound, eBound] = getDateBounds();
  const palette = ['#dc2626','#2563eb','#059669','#d97706','#7c3aed','#0891b2','#db2777','#4f46e5','#65a30d','#ea580c','#64748b'];
  const entries = Object.entries(grp);
  const dateSet = new Set();
  const filtered = entries.map(([sym, obj]) => {
    const arr = (obj.pts || []).filter(p => p[0] >= sBound && p[0] <= eBound);
    arr.forEach(p => dateSet.add(p[0]));
    return [obj.label || sym, arr];
  });
  const dates = Array.from(dateSet).sort();
  const datasets = filtered.map(([lbl, arr], i) => {
    const mp = {}; arr.forEach(p => mp[p[0]]=p[1]);
    const raw = dates.map(d => mp[d] ?? null);
    const base = raw.find(v => v!=null && v!==0);
    return { label:lbl, data:raw.map(v => (v!=null && base)?Number((v/base*100).toFixed(2)):null), borderColor:palette[i%palette.length], pointRadius:0, tension:0.15, spanGaps:true };
  });
  destroy('secLine');
  charts.secLine = new Chart(document.getElementById('secLineChart'), {
    type:'line', data:{ labels:dates, datasets },
    options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text'),boxWidth:12}}}, scales:baseScales() }
  });
}

function renderEq(){
  const keys = ['TWII','TW0050','SPX','NDX','SOX'];
  const cols = ['#dc2626','#f97316','#2563eb','#059669','#7c3aed'];
  const { dates, data } = alignSeries(keys, true);
  destroy('eq');
  charts.eq = new Chart(document.getElementById('eqChart'), {
    type:'line', data:{ labels:dates, datasets:keys.map((k,i)=>({ label:LABELS[k], data:data[i], borderColor:cols[i], pointRadius:0, tension:0.15, spanGaps:true })) },
    options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text')}}}, scales:baseScales() }
  });
}
function calcSMA(arr, n){
  const out = [];
  let sum = 0;
  for(let i=0;i<arr.length;i++){
    sum += arr[i];
    if(i >= n) sum -= arr[i-n];
    out.push(i >= n-1 ? Number((sum/n).toFixed(2)) : null);
  }
  return out;
}
function renderMaDrawdown(){
  const key = document.getElementById('maSel').value;
  const full = P.series[key] || [];
  if(!full.length) return;
  const valsFull = full.map(p => p[1]);
  const ma20Full = calcSMA(valsFull, 20), ma60Full = calcSMA(valsFull, 60), ma200Full = calcSMA(valsFull, 200);
  let peak = -Infinity;
  const ddFull = valsFull.map(v => { if(v > peak) peak = v; return Number(((v - peak) / peak * 100).toFixed(2)); });
  const [sBound, eBound] = getDateBounds();
  const idxs = [];
  for(let i=0;i<full.length;i++) if(full[i][0] >= sBound && full[i][0] <= eBound) idxs.push(i);
  const dates = idxs.map(i => full[i][0]);
  destroy('ma');
  charts.ma = new Chart(document.getElementById('maChart'), {
    type:'line', data:{ labels:dates, datasets:[
      { label:`收盤 (${LABELS[key]||key})`, data:idxs.map(i=>valsFull[i]), borderColor:'#111827', borderWidth:1.6, pointRadius:0 },
      { label:'MA20 (月線)', data:idxs.map(i=>ma20Full[i]), borderColor:'#2563eb', borderWidth:1.2, pointRadius:0 },
      { label:'MA60 (季線)', data:idxs.map(i=>ma60Full[i]), borderColor:'#d97706', borderWidth:1.2, pointRadius:0 },
      { label:'MA200 (年線)', data:idxs.map(i=>ma200Full[i]), borderColor:'#dc2626', borderWidth:1.3, pointRadius:0 }
    ]}, options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text'),boxWidth:12}}}, scales:baseScales() }
  });
  destroy('dd');
  charts.dd = new Chart(document.getElementById('ddChart'), {
    type:'line', data:{ labels:dates, datasets:[
      { label:'距區間高點回檔 Drawdown (%)', data:idxs.map(i=>ddFull[i]), borderColor:'#059669', backgroundColor:'#05966928', fill:true, pointRadius:0 }
    ]}, options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{labels:{color:css('--text')}}}, scales:baseScales() }
  });
}
function renderInst(){
  const who = document.getElementById('instSel').value;
  const [sBound, eBound] = getDateBounds();
  const dates = Object.keys(P.twse_inst || {}).filter(d => d >= sBound && d <= eBound).sort();
  const vals = dates.map(d => (P.twse_inst[d]||{})[who] || 0);
  let acc = 0;
  const cum = vals.map(v => (acc += v, Number(acc.toFixed(2))));
  destroy('inst');
  charts.inst = new Chart(document.getElementById('instChart'), {
    type:'bar',
    data:{ labels:dates, datasets:[
      { label:'單日買賣超 (億)', yAxisID:'y', data:vals, backgroundColor:vals.map(v=>v>=0?'#dc2626aa':'#059669aa'), borderRadius:2 },
      { type:'line', label:'區間累計 (億)', yAxisID:'y1', data:cum, borderColor:'#2563eb', pointRadius:0, tension:0.2 }
    ]},
    options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{labels:{color:css('--text')}}},
      scales:{ x:{ticks:{color:css('--muted'),maxTicksLimit:10},grid:{color:css('--grid')}}, y:{position:'left',ticks:{color:css('--muted')},grid:{color:css('--grid')}}, y1:{position:'right',ticks:{color:'#2563eb'},grid:{drawOnChartArea:false}} }
    }
  });
}
function setFxMode(m){
  fxMode = m;
  document.getElementById('fxNormBtn').classList.toggle('active', m==='norm');
  document.getElementById('fxRawBtn').classList.toggle('active', m==='raw');
  renderFx();
}
function renderFx(){
  destroy('fx');
  if(fxMode === 'norm'){
    const keys = ['USDTWD','DXY','USDJPY','EURUSD'], cols = ['#dc2626','#2563eb','#059669','#7c3aed'];
    const { dates, data } = alignSeries(keys, true);
    charts.fx = new Chart(document.getElementById('fxChart'), {
      type:'line', data:{ labels:dates, datasets:keys.map((k,i)=>({ label:LABELS[k], data:data[i], borderColor:cols[i], pointRadius:0, spanGaps:true })) },
      options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text')}}}, scales:baseScales() }
    });
  } else {
    const arr = filterSeries('USDTWD');
    charts.fx = new Chart(document.getElementById('fxChart'), {
      type:'line', data:{ labels:arr.map(x=>x[0]), datasets:[{ label:'USD/TWD', data:arr.map(x=>x[1]), borderColor:'#dc2626', pointRadius:0 }] },
      options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{labels:{color:css('--text')}}}, scales:baseScales() }
    });
  }
  const jpy = filterSeries('USDJPY'), eur = filterSeries('EURUSD');
  destroy('jpy'); charts.jpy = new Chart(document.getElementById('jpyChart'), { type:'line', data:{ labels:jpy.map(x=>x[0]), datasets:[{ label:'USD/JPY', data:jpy.map(x=>x[1]), borderColor:'#059669', pointRadius:0 }] }, options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{display:false}}, scales:baseScales() } });
  destroy('eur'); charts.eur = new Chart(document.getElementById('eurChart'), { type:'line', data:{ labels:eur.map(x=>x[0]), datasets:[{ label:'EUR/USD', data:eur.map(x=>x[1]), borderColor:'#7c3aed', pointRadius:0 }] }, options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{display:false}}, scales:baseScales() } });
  const gold = filterSeries('GOLD');
  destroy('gold'); charts.gold = new Chart(document.getElementById('goldChart'), { type:'line', data:{ labels:gold.map(x=>x[0]), datasets:[{ label:'黃金 (GC=F)', data:gold.map(x=>x[1]), borderColor:'#d97706', backgroundColor:'#d9770622', fill:true, pointRadius:0 }] }, options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{display:false}}, scales:baseScales() } });
  const { dates: oDates, data: oData } = alignSeries(['WTI','BRENT'], false);
  destroy('oil'); charts.oil = new Chart(document.getElementById('oilChart'), { type:'line', data:{ labels:oDates, datasets:[
    { label:'WTI 原油 (CL=F)', data:oData[0], borderColor:'#2563eb', pointRadius:0, spanGaps:true },
    { label:'布蘭特原油 (BZ=F)', data:oData[1], borderColor:'#dc2626', pointRadius:0, spanGaps:true }
  ] }, options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text')}}}, scales:baseScales() } });
}
function renderBond(){
  const keys = ['US10Y','US2Y','US3M'], cols = ['#dc2626','#2563eb','#059669'];
  const { dates, data } = alignSeries(keys, false);
  destroy('yield');
  charts.yield = new Chart(document.getElementById('yieldChart'), {
    type:'line', data:{ labels:dates, datasets:keys.map((k,i)=>({ label:LABELS[k], data:data[i], borderColor:cols[i], pointRadius:0, spanGaps:true })) },
    options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text')}}}, scales:baseScales() }
  });
  const sp = filterSeries('T10Y2Y');
  destroy('spread');
  charts.spread = new Chart(document.getElementById('spreadChart'), {
    type:'line', data:{ labels:sp.map(x=>x[0]), datasets:[
      { label:'10Y−2Y (%)', data:sp.map(x=>x[1]), borderColor:'#dc2626', backgroundColor:'#dc262622', fill:true, pointRadius:0 },
      { label:'0% 基準線', data:sp.map(()=>0), borderColor:'#6b7280', borderDash:[4,4], pointRadius:0 }
    ]}, options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{labels:{color:css('--text')}}}, scales:baseScales() }
  });
  const tlt = filterSeries('TLT');
  destroy('tlt');
  charts.tlt = new Chart(document.getElementById('tltChart'), {
    type:'line', data:{ labels:tlt.map(x=>x[0]), datasets:[{ label:'TLT', data:tlt.map(x=>x[1]), borderColor:'#2563eb', pointRadius:0 }] },
    options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{display:false}}, scales:baseScales() }
  });
}
function renderRate(){
  let fed = filterSeries('FEDRATE');
  let fedLabel = 'Fed 聯邦資金利率 (%)';
  if(!fed.length){ fed = filterSeries('US3M'); fedLabel = '美國 3M 國庫券殖利率（Fed 代理指標 %）'; }
  const dates = fed.map(x=>x[0]);
  const fedV = fed.map(x=>x[1]);
  const cbcV = dates.map(d => cbcOnDate(d));
  const diff = fedV.map((v,i) => Number((v - cbcV[i]).toFixed(3)));
  destroy('rate');
  charts.rate = new Chart(document.getElementById('rateChart'), {
    type:'line', data:{ labels:dates, datasets:[
      { label:fedLabel, data:fedV, borderColor:'#2563eb', pointRadius:0 },
      { label:'台灣央行重貼現率 (%)', data:cbcV, borderColor:'#dc2626', stepped:true, pointRadius:0 }
    ]}, options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text')}}}, scales:baseScales() }
  });
  destroy('rateDiff');
  charts.rateDiff = new Chart(document.getElementById('rateDiffChart'), {
    type:'line', data:{ labels:dates, datasets:[{ label:'美利率 − 台灣重貼現率 (%)', data:diff, borderColor:'#7c3aed', backgroundColor:'#7c3aed22', fill:true, pointRadius:0 }] },
    options:{ responsive:true, maintainAspectRatio:false, plugins:{legend:{labels:{color:css('--text')}}}, scales:baseScales() }
  });
}
function renderCorr(){
  const a = document.getElementById('corrA').value, b = document.getElementById('corrB').value;
  const { dates, data } = alignSeries([a, b], false);
  const pairs = [];
  for(let i=0;i<dates.length;i++) if(data[0][i]!=null && data[1][i]!=null) pairs.push([data[0][i], data[1][i]]);
  let rTxt = 'r = -';
  if(pairs.length > 5){
    const mx = pairs.reduce((s,p)=>s+p[0],0)/pairs.length, my = pairs.reduce((s,p)=>s+p[1],0)/pairs.length;
    let num=0, dx=0, dy=0;
    for(const [x,y] of pairs){ num+=(x-mx)*(y-my); dx+=(x-mx)**2; dy+=(y-my)**2; }
    const r = (dx>0 && dy>0) ? num/Math.sqrt(dx*dy) : 0;
    rTxt = `相關係數 r = ${r.toFixed(3)}（n=${pairs.length}）`;
  }
  document.getElementById('corrBadge').textContent = rTxt;
  destroy('corr');
  charts.corr = new Chart(document.getElementById('corrChart'), {
    type:'line', data:{ labels:dates, datasets:[
      { label:LABELS[a], yAxisID:'y', data:data[0], borderColor:'#2563eb', pointRadius:0, spanGaps:true },
      { label:LABELS[b], yAxisID:'y1', data:data[1], borderColor:'#dc2626', pointRadius:0, spanGaps:true }
    ]}, options:{ responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false}, plugins:{legend:{position:'bottom',labels:{color:css('--text')}}},
      scales:{ x:{ticks:{color:css('--muted'),maxTicksLimit:10},grid:{color:css('--grid')}}, y:{position:'left',ticks:{color:'#2563eb'},grid:{color:css('--grid')}}, y1:{position:'right',ticks:{color:'#dc2626'},grid:{drawOnChartArea:false}} }
    }
  });
  renderCorrMatrix();
}
function pearsonR(arrA, arrB){
  const mpB = {}; arrB.forEach(p => mpB[p[0]] = p[1]);
  const pairs = [];
  for(const [d, v] of arrA) if(mpB[d] != null && v != null) pairs.push([v, mpB[d]]);
  if(pairs.length < 5) return null;
  const mx = pairs.reduce((s,p)=>s+p[0],0)/pairs.length, my = pairs.reduce((s,p)=>s+p[1],0)/pairs.length;
  let num=0, dx=0, dy=0;
  for(const [x,y] of pairs){ num+=(x-mx)*(y-my); dx+=(x-mx)**2; dy+=(y-my)**2; }
  return (dx>0 && dy>0) ? num/Math.sqrt(dx*dy) : 0;
}
function pickCorrPair(a, b){
  document.getElementById('corrA').value = a;
  document.getElementById('corrB').value = b;
  renderCorr();
}
function renderCorrMatrix(){
  const keys = ['TWII','SPX','NDX','SOX','USDTWD','DXY','USDJPY','GOLD','WTI','US10Y','TLT','VIX'].filter(k => (P.series[k]||[]).length > 10);
  const short = { TWII:'台股', SPX:'S&P', NDX:'NDX', SOX:'費半', USDTWD:'USD/TWD', DXY:'DXY', USDJPY:'JPY', GOLD:'黃金', WTI:'WTI', US10Y:'10Y', TLT:'TLT', VIX:'VIX' };
  const sMap = {}; keys.forEach(k => sMap[k] = filterSeries(k));
  const bgFor = r => {
    if(r == null) return 'transparent';
    const a = Math.min(0.82, Math.abs(r) * 0.78 + 0.08);
    return r >= 0 ? `rgba(220,38,38,${a.toFixed(2)})` : `rgba(37,99,235,${a.toFixed(2)})`;
  };
  let html = '<thead><tr><th></th>' + keys.map(k => `<th style="text-align:center;padding:5px 4px;">${short[k]}</th>`).join('') + '</tr></thead><tbody>';
  for(const a of keys){
    html += `<tr><td style="font-weight:600;padding:5px 6px;">${short[a]}</td>`;
    for(const b of keys){
      const r = a === b ? 1 : pearsonR(sMap[a], sMap[b]);
      const fg = r != null && Math.abs(r) >= 0.45 ? '#fff' : css('--text');
      html += `<td onclick="pickCorrPair('${a}','${b}')" style="cursor:pointer;text-align:center;padding:5px 4px;background:${bgFor(r)};color:${fg};font-weight:${Math.abs(r||0)>=0.6?'700':'400'};">${r!=null?r.toFixed(2):'-'}</td>`;
    }
    html += '</tr>';
  }
  html += '</tbody>';
  document.getElementById('corrMatrix').innerHTML = html;
}

(function init(){
  const opts = Object.entries(LABELS).map(([k,v])=>`<option value="${k}">${v}</option>`).join('');
  document.getElementById('corrA').innerHTML = opts;
  document.getElementById('corrB').innerHTML = opts;
  document.getElementById('corrA').value = 'TWII';
  document.getElementById('corrB').value = 'USDTWD';
  syncDateInputs();
  renderKpis();
  renderActive();
})();
</script>
</body>
</html>
"""


def main() -> int:
    src = Path("data/market_data.json")
    if not src.exists():
        raise SystemExit("找不到 data/market_data.json，請先執行 python fetch_markets.py")
    payload = src.read_text(encoding="utf-8")
    html = HTML_TEMPLATE.replace("__PAYLOAD__", payload)
    Path("data").mkdir(exist_ok=True)
    Path("docs").mkdir(exist_ok=True)
    Path("data/dashboard.html").write_text(html, encoding="utf-8")
    Path("docs/index.html").write_text(html, encoding="utf-8")
    print(f"[OK] data/dashboard.html & docs/index.html ({len(html)/1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
