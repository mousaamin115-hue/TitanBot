# -*- coding: utf-8 -*-
"""
PROJECT: TITAN OMEGA (CLOUD EDITION)
TYPE: TELEGRAM BOT + INSTITUTIONAL ENGINE + HEARTBEAT SERVER
STATUS: DEPLOYMENT READY
"""

import logging
import json
import time
import io
import platform
import threading
import requests
import urllib3
import pandas as pd
import numpy as np
from datetime import datetime
from collections import deque
from http.server import HTTPServer, BaseHTTPRequestHandler

# کتابخانه‌های تلگرام
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler

# ---------------------------------------------------------------------------
# 1. CONFIGURATION & SETUP
# ---------------------------------------------------------------------------
# ⚠️ توکن جدید خود را دقیقاً در خط زیر جایگزین کنید ⚠️
BOT_TOKEN = "8118298877:AAGjYQHyCAK2YMdifCmnieCKntIRyzOHsSU"

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# تنظیمات لاگینگ برای سرور
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

if platform.system() == 'Windows':
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

class Config:
    # ENDPOINTS
    SPOT_URL = "https://api.binance.com"
    FUTURES_URL = "https://fapi.binance.com"
    
    # HEADERS (Anti-Detection)
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0"
    }
    
    # CONSTANTS
    HISTORY_DEPTH = 1000       
    DEPTH_LEVELS = 1000        
    BUCKET_PCT = 0.0005        
    MIN_WALL_BTC = 15.0        
    MAX_LATENCY_MS = 3000      
    Z_SCORE_LIMIT = 3.0        
    CRASH_BID_LIMIT = 10.0     
    VALUE_AREA_PCT = 0.70      
    LEVERAGE_TIERS = [100, 50, 25, 10] 
    AI_MEMORY_SIZE = 100       
    AI_LEARNING_RATE = 0.1     

# ---------------------------------------------------------------------------
# 2. HEARTBEAT SERVER (برای جلوگیری از خوابیدن سرور رایگان)
# ---------------------------------------------------------------------------
class SimpleHTTP(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'Titan Omega System is ONLINE and WATCHING.')

def start_web_server():
    """این تابع یک سرور وب کوچک روی پورت 10000 ایجاد می‌کند"""
    try:
        server = HTTPServer(('0.0.0.0', 10000), SimpleHTTP)
        print("❤️ [HEARTBEAT] Web Server Running on Port 10000")
        server.serve_forever()
    except Exception as e:
        print(f"⚠️ Heartbeat Error: {e}")

# ---------------------------------------------------------------------------
# 3. TITAN OMEGA CORE LOGIC (مغز تحلیلگر)
# ---------------------------------------------------------------------------
class TitanVault:
    def __init__(self):
        self.data = {
            "meta": {
                "timestamp": 0, "latency_ms": 0, "system_status": "BOOTING", "scan_count": 0
            },
            "ai_adaptation": {
                "learning_status": "PRE_TRAINING", 
                "dynamic_thresholds": {
                    "wall_density_strong": 1.5, "wall_density_weak": 1.0,  
                    "absorption_high": 300.0, "relative_vol_high": 2.0
                }
            },
            "price_volatility": {
                "price": 0.0, "atr_val": 0.0, "atr_pct": 0.0, 
                "relative_volume": 0.0, "bb_width": 0.0, "chop_index": 0.0, "regime": "CALC"
            },
            "structure_macro": {
                "vwap_weekly": 0.0, "vwap_monthly": 0.0, "vwap_yearly": 0.0, "bias": "NEUTRAL"
            },
            "money_flow": {
                "spot_cvd_24h": 0.0, "perp_cvd_24h": 0.0, "net_flow_delta": 0.0, 
                "flow_state": "CALC", "absorption_ratio": 0.0, "absorption_status": "NONE"
            },
            "fuel_leverage": {
                "open_interest_usd": 0.0, "oi_change_4h_pct": 0.0, "funding_rate": 0.0, "risk_level": "NORMAL"
            },
            "psychology": {
                "ls_top_positions": 0.0, "ls_global_accounts": 0.0, "sentiment_read": "WAIT"
            },
            "depth_liquidity": {
                "imbalance_near_02pct": 0.0, "imbalance_far_1pct": 0.0, "bid_ask_ratio": 0.0, 
                "spoof_status": "NONE", "major_wall_price": 0.0, "major_wall_vol": 0.0, 
                "wall_delta_vol": 0.0, "wall_type": "NONE", "wall_density": 0.0, "wall_quality": "CHECKING",
                "wall_distance": 0.0
            },
            "risk_insurance": {
                "data_integrity": "CHECKING", "volume_z_score": 0.0, "wash_trading_index": 0.0, "flash_crash_risk": "UNKNOWN"
            },
            "auction_profile": {
                "poc_price": 0.0, "val_price": 0.0, "vah_price": 0.0,
                "auction_state": "CALC", "vacuum_distance": 0.0, "next_hvn": 0.0
            },
            "liquidation_map": {
                "magnet_price": 0.0, "magnet_type": "NONE", "status": "CALC",
                "leverage_tier": 0, "confluence_score": 0, "distance_to_kill": 0.0
            }
        }

class TitanBrain:
    def __init__(self, vault):
        self.vault = vault
        self.session = requests.Session()
        self.session.verify = False
        self.session.headers.update(Config.HEADERS)
        self.spot_df = None
        self.depth_snapshot = None
        
        # حافظه موقت برای محاسبات دلتا
        self.memory = {
            "last_wall_vol": 0.0, "last_wall_price": 0.0, "scan_counter": 0
        }
        # حافظه هوش مصنوعی
        self.ai_buffers = {
            "wall_densities": deque(maxlen=Config.AI_MEMORY_SIZE),
            "absorption_ratios": deque(maxlen=Config.AI_MEMORY_SIZE),
            "relative_vols": deque(maxlen=Config.AI_MEMORY_SIZE)
        }
        # محدودیت‌های هوش مصنوعی
        self.ai_limits = {
            "density_strong": 1.5, "density_weak": 1.0, "abs_high": 300.0, "vol_high": 2.0
        }

    def _update_ai_thresholds(self):
        """به‌روزرسانی پارامترهای AI بر اساس دیتای جمع شده"""
        if len(self.ai_buffers["wall_densities"]) > 5:
            self.vault.data["ai_adaptation"]["learning_status"] = "ACTIVE_ADAPTING"
            
            strong_d = np.percentile(self.ai_buffers["wall_densities"], 75)
            weak_d = np.percentile(self.ai_buffers["wall_densities"], 25)
            abs_h = np.percentile(self.ai_buffers["absorption_ratios"], 80)
            vol_h = np.percentile(self.ai_buffers["relative_vols"], 85)
            
            self.ai_limits["density_strong"] = max(1.2, float(strong_d)) 
            self.ai_limits["density_weak"] = max(0.5, float(weak_d))
            self.ai_limits["abs_high"] = max(200.0, float(abs_h))
            self.ai_limits["vol_high"] = max(1.5, float(vol_h))
            
            # ثبت در حافظه
            self.vault.data["ai_adaptation"]["dynamic_thresholds"]["wall_density_strong"] = self.ai_limits["density_strong"]
            self.vault.data["ai_adaptation"]["dynamic_thresholds"]["wall_density_weak"] = self.ai_limits["density_weak"]
            self.vault.data["ai_adaptation"]["dynamic_thresholds"]["absorption_high"] = self.ai_limits["abs_high"]
            self.vault.data["ai_adaptation"]["dynamic_thresholds"]["relative_vol_high"] = self.ai_limits["vol_high"]

    def run_full_scan(self):
        """اجرای تمام لایه‌های تحلیلی به ترتیب"""
        try:
            logging.info("Starting Full Scan...")
            self._update_ai_thresholds()
            self._scan_1_macro()
            self._scan_2_structure()
            self._scan_3_flow_upgraded()
            self._scan_4_fuel()
            self._scan_5_psych()
            self._scan_6_depth_memory_ai()
            self._scan_7_insurance()
            self._scan_8_auction()
            self._scan_9_liquidation_cluster()
            
            # آپدیت متادیتا
            self.memory["scan_counter"] += 1
            self.vault.data["meta"]["timestamp"] = int(time.time())
            self.vault.data["meta"]["scan_count"] = self.memory["scan_counter"]
            
            # لاجیک وضعیت نهایی
            ins = self.vault.data["risk_insurance"]
            depth = self.vault.data["depth_liquidity"]
            auc = self.vault.data["auction_profile"]
            
            if ins["data_integrity"] == "STALE_DATA": status = "DANGER_LATENCY_HALT"
            elif ins["flash_crash_risk"] == "CRITICAL": status = "DANGER_NO_LIQUIDITY"
            elif depth["spoof_status"] == "SPOOFED_SUPPORT": status = "WARNING_FAKE_WALLS"
            elif "CHOP" in auc["auction_state"]: status = "HOLD_RANGE_BOUND"
            else: status = "OPERATIONAL_SWING_READY"
            
            self.vault.data["meta"]["system_status"] = status
            logging.info(f"Scan Complete. Status: {status}")

        except Exception as e:
            error_msg = f"SYSTEM_ERROR: {str(e)}"
            self.vault.data["meta"]["system_status"] = error_msg
            logging.error(error_msg)

    # --- LAYER METHODS ---
    def _scan_1_macro(self):
        r = self.session.get(f"{Config.SPOT_URL}/api/v3/klines", params={'symbol': 'BTCUSDT', 'interval': '4h', 'limit': 30})
        df = pd.DataFrame(r.json(), dtype=float)
        price = float(df[4].iloc[-1])
        tr = pd.concat([df[2]-df[3], abs(df[2]-df[4].shift()), abs(df[3]-df[4].shift())], axis=1).max(axis=1)
        atr = tr.rolling(14).mean().iloc[-1]
        sma = df[4].rolling(20).mean(); std = df[4].rolling(20).std()
        bbw = ((sma + 2*std) - (sma - 2*std)) / sma * 100
        chop = 100 * np.log10(tr.rolling(14).sum() / (df[2].rolling(14).max() - df[3].rolling(14).min())) / np.log10(14)
        vol_sma = df[5].rolling(20).mean().iloc[-1]; cur_vol = float(df[5].iloc[-1])
        rvol = cur_vol / (vol_sma + 1e-9)
        self.ai_buffers["relative_vols"].append(rvol)
        v = self.vault.data["price_volatility"]
        v["price"] = price; v["atr_val"] = float(atr); v["atr_pct"] = float((atr/price)*100)
        v["bb_width"] = float(bbw.iloc[-1]); v["chop_index"] = float(chop.iloc[-1]); v["relative_volume"] = float(rvol)
        if v["atr_pct"] < 1.0 and v["bb_width"] < 5.0: v["regime"] = "SQUEEZE_PRE_BREAKOUT"
        elif v["chop_index"] < 38: v["regime"] = "TRENDING_ACTIVE"
        else: v["regime"] = "CHOPPY_RANGING"

    def _scan_2_structure(self):
        r = self.session.get(f"{Config.SPOT_URL}/api/v3/klines", params={'symbol': 'BTCUSDT', 'interval': '15m', 'limit': Config.HISTORY_DEPTH})
        df = pd.DataFrame(r.json(), dtype=float); df['t'] = pd.to_datetime(df[0], unit='ms')
        self.spot_df = df
        r_y = self.session.get(f"{Config.SPOT_URL}/api/v3/klines", params={'symbol': 'BTCUSDT', 'interval': '1d', 'limit': 365})
        df_y = pd.DataFrame(r_y.json(), dtype=float); df_y['t'] = pd.to_datetime(df_y[0], unit='ms')
        def vwap(d): return (d[7].cumsum()/d[5].cumsum()).iloc[-1]
        cw = df['t'].iloc[-1].isocalendar().week; cm = df['t'].iloc[-1].month; cy = datetime.now().year
        vw_w = vwap(df[df['t'].dt.isocalendar().week == cw].copy())
        vw_m = vwap(df[df['t'].dt.month == cm].copy())
        vw_y = vwap(df_y[df_y['t'].dt.year == cy].copy())
        s = self.vault.data["structure_macro"]
        s["vwap_weekly"] = float(vw_w); s["vwap_monthly"] = float(vw_m); s["vwap_yearly"] = float(vw_y)
        price = self.vault.data["price_volatility"]["price"]
        if price > vw_w and price > vw_y: s["bias"] = "BULLISH_CONTROL"
        elif price < vw_w and price < vw_y: s["bias"] = "BEARISH_CONTROL"
        else: s["bias"] = "MIXED_CONFLICT"

    def _scan_3_flow_upgraded(self):
        self.spot_df['d'] = 2 * self.spot_df[9] - self.spot_df[5]
        s_cvd = self.spot_df['d'].tail(96).sum()
        r = self.session.get(f"{Config.FUTURES_URL}/fapi/v1/klines", params={'symbol': 'BTCUSDT', 'interval': '15m', 'limit': 96})
        df_p = pd.DataFrame(r.json(), dtype=float)
        p_cvd = (2*df_p[9] - df_p[5]).sum()
        f = self.vault.data["money_flow"]
        f["spot_cvd_24h"] = float(s_cvd); f["perp_cvd_24h"] = float(p_cvd); f["net_flow_delta"] = float(s_cvd + p_cvd)
        price = self.vault.data["price_volatility"]["price"]; vwap = self.vault.data["structure_macro"]["vwap_weekly"]
        if s_cvd < -100 and p_cvd > 100: f["flow_state"] = "BEARISH_TRAP_DIVERGENCE"
        elif s_cvd > 100 and p_cvd < -100: f["flow_state"] = "BULLISH_TRAP_DIVERGENCE"
        elif s_cvd < 0 and price > vwap: f["flow_state"] = "BEARISH_PRICE_DIV"
        elif s_cvd > 0 and price < vwap: f["flow_state"] = "BULLISH_PRICE_DIV"
        else: f["flow_state"] = "CONVERGENT_NORMAL"
        last_candle = self.spot_df.iloc[-1]; candle_range = max(last_candle[2] - last_candle[3], 0.01)
        abs_ratio = last_candle[5] / candle_range
        f["absorption_ratio"] = float(abs_ratio)
        self.ai_buffers["absorption_ratios"].append(abs_ratio)
        if abs_ratio > self.ai_limits["abs_high"] * 3: f["absorption_status"] = "EXTREME_ABSORPTION_WALL"
        elif abs_ratio > self.ai_limits["abs_high"]: f["absorption_status"] = "ACTIVE_DEFENSE"
        else: f["absorption_status"] = "NONE"

    def _scan_4_fuel(self):
        r = self.session.get(f"{Config.FUTURES_URL}/fapi/v1/premiumIndex", params={'symbol': 'BTCUSDT'})
        fund = float(r.json()['lastFundingRate']) * 100
        r2 = self.session.get(f"{Config.FUTURES_URL}/futures/data/openInterestHist", params={'symbol': 'BTCUSDT', 'period': '4h', 'limit': 2})
        d = r2.json()
        curr = float(d[-1]['sumOpenInterestValue']); prev = float(d[-2]['sumOpenInterestValue'])
        chg = ((curr - prev)/prev)*100
        l = self.vault.data["fuel_leverage"]
        l["open_interest_usd"] = curr; l["oi_change_4h_pct"] = chg; l["funding_rate"] = fund
        l["risk_level"] = "HIGH_LEVERAGE_RISK" if chg > 5.0 else "STABLE"

    def _scan_5_psych(self):
        ts = int(time.time()*1000)
        r1 = self.session.get(f"{Config.FUTURES_URL}/futures/data/topLongShortPositionRatio", params={'symbol': 'BTCUSDT', 'period': '4h', 'limit': 1, '_t': ts})
        r2 = self.session.get(f"{Config.FUTURES_URL}/futures/data/globalLongShortAccountRatio", params={'symbol': 'BTCUSDT', 'period': '4h', 'limit': 1, '_t': ts})
        top = float(r1.json()[0]['longShortRatio']); glob = float(r2.json()[0]['longShortRatio'])
        psy = self.vault.data["psychology"]; psy["ls_top_positions"] = top; psy["ls_global_accounts"] = glob
        if top > 1.2 and glob < 0.9: psy["sentiment_read"] = "SMART_MONEY_LONGING"
        elif top < 0.8 and glob > 1.1: psy["sentiment_read"] = "SMART_MONEY_SHORTING"
        elif top > 1.5: psy["sentiment_read"] = "WHALE_LONG_BIAS"
        else: psy["sentiment_read"] = "MIXED_NEUTRAL"

    def _scan_6_depth_memory_ai(self):
        r = self.session.get(f"{Config.SPOT_URL}/api/v3/depth", params={'symbol': 'BTCUSDT', 'limit': Config.DEPTH_LEVELS})
        self.depth_snapshot = r.json()
        d = self.depth_snapshot
        bids = np.array(d['bids'], dtype=float); asks = np.array(d['asks'], dtype=float)
        price = self.vault.data["price_volatility"]["price"]
        lim_near = price * 0.002; vb_near = bids[bids[:,0] >= (price - lim_near)]; va_near = asks[asks[:,0] <= (price + lim_near)]
        imb_near = np.sum(vb_near[:,1]) / (np.sum(va_near[:,1]) + 1e-9)
        lim_far = price * 0.01; vb_far = bids[bids[:,0] >= (price - lim_far)]; va_far = asks[asks[:,0] <= (price + lim_far)]
        imb_far = np.sum(vb_far[:,1]) / (np.sum(va_far[:,1]) + 1e-9)
        spoof_st = "REAL_ORGANIC"
        if imb_far > 1.2 and imb_near < 0.6: spoof_st = "SPOOFED_SUPPORT"
        elif imb_far < 0.8 and imb_near > 1.4: spoof_st = "SPOOFED_RESISTANCE"
        elif imb_near < 0.3: spoof_st = "THIN_SKIN_DANGER"
        bs = price * Config.BUCKET_PCT
        def find_wall(orders):
            df = pd.DataFrame(orders, columns=['p','v']); df['b'] = (df['p'] // bs) * bs
            w = df.groupby('b')['v'].sum(); w = w[w.index != (price // bs) * bs]
            if w.empty: return 0,0,0,0
            idx = w.idxmax(); vol = w.max()
            back = w.loc[idx-3*bs : idx-bs].sum() if orders[0,0] < price else w.loc[idx+bs : idx+3*bs].sum()
            den = back/(vol+1e-9)
            return idx, vol, den, den
        bp, bv, bd, _ = find_wall(bids); ap, av, ad, _ = find_wall(asks)
        liq = self.vault.data["depth_liquidity"]
        liq["imbalance_near_02pct"] = float(imb_near); liq["imbalance_far_1pct"] = float(imb_far)
        liq["spoof_status"] = spoof_st; liq["bid_ask_ratio"] = float(np.sum(vb_far[:,1]) / (np.sum(va_far[:,1]) + 1e-9))
        current_wall_vol = 0.0; wall_dens = 0.0
        if bv > av and bv > Config.MIN_WALL_BTC:
            liq["major_wall_price"] = float(bp); liq["major_wall_vol"] = float(bv); liq["wall_type"] = "SUPPORT"
            liq["wall_density"] = float(bd); current_wall_vol = bv; wall_dens = bd
        elif av > bv and av > Config.MIN_WALL_BTC:
            liq["major_wall_price"] = float(ap); liq["major_wall_vol"] = float(av); liq["wall_type"] = "RESISTANCE"
            liq["wall_density"] = float(ad); current_wall_vol = av; wall_dens = ad
        else:
            liq["wall_type"] = "NO_WALL"; liq["major_wall_vol"] = 0.0; liq["wall_quality"] = "NONE"
        if wall_dens > 0: self.ai_buffers["wall_densities"].append(wall_dens)
        if wall_dens > self.ai_limits["density_strong"]: liq["wall_quality"] = "STRONG_CONCRETE"
        elif wall_dens < self.ai_limits["density_weak"]: liq["wall_quality"] = "WEAK_PAPER"
        else: liq["wall_quality"] = "NORMAL"
        delta = current_wall_vol - self.memory["last_wall_vol"]
        liq["wall_delta_vol"] = float(delta); self.memory["last_wall_vol"] = current_wall_vol
        liq["wall_distance"] = float(abs(price - liq["major_wall_price"])) if liq["major_wall_vol"] > 0 else 0.0

    def _scan_7_insurance(self):
        ins = self.vault.data["risk_insurance"]
        srv = self.session.get(f"{Config.SPOT_URL}/api/v3/time").json()['serverTime']
        lat = abs(int(time.time()*1000) - srv)
        self.vault.data["meta"]["latency_ms"] = lat
        ins["data_integrity"] = "VALID" if lat < Config.MAX_LATENCY_MS else "STALE_DATA"
        if self.spot_df is not None:
            vols = self.spot_df[5].rolling(100)
            z = (float(self.spot_df[5].iloc[-1]) - vols.mean().iloc[-1]) / (vols.std().iloc[-1] + 1e-9)
            ins["volume_z_score"] = float(z)
            rng = (float(self.spot_df[2].iloc[-1]) - float(self.spot_df[3].iloc[-1])) / float(self.spot_df[3].iloc[-1]) * 100
            ins["wash_trading_index"] = 100.0 if z > 2.0 and rng < 0.05 else float(z / (rng + 0.01))
        if self.depth_snapshot:
            bids = np.array(self.depth_snapshot['bids'], dtype=float)
            if np.sum(bids[:50, 1]) < Config.CRASH_BID_LIMIT: ins["flash_crash_risk"] = "CRITICAL"
            else: ins["flash_crash_risk"] = "SECURE"

    def _scan_8_auction(self):
        df = self.spot_df; 
        if df is None: return
        step = 25.0; vp = df.copy(); vp['b'] = (vp[4] // step) * step
        prof = vp.groupby('b')[5].sum().sort_index()
        poc = prof.idxmax(); total = prof.sum(); loc = prof.index.get_loc(poc); curr = prof.iloc[loc]; up = loc; dn = loc
        while curr < (total * Config.VALUE_AREA_PCT):
            u_v = prof.iloc[up+1] if up+1 < len(prof) else 0
            d_v = prof.iloc[dn-1] if dn-1 >= 0 else 0
            if u_v > d_v: curr += u_v; up += 1
            else: curr += d_v; dn -= 1
            if up==len(prof)-1 and dn==0: break
        val = prof.index[dn]; vah = prof.index[up]; curr_p = self.vault.data["price_volatility"]["price"]
        auc = self.vault.data["auction_profile"]
        auc["poc_price"] = float(poc); auc["val_price"] = float(val); auc["vah_price"] = float(vah)
        if val <= curr_p <= vah:
            auc["auction_state"] = "INSIDE_VALUE_CHOP"; auc["next_hvn"] = float(poc); auc["vacuum_distance"] = 0.0
        else:
            if curr_p > vah:
                upper = prof[prof.index > curr_p]; tgt = upper.idxmax() if not upper.empty else 0
                auc["auction_state"] = "BREAKOUT_BULLISH"; auc["next_hvn"] = float(tgt); auc["vacuum_distance"] = float(tgt - curr_p)
            else:
                lower = prof[prof.index < curr_p]; tgt = lower.idxmax() if not lower.empty else 0
                auc["auction_state"] = "BREAKOUT_BEARISH"; auc["next_hvn"] = float(tgt); auc["vacuum_distance"] = float(curr_p - tgt)

    def _scan_9_liquidation_cluster(self):
        poc = self.vault.data["auction_profile"]["poc_price"]
        curr_p = self.vault.data["price_volatility"]["price"]
        if poc == 0: return
        valid_targets = []
        for lev in Config.LEVERAGE_TIERS:
            s_kill = poc * (1 + 1/lev); l_kill = poc * (1 - 1/lev)
            if s_kill > curr_p * 1.001: valid_targets.append({"p": s_kill, "type": "SHORT_LIQ", "lev": lev, "dist": abs(curr_p - s_kill)})
            if l_kill < curr_p * 0.999: valid_targets.append({"p": l_kill, "type": "LONG_LIQ", "lev": lev, "dist": abs(curr_p - l_kill)})
        liq = self.vault.data["liquidation_map"]
        if not valid_targets:
            liq["status"] = "NO_TARGETS"; liq["magnet_price"] = 0.0
        else:
            closest = min(valid_targets, key=lambda x: x['dist'])
            confluence = 0
            for t in valid_targets:
                if abs(t['p'] - closest['p']) / closest['p'] < 0.01: confluence += 1
            swing_candidates = [t for t in valid_targets if t['lev'] <= 50]
            if swing_candidates:
                closest_swing = min(swing_candidates, key=lambda x: x['dist'])
                if closest_swing['dist'] < (closest['dist'] * 3): closest = closest_swing
            liq["magnet_price"] = float(closest['p']); liq["magnet_type"] = closest['type']
            liq["leverage_tier"] = closest['lev']; liq["confluence_score"] = confluence
            liq["distance_to_kill"] = float(closest['dist']); liq["status"] = "LIVE_MAGNET_FOUND"

# ---------------------------------------------------------------------------
# 4. TELEGRAM HANDLER (رابط کاربری)
# ---------------------------------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user.first_name
    await update.message.reply_text(f"🚀 TITAN OMEGA: CONNECTED.\nدر حال اسکن عمیق بازار برای {user}...")

    try:
        # ساخت نمونه جدید برای هر اسکن
        vault = TitanVault()
        brain = TitanBrain(vault)
        
        # اجرای اسکن کامل
        brain.run_full_scan()
        
        # دریافت خروجی
        final_data = vault.data
        
        # آماده‌سازی فایل خروجی
        json_str = json.dumps(final_data, indent=4, ensure_ascii=False)
        json_file = io.BytesIO(json_str.encode('utf-8'))
        filename = f"TITAN_Analysis_{int(time.time())}.json"
        json_file.name = filename
        
        # ارسال فایل
        await update.message.reply_document(
            document=json_file,
            caption="✅ **TITAN SCAN COMPLETE.**\nفایل پیوست شامل دیتای خام و تحلیل‌های هوش مصنوعی است.",
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ ERROR: {str(e)}")

# ==============================================================================
# 5. MAIN EXECUTION BLOCK (نقطه شروع)
# ==============================================================================
if __name__ == '__main__':
    # مرحله ۱: استارت سرور Heartbeat در یک ترد جداگانه
    web_thread = threading.Thread(target=start_web_server)
    web_thread.daemon = True
    web_thread.start()
    
    # مرحله ۲: استارت ربات تلگرام
    print(">> TITAN OMEGA SYSTEM INITIATED")
    print(">> LISTENING FOR TELEGRAM COMMANDS...")
    
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    start_handler = CommandHandler('start', start)
    application.add_handler(start_handler)
    
    # اجرای مداوم
    application.run_polling()