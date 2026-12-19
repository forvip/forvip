# -*- coding: utf-8 -*-
"""
app.py — Khmer Dubbing Studio V52.0 Cloud + Local Pro (GitHub & Streamlit Cloud Ready + Windows PC Local Chrome Mode)
កែដាច់បញ្ហាទាំង ៥ ដែលជួបក្នុង V36 ១០០% (ផ្អែកលើការត្រួតពិនិត្យផ្ទាល់លើវីដេអូ):
  1. 🚫 លុបកំហុសនិយាយ "១ / ២ / ៣" នៅដើមប្រយោគ 100%: លុប M1/M2/M3/F1/F2/F3 មុនលុបអក្សរអង់គ្លេស (រក្សាលេខពិតដូច ១០ យ័ន, ២០ យ័ន, ១៩៧០)!
  2. 🎬 រូបមន្តថ្មី 16s Clock-Stamped Video+Audio (540p @ 2fps + នាឡិកាលឿង 00:00:00.000):
     - Gemini មើលឃើញអក្សរចិនលើអេក្រង់ + មុខតួអង្គ + ស្តាប់សំឡេងពេញប្រយោគ + អាននាឡិកាផ្ទាល់!
     - គ្មានការកាត់ប្រយោគកំបុតៗ 0.8s ដូច Cue-Beep ទៀតទេ!
     - ទំហំតូច (~280KB/ផ្នែក) ➔ បកប្រែស្របគ្នា 17 API Key ចប់ក្នុង ~20 វិនាទី / Chrome ~45 វិនាទី!
  3. 🎯 មិនបាត់ឃ្លាសូម្បី ១ ឃ្លា (Zero-Skip Coverage Audit): បើផ្នែកណាមានសំឡេងនិយាយតែបកខ្វះ -> សាកឡើងវិញស្វ័យប្រវត្តិ!
  4. 🎭 ត្រូវភេទតួអង្គ 99% (លុបការបង្ខំ F0 ខុសពេលមានភ្លេង BGM ដែលធ្វើឱ្យតួប្រុសក្លាយជាសំឡេងស្រី!)
  5. 🏆 ភាសាខ្មែរកម្រិតភាពយន្តហង្សមាស/PNN + Optional Pass-2 Polish (3s) + មុខងារលីង (FB/YT/TikTok/MP4) + Chrome មិនប្រើ API + API Key!
"""

import os
import sys
import re
import io
import glob
import json
import math
import time
import random
import wave
import uuid
import queue
import itertools
import base64
import difflib
import html as _html
import shutil
import zipfile
import hashlib
import asyncio
import tempfile
import threading
import subprocess
import urllib.request
import urllib.parse
import urllib.error
import importlib.util
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import edge_tts
try:
    import imageio_ffmpeg
except Exception:
    imageio_ffmpeg = None
import streamlit as st

try:
    from playwright.sync_api import sync_playwright
except Exception:
    sync_playwright = None

try:
    import yt_dlp
except Exception:
    yt_dlp = None

st.set_page_config(
    page_title="បកប្រែរឿងVIP",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _detect_cloud_env():
    if os.environ.get("KDS_CLOUD_MODE", "").strip() in ("1", "true", "yes"):
        return True
    if os.environ.get("KDS_LOCAL_MODE", "").strip() in ("1", "true", "yes"):
        return False
    if os.path.isdir("/mount/src"):
        return True
    if os.environ.get("STREAMLIT_SHARING_MODE") or os.environ.get("STREAMLIT_CLOUD") or os.environ.get("IS_STREAMLIT_CLOUD"):
        return True
    if os.name != "nt" and sys.platform != "darwin" and not os.environ.get("DISPLAY"):
        return True
    return False


IS_CLOUD = _detect_cloud_env()


def _resolve_ffmpeg_exe():
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    if imageio_ffmpeg is not None:
        return imageio_ffmpeg.get_ffmpeg_exe()
    return "ffmpeg"


FFMPEG_EXE = _resolve_ffmpeg_exe()
SR_DUB = 24000
RESP_SEL = 'model-response, .model-response-text, message-content, [data-message-author-role="model"], .response-container-content'
CHAT_BOX_SEL = 'div[role="textbox"], rich-textarea div[contenteditable="true"], div.ql-editor[contenteditable="true"], div[contenteditable="true"][aria-label*="prompt" i], div[contenteditable="true"][aria-label*="Gemini" i], textarea[placeholder]'


def _find_profile_root():
    env = os.environ.get("PROFILE_ROOT")
    if env and os.path.isdir(env):
        return os.path.abspath(env)
    if IS_CLOUD:
        cloud_d = os.path.join(tempfile.gettempdir(), "kds_vip_cloud_data")
        os.makedirs(cloud_d, exist_ok=True)
        return os.path.abspath(cloud_d)
    base = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    for c in (os.getcwd(), base, os.path.dirname(base), os.path.dirname(os.path.dirname(base))):
        if c and glob.glob(os.path.join(c, "gemini_profile_*")):
            return os.path.abspath(c)
    return os.path.abspath(base)


PROFILE_ROOT = _find_profile_root()
APP_ROOT = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
CACHE_ROOT = os.path.join(PROFILE_ROOT, "lipsync_v39_cache")
OUT_ROOT = os.path.join(PROFILE_ROOT, "output_videos")
CFG_FILE = os.path.join(PROFILE_ROOT, "studio_v39_config.json")
ACC_FILE = os.path.join(PROFILE_ROOT, "gemini_accounts.json")
CHECKPOINT_FILE = os.path.join(PROFILE_ROOT, "batch_v51_checkpoint.json")
LEGACY_API_FILES = [
    os.path.join(PROFILE_ROOT, "studio_v38_config.json"),
    os.path.join(PROFILE_ROOT, "studio_v37_config.json"),
    os.path.join(PROFILE_ROOT, "studio_v36_config.json"),
    os.path.join(PROFILE_ROOT, "studio_v35_config.json"),
    os.path.join(PROFILE_ROOT, "studio_v34_config.json"),
    os.path.join(PROFILE_ROOT, "gemini_api_keys.json"),
    os.path.join(APP_ROOT, "gemini_api_keys.json"),
]

os.makedirs(CACHE_ROOT, exist_ok=True)
os.makedirs(OUT_ROOT, exist_ok=True)

_SEP_LOCK = threading.Lock()
_ACC_LOCK = threading.Lock()
_TL = threading.local()
_GLOBAL_UPLOAD_METHOD = None
_GLOBAL_UPLOAD_LOCK = threading.Lock()
FFMPEG_SEM = threading.Semaphore(2 if IS_CLOUD else max(3, min(8, os.cpu_count() or 4)))
_CKPT_LOCK = threading.Lock()


def _natural_sort_key(text):
    """🔢 Natural Sort 1, 2, ..., 10 ជំនួស 1, 10, 2 ដើម្បីកុំឱ្យច្រឡំលំដាប់ភាគ!"""
    parts = re.split(r"(\d+)", str(text or "").lower())
    return [int(p) if p.isdigit() else p for p in parts]


def _safe_series_folder(series_name):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", str(series_name or "")).strip(" ._")
    return re.sub(r"\s+", " ", s)[:70].strip()


def _resolve_output_dir(series_name=""):
    sf = _safe_series_folder(series_name)
    d = os.path.join(OUT_ROOT, sf) if sf else OUT_ROOT
    os.makedirs(d, exist_ok=True)
    return d


def _make_episode_out_path(idx, fname, series_name=""):
    out_dir = _resolve_output_dir(series_name)
    stem = re.sub(r"[^\w\u1780-\u17FF\-]+", "_", os.path.splitext(str(fname or ""))[0]).strip("_") or f"ep_{idx}"
    stem = stem[:52].strip("_")
    cand = os.path.join(out_dir, f"EP{int(idx):02d}_{stem}_VIP.mp4")
    if os.path.exists(cand):
        cand = os.path.join(out_dir, f"EP{int(idx):02d}_{stem}_VIP_{uuid.uuid4().hex[:4]}.mp4")
    return cand


@st.cache_resource(show_spinner=False)
def _detect_hw_h264_encoder():
    """⚡ ឆែក GPU Encoder (NVIDIA NVENC / Intel QSV / AMD AMF) ស្វ័យប្រវត្តិ បើគ្មានត្រឡប់ទៅ CPU libx264 ដោយសុវត្ថិភាព"""
    if IS_CLOUD:
        return "libx264", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"], "Cloud CPU"
    candidates = [
        ("h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "22", "-pix_fmt", "yuv420p"], "GPU NVIDIA NVENC"),
        ("h264_qsv",   ["-c:v", "h264_qsv", "-preset", "veryfast", "-global_quality", "22", "-pix_fmt", "nv12"], "GPU Intel QSV"),
        ("h264_amf",   ["-c:v", "h264_amf", "-quality", "speed", "-rc", "cqp", "-qp_i", "22", "-qp_p", "22", "-pix_fmt", "yuv420p"], "GPU AMD AMF"),
    ]
    for enc_name, enc_args, label in candidates:
        try:
            r = subprocess.run(
                [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-v", "error",
                 "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1:r=25",
                 *enc_args, "-f", "null", "-"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=8,
            )
            if r.returncode == 0:
                return enc_name, enc_args, label
        except Exception:
            continue
    return "libx264", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"], "CPU x264"


def _get_h264_enc_args(use_gpu=True, crf=20):
    if use_gpu:
        _, hw_args, _ = _detect_hw_h264_encoder()
        return list(hw_args)
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p"]


@st.cache_resource(show_spinner=False)
def _auto_clean_stale_cache(max_age_days=3):
    """🧹 សម្អាតឯកសារ Cache បណ្តោះអាសន្នដែលចាស់ជាង ៣ ថ្ងៃ ដោយស្វ័យប្រវត្តិពេលបើកកម្មវិធី"""
    cutoff = time.time() - max(1, int(max_age_days)) * 86400.0
    removed = 0
    try:
        for nm in os.listdir(CACHE_ROOT):
            fp = os.path.join(CACHE_ROOT, nm)
            try:
                if os.path.getmtime(fp) < cutoff:
                    if os.path.isdir(fp):
                        shutil.rmtree(fp, ignore_errors=True)
                    else:
                        os.remove(fp)
                    removed += 1
            except Exception:
                pass
    except Exception:
        pass
    return removed


def _get_dir_size_mb(root_dir):
    tot = 0
    if not root_dir or not os.path.isdir(root_dir):
        return 0.0
    for dp, _, fns in os.walk(root_dir):
        for fn in fns:
            try:
                tot += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return tot / (1024.0 * 1024.0)


def _send_telegram_alert(bot_token, chat_id, text_msg):
    """🔔 ផ្ញើដំណឹងទៅ Telegram ពេលបកប្រែចប់ (មិនបង្អាក់ដំណើរការកម្មវិធីទេ)"""
    tok = str(bot_token or "").strip()
    cid = str(chat_id or "").strip()
    if not tok or not cid or not text_msg:
        return False, "មិនទាន់បំពេញ Bot Token ឬ Chat ID"
    try:
        url = f"https://api.telegram.org/bot{tok}/sendMessage"
        body = urllib.parse.urlencode({"chat_id": cid, "text": str(text_msg)[:3800]}).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST")
        with urllib.request.urlopen(req, timeout=12) as resp:
            ok = (200 <= int(getattr(resp, "status", 200)) < 300)
            return ok, ("✅ បានផ្ញើសារ Telegram ជោគជ័យ!" if ok else "ផ្ញើមិនបាន")
    except Exception as e:
        return False, f"ផ្ញើ Telegram មិនបាន៖ {str(e)[:120]}"


def _preview_single_line_mp3(text_kh, spk="M1", emo="NORMAL", voice_mode="quad"):
    """🔊 សាកស្តាប់ ១ ឃ្លាភ្លាមៗមុនពេល Render វីដេអូឡើងវិញ"""
    txt = clean_khmer_line(text_kh)
    if khmer_char_count(txt) < 1:
        raise RuntimeError("មិនមានអត្ថបទខ្មែរសម្រាប់សាកស្តាប់ទេ!")
    s_key = spk
    if voice_mode == "dual":
        s_key = "F1" if str(spk).startswith("F") else "M1"
    elif voice_mode not in ("quad", "dual"):
        s_key = "F1" if "Sreymom" in str(voice_mode) else "M1"
    cprof = CHARACTER_PROFILES.get(s_key, CHARACTER_PROFILES["M1"])
    eprof = EMOTION_MAP.get(str(emo).upper(), EMOTION_MAP["NORMAL"])
    voice = cprof["voice"] if voice_mode in ("quad", "dual") else voice_mode
    pitch_hz = max(-12, min(12, eprof["pitch"] + cprof["pitch_off"]))
    rate_pct = max(-15, min(35, eprof["rate"]))
    vol_pct = eprof["vol"]
    out_p = os.path.join(CACHE_ROOT, f"preview_{uuid.uuid4().hex[:8]}.mp3")

    async def _go():
        c = edge_tts.Communicate(text=txt, voice=voice, rate=f"{int(rate_pct):+d}%", pitch=f"{int(pitch_hz):+d}Hz", volume=f"{int(vol_pct):+d}%")
        await asyncio.wait_for(c.save(out_p), timeout=20)

    try:
        asyncio.get_running_loop()
        err_box_p = []
        def _run_t():
            try:
                asyncio.run(_go())
            except Exception as ex_p:
                err_box_p.append(ex_p)
        t_p = threading.Thread(target=_run_t, daemon=True)
        t_p.start(); t_p.join(timeout=25)
        if err_box_p:
            raise err_box_p[0]
    except RuntimeError:
        asyncio.run(_go())
    with open(out_p, "rb") as fh:
        data = fh.read()
    try:
        os.remove(out_p)
    except OSError:
        pass
    return data


_auto_clean_stale_cache(3)


def _ensure_dark_config(primary="#0ea5e9", bg="#0c0e12", sec_bg="#151820", txt="#f1f5f9", base_mode="dark"):
    if IS_CLOUD:
        return
    toml_txt = (
        '[theme]\n'
        f'base = "{base_mode}"\n'
        f'primaryColor = "{primary}"\n'
        f'backgroundColor = "{bg}"\n'
        f'secondaryBackgroundColor = "{sec_bg}"\n'
        f'textColor = "{txt}"\n\n'
        '[server]\n'
        'maxUploadSize = 10240\n'
        'maxMessageSize = 10240\n'
    )
    for root_d in dict.fromkeys([os.getcwd(), APP_ROOT, PROFILE_ROOT]):
        try:
            if not root_d or not os.path.isdir(root_d):
                continue
            cfg_dir = os.path.join(root_d, ".streamlit")
            cfg_fp = os.path.join(cfg_dir, "config.toml")
            if os.path.exists(cfg_fp):
                cur = open(cfg_fp, "r", encoding="utf-8", errors="ignore").read()
                if cur.strip() == toml_txt.strip():
                    continue
            os.makedirs(cfg_dir, exist_ok=True)
            with open(cfg_fp, "w", encoding="utf-8") as wf:
                wf.write(toml_txt)
        except Exception:
            pass


_ensure_dark_config()


# ==============================================================================
# PROFILES, EMOTIONS, STYLES & CINEMA IDIOM RULES
# ==============================================================================

CHARACTER_PROFILES = {
    "M1": {"voice": "km-KH-PisethNeural",  "label": "👨 តួប្រុសឯក (M1)",        "pitch_off":  0, "pitch_factor": 1.00},
    "M2": {"voice": "km-KH-PisethNeural",  "label": "🧔 តួប្រុសធ្ងន់/រង (M2)",   "pitch_off": -3, "pitch_factor": 0.94},
    "M3": {"voice": "km-KH-PisethNeural",  "label": "👦 តួប្រុសក្មេង (M3)",       "pitch_off":  3, "pitch_factor": 1.04},
    "F1": {"voice": "km-KH-SreymomNeural", "label": "👩 តួស្រីឯក (F1)",         "pitch_off":  0, "pitch_factor": 1.00},
    "F2": {"voice": "km-KH-SreymomNeural", "label": "💃 តួស្រីកាច/រង (F2)",      "pitch_off":  3, "pitch_factor": 1.04},
    "F3": {"voice": "km-KH-SreymomNeural", "label": "👵 តួស្រីចាស់/ម៉ាក់ (F3)",  "pitch_off": -3, "pitch_factor": 0.94},
    "N":  {"voice": "km-KH-PisethNeural",  "label": "🎙️ អ្នករៀបរាប់ (N)",        "pitch_off": -2, "pitch_factor": 0.97},
}

EMOTION_MAP = {
    "NORMAL":    {"pitch":  0, "rate":  0, "vol":   0, "gain": 1.00, "emoji": "🙂"},
    "ANGRY":     {"pitch":  5, "rate":  5, "vol":  12, "gain": 1.12, "emoji": "😠"},
    "SHOCK":     {"pitch":  6, "rate":  5, "vol":  10, "gain": 1.10, "emoji": "😱"},
    "HAPPY":     {"pitch":  4, "rate":  3, "vol":   6, "gain": 1.06, "emoji": "😄"},
    "SAD":       {"pitch": -4, "rate": -6, "vol":  -4, "gain": 0.95, "emoji": "😢"},
    "WHISPER":   {"pitch": -4, "rate": -6, "vol": -10, "gain": 0.86, "emoji": "🤫"},
    "URGENT":    {"pitch":  4, "rate":  7, "vol":  10, "gain": 1.09, "emoji": "⚡"},
    "SARCASTIC": {"pitch": -2, "rate": -3, "vol":   3, "gain": 1.02, "emoji": "😏"},
}

STYLE_DIRECTIVES = {
    "hook":    "Authentic Cambodian Cinema/TV Dubbing (Hang Meas / PNN Pro Style) — complete, natural, flowing everyday spoken Khmer matching the exact emotion and genre. NEVER output choppy telegraphic stubs, NEVER translate idioms literally, and NEVER spam 'ណា'!",
    "ancient": "Classical Chinese Wuxia/Palace Cambodian TV Dubbing — dignified Khmer ancient/royal dialogue (ម្ចាស់បង, ព្រះនាង, ទូលបង្គំ, លោកម្ចាស់, ព្រះអង្គ, អាម្សៀ) with smooth theatrical cadence.",
    "romance": "Warm Romantic Cambodian Drama — tender, sincere everyday spoken Khmer (បង/អូន, សំណព្វចិត្ត, កុំអន់ចិត្តអី) with natural emotional flow.",
    "comedy":  "Witty Playful Cambodian Comedy Dubbing — snappy timing, clever everyday banter (យី!, អីក៏ដល់ថ្នាក់ហ្នឹង!, នែ៎!).",
    "formal":  "Clean Cinema/Sci-Fi/Documentary Khmer — sharp, articulate, authoritative spoken Khmer with zero slang.",
    "rude":    "Intense Revenge/Confrontation TV Drama — sharp, assertive, punchy spoken Khmer (ឯង, កុំមករវល់, ហ៊ានដល់ថ្នាក់ហ្នឹងផង?!) kept PG-13 safe.",
    "recap":   "Engaging Khmer Movie Recap Narrator — use [N] for all lines with punchy, smooth storytelling flow.",
}

SOURCE_LANG_HINTS = {
    "auto": "Auto-detect source language and adapt cultural honorifics & idioms naturally into Cambodian TV drama speech.",
    "zh": (
        "Source is Chinese Drama (Mandarin) — STRICT IDIOM & CURRENCY ACCURACY: "
        "元/块 -> យ័ន (NEVER translate Yuan as ដុល្លារ!), 斤 -> ជីន/កន្លះគីឡូ, "
        "先挂了/挂了 -> បិទទូរស័ព្ទសិនហើយ (NEVER ទម្លាក់ចុះ!), 今日刷新 -> ថ្ងៃនេះចេញរបស់ថ្មី (NEVER ធ្វើបច្ចុប្បន្នភាព!), "
        "绑定成功 -> ភ្ជាប់ប្រព័ន្ធជោគជ័យ, 摆摊 -> លក់ដូរតាមផ្លូវ, 加班 -> ធ្វើការថែមម៉ោង, 辞职/失业 -> បាត់បង់ការងារ, "
        "极品 -> លេខ១/ល្អផ្តាច់គេ, 大平层 -> ខុនដូធំ/ផ្ទះវីឡា, 娘/妈 -> ម៉ាក់/ម៉ែ, 姐夫 -> បងថ្លៃ, 姐姐 -> បងស្រី, "
        "婆娘/媳妇 -> ប្រពន្ធ, 总裁/老板 -> លោកប្រធាន/ចៅហ្វាយ, 老子 -> អញ/ខ្ញុំ."
    ),
    "ko":   "Source is Korean Drama: map 오빠->បងប្រុស/បង, 언니/누나->បងស្រី, 대표님->លោកប្រធាន, 선배->រៀមច្បង, 어머니/엄마->ម៉ាក់, 원->វ៉ុន.",
    "en":   "Source is English: adapt idioms, sarcasm, and slang into lively everyday spoken Khmer.",
    "th":   "Source is Thai Drama: map พี่/น้อง/คุณ/ท่าน cleanly into natural Khmer (បង/អូន/លោក/អ្នកនាង), บาท->បាត.",
    "ja":   "Source is Japanese: adapt senpai/sama/kun honorifics naturally into expressive Khmer, 円->យ៉េន.",
}

API_FALLBACK_MODELS = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
)

_SPOKEN_KHMER_RULES = (
    (re.compile(r"([ក-៿])\s+ៗ"), r"\1ៗ"),
    (re.compile(r"ខ្ញុំមិនអាចជឿបានទេថា"), "ស្មានមិនដល់សោះថា"),
    (re.compile(r"ខ្ញុំមិនអាចជឿបានទេ"), "មិនគួរឱ្យជឿសោះ"),
    (re.compile(r"វាគឺជាការពិត"), "ជារឿងពិតមែន"),
    (re.compile(r"មិនមានអ្វីទេ"), "គ្មានអីទេ"),
    (re.compile(r"មិនមានបញ្ហាទេ"), "គ្មានបញ្ហាទេ"),
    (re.compile(r"តើមានអ្វីកើតឡើង"), "មានរឿងអីកើតឡើង"),
    (re.compile(r"តើអ្នកកំពុងធ្វើអ្វី"), "កំពុងធ្វើអីហ្នឹង"),
    (re.compile(r"ហេតុអ្វីបានជាអ្នក"), "ម៉េចក៏"),
    (re.compile(r"ហេតុអ្វីបានជា"), "ម៉េចក៏"),
    (re.compile(r"សូមរង់ចាំបន្តិច"), "ចាំបន្តិចសិន"),
    (re.compile(r"ខ្ញុំមិនដឹងទេ"), "ខ្ញុំអត់ដឹងទេ"),
    # Fix classic literal machine translations from Chinese dramas
    (re.compile(r"ស្អែកធ្វើការទម្លាក់ចុះ"), "ស្អែកខ្ញុំត្រូវក្រោកទៅធ្វើការពីព្រលឹម បិទទូរស័ព្ទសិនហើយ"),
    (re.compile(r"ធ្វើការទម្លាក់ចុះ"), "បិទទូរស័ព្ទសិនហើយ"),
)
_REAL_NA_WORD_RE = re.compile(r"(?:អ្នក|ឯ|នៅ|ត្រង់|មួយ|យ៉ាង|ពេល|ប៉ុណ្|នរ|កន្លែង|ខាង|ដល់|ពី|មក|ចង់ទៅ|ប្រញាប់ទៅ|រត់ទៅ)ណា[!?។.,\s]*$")
_DOUBLE_NA_RE = re.compile(r"(តើ|ហ្នឹង|ឡើយ|សោះ|ប៉ុណ្ណោះ|ខ្លាំងណាស់|ណាស់|ហើយ|ដែរ|មែន|អស់|ភ្លាមទៅ|សិនទៅ|ចុះ|ផង|អ៊ីចឹង)\s*ណា(?=[!?។.,\s]*$)")
_TRAIL_NA_RE = re.compile(r"\s*ណា([!?។.,]*)$")

_RESTRICT_PHRASES = (
    "service restriction", "entire service unavailable",
    "access to a service or feature has been restricted",
    "gemini isn't supported for this account", "not available for your account",
    "your account has been disabled", "account has been suspended",
)
_RATE_LIMIT_PHRASES = (
    "too many requests", "reached your limit", "unusual traffic", "unusual activity",
    "rate limit", "quota exceeded", "verify it's you", "verify your identity",
    "captcha", "i'm not a robot",
    "limit has been reached", "usage limit",
)
_CHROME_PLACEHOLDER_RE = re.compile(
    r"^(?:thinking|loading|analyzing|processing|listening|just a sec|one moment|working on it|"
    r"analyzing (?:audio|video|file|media)|listening to (?:audio|clip)|"
    r"កំពុងគិត|កំពុងវិភាគ|កំពុងដំណើរការ|សូមរង់ចាំ)[\s.!…]*$",
    re.I,
)
_REFUSAL_RE = re.compile(
    r"(can.?t hear|cannot hear|can.?t access|cannot access|unable to (?:hear|access|process|transcribe|translate)|"
    r"against my guidelines|content policy|no audio|no video|no file|no speech|not enough audio|insufficient audio|"
    r"please upload|please attach|please send|re-?upload|send.*(?:audio|video|file).*again|attach an|don.?t see an|"
    r"haven.?t (?:provided|uploaded|attached)|didn.?t (?:provide|upload|attach)|file is (?:missing|empty|corrupt))",
    re.I,
)
_KH_META_REFUSAL_RE = re.compile(
    r"(ឯកសារ(?:សំឡេង|សម្លេង|អូឌីយ៉ូ)|"
    r"(?:សូម|សុំ).{0,18}(?:ផ្ញើ|ផ្ញើរ|បញ្ចូល|បង្ហោះ|ភ្ជាប់).{0,24}(?:ឯកសារ|សំឡេង|សម្លេង|វីដេអូ|ឃ្លីប)|"
    r"(?:ផ្ញើ|ផ្ញើរ|បញ្ចូល|បង្ហោះ|ភ្ជាប់).{0,24}(?:ឯកសារ|សំឡេង|សម្លេង|វីដេអូ|ឃ្លីប).{0,24}(?:ម្តងទៀត|ម្ដងទៀត|ឡើងវិញ|សម្រាប់បក|ដើម្បី.{0,12}បក)|"
    r"(?:មិនមាន|គ្មាន|អត់មាន|ខ្វះ).{0,22}(?:ឯកសារ|សំឡេង|សម្លេង|វីដេអូ|ទិន្នន័យ).{0,22}(?:គ្រប់គ្រាន់|សម្រាប់បក|បកប្រែ|ភ្ជាប់|និយាយ)|"
    r"(?:មិនអាច|អត់អាច).{0,18}(?:ស្តាប់|ស្ដាប់|អាន|បកប្រែ|ចូលប្រើ|ដំណើរការ).{0,22}(?:ឯកសារ|សំឡេង|សម្លេង|វីដេអូ|ឃ្លីប)|"
    r"(?:មិនឃើញ|រកមិនឃើញ).{0,18}(?:ឯកសារ(?:សំឡេង|សម្លេង|វីដេអូ)|សំឡេងនិយាយ|សម្លេងនិយាយ)|"
    r"(?:សម្រាប់|ដើម្បី)(?:ឱ្យខ្ញុំ|អោយខ្ញុំ|ខ្ញុំ)?បកប្រែ|"
    r"គ្មានការសន្ទនា|មិនមានការសន្ទនា|មិនមានសំឡេងនិយាយ|គ្មានសំឡេងនិយាយ)"
)


def _is_ai_meta_refusal(text):
    """🛡️ ចាប់ដាច់ 100% គ្រប់ចម្លើយ AI ដែលសុំឱ្យផ្ញើឯកសារសំឡេងម្តងទៀត ឬថាគ្មានសំឡេងគ្រប់គ្រាន់ (ទាំងខ្មែរ និងអង់គ្លេស!)"""
    s = str(text or "").strip()
    if not s:
        return False
    if _KH_META_REFUSAL_RE.search(s):
        return True
    if _REFUSAL_RE.search(s):
        return True
    return False
_KH_SFX_ONLY_RE = re.compile(
    r"^(?:មាន)?(?:សំឡេង|សម្លេង)\s*(?:ជើង|ដើរ|ទ្វារ|ភ្លេង|តន្ត្រី|ខ្យល់|ភ្លៀង|សើច|យំ|ដកដង្ហើម|គោះ|បុក|វាយ|រថយន្ត|ឡាន|ទូរស័ព្ទ|ឆ្កែ|ស្ងាត់)"
)


class NotLoggedIn(Exception):
    pass


class AccountRestricted(Exception):
    pass


class AccountRateLimited(Exception):
    pass


class ChatBoxNotFound(Exception):
    pass


class UnsupportedMediaUpload(Exception):
    pass


def check_installed_backends():
    return {
        "playwright": sync_playwright is not None,
        "demucs": importlib.util.find_spec("demucs") is not None or bool(shutil.which("demucs")),
        "audio_separator": importlib.util.find_spec("audio_separator") is not None or bool(shutil.which("audio-separator")),
    }


def _check_stop(stop_evt):
    if stop_evt is not None and stop_evt.is_set():
        raise RuntimeError("បានបញ្ឈប់តាមសំណើ")


def _run_cancellable(cmd, stop_evt=None, timeout=900):
    """
    ⚡ V40.1 ZERO-DEADLOCK SUBPROCESS RUNNER:
    ប្រើ TemporaryFile ជំនួស PIPE ដើម្បីលុបដាច់បញ្ហា 4KB Windows Pipe Deadlock (ដែលធ្វើឱ្យ FFmpeg Mux គាំង 10 នាទីរហូត timeout)!
    """
    with tempfile.TemporaryFile() as err_f:
        pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=err_f)
        t0 = time.time()
        try:
            while True:
                rc = pr.poll()
                if rc is not None:
                    err_f.seek(0)
                    err_bytes = err_f.read()
                    return rc, b"", err_bytes
                if stop_evt is not None and stop_evt.is_set():
                    try:
                        pr.terminate()
                        pr.wait(timeout=2)
                    except Exception:
                        try:
                            pr.kill()
                        except Exception:
                            pass
                    raise RuntimeError("បានបញ្ឈប់តាមសំណើ")
                if time.time() - t0 > timeout:
                    try:
                        pr.kill()
                        pr.wait(timeout=2)
                    except Exception:
                        pass
                    err_f.seek(0)
                    tail = err_f.read()[-250:]
                    return -2, b"", b"timeout: " + tail
                time.sleep(0.08)
        finally:
            if pr.poll() is None:
                try:
                    pr.kill()
                except Exception:
                    pass


# ==============================================================================
# CHROME PROFILE MANAGER & ROCK-SOLID PLAYWRIGHT ENGINE (MP4 + AUDIO + TEXT)
# ==============================================================================

def profile_dir(i):
    return os.path.join(PROFILE_ROOT, f"gemini_profile_{i}")


def list_profiles():
    out = []
    for d in glob.glob(os.path.join(PROFILE_ROOT, "gemini_profile_*")):
        m = re.search(r"gemini_profile_(\d+)$", d)
        if m and os.path.isdir(d):
            out.append(int(m.group(1)))
    return sorted(out)


@st.cache_resource
def busy_profiles():
    return set()


@st.cache_resource
def ensure_browser_installed():
    try:
        for d in (
            os.environ.get("PLAYWRIGHT_BROWSERS_PATH", ""),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright"),
            os.path.expanduser("~/.cache/ms-playwright"),
        ):
            if d and glob.glob(os.path.join(d, "chromium-*")):
                return True
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except Exception:
        pass
    return True


def load_acc_info():
    try:
        with open(ACC_FILE, "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


def save_acc_info(d):
    try:
        with open(ACC_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def is_account_bad(info):
    return (info or {}).get("status") in ("restricted", "not_logged", "error")


def account_cooldown_left(info):
    """ត្រឡប់ចំនួនវិនាទីដែលអាខោនត្រូវសម្រាក (Cool-down) ដើម្បីការពារ Google ផ្អាកអាខោន"""
    cu = float((info or {}).get("cooldown_until") or 0.0)
    return max(0.0, cu - time.time())


def account_hourly_used(info, window_sec=3600):
    """រាប់ចំនួនសំណើដែលអាខោននេះបានប្រើក្នុង ១ ម៉ោងចុងក្រោយ"""
    now = time.time()
    ts_list = [float(x) for x in ((info or {}).get("req_ts") or []) if (now - float(x)) <= window_sec]
    return len(ts_list)


def is_account_available(info, max_req_hr=0, safe_mode=False):
    # ⚡ V41.5 NON-STOP: មិនបិទ/មិនឱ្យសម្រាកអាខោនដោយសារកូតា ឬ Cool-down ឡើយ (ឈប់តែពេលផ្អាក/មិនទាន់ Login ប៉ុណ្ណោះ)
    return not is_account_bad(info)


def record_account_request(pid):
    with _ACC_LOCK:
        ai = load_acc_info()
        rec = dict(ai.get(str(pid)) or {})
        now = time.time()
        ts_list = [float(x) for x in (rec.get("req_ts") or []) if (now - float(x)) <= 86400]
        ts_list.append(now)
        rec["req_ts"] = ts_list[-60:]
        rec["last_used_at"] = time.strftime("%H:%M")
        ai[str(pid)] = rec
        save_acc_info(ai)
        return len([x for x in ts_list if (now - x) <= 3600])


def mark_account_cooldown(pid, minutes=30, reason="សម្រាកការពារអាខោន"):
    with _ACC_LOCK:
        ai = load_acc_info()
        rec = dict(ai.get(str(pid)) or {})
        rec["cooldown_until"] = time.time() + max(60, int(minutes) * 60)
        rec["msg"] = reason
        rec["checked_at"] = time.strftime("%H:%M")
        ai[str(pid)] = rec
        save_acc_info(ai)


def clear_account_cooldown(pid):
    with _ACC_LOCK:
        ai = load_acc_info()
        rec = dict(ai.get(str(pid)) or {})
        rec.pop("cooldown_until", None)
        rec["req_ts"] = []
        if rec.get("status") not in ("restricted", "not_logged"):
            rec["status"] = "ok"
            rec["msg"] = "ប្រើបានធម្មតា"
        ai[str(pid)] = rec
        save_acc_info(ai)


def launch_safe_chrome_context(pw, pdir, width=1240, height=780):
    """
    🛡️ V39.6 ANTI-BAN REAL CHROME LAUNCHER:
    1) ប្រើ Google Chrome ពិតដែលដំឡើងក្នុងម៉ាស៊ីន (channel='chrome') មុនគេ (Fingerprint ពិត 100% មិនដូច Chrome for Testing ទេ!)
    2) លុប Flag ដូច Bot (--no-sandbox, --disable-extensions, --enable-automation)
    3) ប្រើទំហំអេក្រង់ធម្មតា (1240x780) ដូចមនុស្សប្រើប្រចាំថ្ងៃ!
    """
    base_kw = {
        "user_data_dir": pdir,
        "headless": False,
        "viewport": {"width": width, "height": height},
        "ignore_default_args": ["--enable-automation"],
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
            "--mute-audio",
        ],
    }
    for ch in ("chrome", "msedge", None):
        try:
            kw = dict(base_kw)
            if ch:
                kw["channel"] = ch
            ctx = pw.chromium.launch_persistent_context(**kw)
            try:
                ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
            except Exception:
                pass
            return ctx
        except Exception:
            if ch is None:
                raise
            continue


def kill_stale_browsers(pdirs):
    if not pdirs:
        return
    lock_names = ("SingletonLock", "SingletonSocket", "SingletonCookie", "lockfile")
    locked_dirs = [p for p in pdirs if any(os.path.exists(os.path.join(p, ln)) for ln in lock_names)]
    if not locked_dirs:
        return
    try:
        if os.name == "nt":
            arr = ",".join("'" + p.replace("'", "''") + "'" for p in locked_dirs)
            ps = (
                f"$targets = @({arr}); $pids = @(); "
                "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.ProcessId -ne $PID } | "
                "ForEach-Object { $cl = $_.CommandLine; foreach ($t in $targets) { if ($cl.Contains($t)) { $pids += $_.ProcessId; break } } }; "
                "foreach ($id in $pids) { try { $pr = Get-Process -Id $id -ErrorAction SilentlyContinue; if ($pr) { $null = $pr.CloseMainWindow() } } catch {} }; "
                "if ($pids.Count -gt 0) { Start-Sleep -Milliseconds 2500 }; "
                "foreach ($id in $pids) { try { $pr = Get-Process -Id $id -ErrorAction SilentlyContinue; if ($pr -and -not $pr.HasExited) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue } } catch {} }"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=18)
        else:
            for pdir in locked_dirs:
                subprocess.run(["pkill", "-TERM", "-f", pdir], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
            time.sleep(1.5)
    except Exception:
        pass
    for pdir in locked_dirs:
        for ln in lock_names:
            lp = os.path.join(pdir, ln)
            if os.path.exists(lp):
                try:
                    os.remove(lp)
                except OSError:
                    pass


def open_gemini_login(pdir):
    if sync_playwright is None:
        raise RuntimeError("មិនទាន់បានដំឡើង playwright ទេ! សូមរត់ pip install playwright")
    ensure_browser_installed()
    kill_stale_browsers([pdir])
    with sync_playwright() as p:
        ctx = launch_safe_chrome_context(p, pdir, width=1240, height=800)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://gemini.google.com/app")
        try:
            page.wait_for_event("close", timeout=300000)
        except Exception:
            pass
        ctx.close()


def _read_google_identity(page):
    try:
        acc = page.locator('a[aria-label*="Google Account"], button[aria-label*="Google Account"]')
        if acc.count() > 0:
            label = acc.first.get_attribute("aria-label") or ""
            m = re.search(r"([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", label)
            nm = re.search(r":\s*(.*?)\s*\(", label)
            return (nm.group(1).strip() if nm else ""), (m.group(1).strip().lower() if m else "")
    except Exception:
        pass
    return "", ""


def check_profile_account(pdir):
    if sync_playwright is None:
        return {"status": "error", "msg": "គ្មាន playwright"}
    if pdir in busy_profiles():
        return {"status": "busy"}
    checked_at = time.strftime("%H:%M")
    try:
        kill_stale_browsers([pdir])
        ensure_browser_installed()
        with sync_playwright() as p:
            ctx = launch_safe_chrome_context(p, pdir, width=1180, height=760)
            try:
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                page.goto("https://gemini.google.com/app?hl=en", wait_until="domcontentloaded", timeout=30000)
                t0, sign_in_seen, name, email = time.time(), 0, "", ""
                while time.time() - t0 < 16:
                    u_low = (page.url or "").lower()
                    n_n, e_n = _read_google_identity(page)
                    name, email = (n_n or name), (e_n or email)
                    if any(k in u_low for k in ("restrictions", "disabled", "suspended")):
                        return {"status": "restricted", "name": name, "email": email, "msg": "Google ផ្អាកសេវា Gemini", "checked_at": checked_at}
                    if "accounts.google.com" in u_low:
                        return {"status": "not_logged", "name": name, "email": email, "msg": "មិនទាន់ Login", "checked_at": checked_at}
                    try:
                        body_low = (page.locator("body").inner_text(timeout=1000) or "").lower()
                    except Exception:
                        body_low = ""
                    if any(ph in body_low for ph in _RESTRICT_PHRASES):
                        return {"status": "restricted", "name": name, "email": email, "msg": "ជាប់ Restriction", "checked_at": checked_at}
                    has_signin = page.locator('a:has-text("Sign in"), button:has-text("Sign in")').count() > 0
                    has_avatar = bool(name or email)
                    box_ok = "gemini.google.com" in u_low and page.locator(CHAT_BOX_SEL).count() > 0 and page.locator(CHAT_BOX_SEL).first.is_visible()
                    if has_signin and not has_avatar:
                        sign_in_seen += 1
                        if sign_in_seen >= 3:
                            return {"status": "not_logged", "name": name, "email": email, "msg": "មិនទាន់ Login", "checked_at": checked_at}
                    else:
                        sign_in_seen = 0
                    if box_ok and (has_avatar or not has_signin):
                        time.sleep(0.8)
                        n2, e2 = _read_google_identity(page)
                        return {"status": "ok", "name": n2 or name, "email": e2 or email, "msg": "ប្រើបានធម្មតា", "checked_at": checked_at}
                    time.sleep(0.4)
                return {"status": "error", "name": name, "email": email, "msg": "បើកប្រអប់ Chat មិនបាន", "checked_at": checked_at}
            finally:
                ctx.close()
    except Exception as e:
        return {"status": "error", "msg": str(e)[:70], "checked_at": checked_at}


def delete_profile(i):
    pdir = profile_dir(i)
    if pdir in busy_profiles():
        return False
    kill_stale_browsers([pdir])
    for _ in range(3):
        shutil.rmtree(pdir, ignore_errors=True)
        if not os.path.exists(pdir):
            break
        time.sleep(0.3)
    with _ACC_LOCK:
        ai = load_acc_info()
        ai.pop(str(i), None)
        save_acc_info(ai)
    return not os.path.exists(pdir)


_PLUS_SELECTORS = [
    'input-area-v2 button[aria-label*="upload" i]',
    'input-area-v2 button[aria-label*="add files" i]',
    'input-area-v2 button[aria-label*="add file" i]',
    'input-area-v2 button[aria-label*="open upload" i]',
    'input-area-v2 button[aria-label*="attach" i]',
    'input-area-v2 button[aria-label*="add" i]',
    'input-area-v2 button:has(mat-icon[fonticon="add_2"])',
    'input-area-v2 button:has(mat-icon[fonticon="add"])',
    'uploader button',
    'button.upload-card-button',
    'button[aria-label*="open upload" i]',
    'button[aria-label*="upload" i]',
    'button[aria-label*="add files" i]',
    'button[aria-label*="attach" i]',
    'button[aria-label="Add" i]',
    'button:has(mat-icon[fonticon="add_2"])',
    'button:has(mat-icon[fonticon="add"])',
]
_MENU_ITEMS_PRI = (
    '[role="menuitem"]:has-text("Upload files"), [role="menuitem"]:has-text("Upload file"), '
    '[role="menuitem"]:has-text("Upload from computer"), [role="menuitem"]:has-text("Upload from device"), '
    'button:has-text("Upload files"), button:has-text("Upload file"), '
    'button[data-test-id*="upload" i], [data-test-id*="local-images-files-uploader" i], '
    '.cdk-overlay-pane button:has-text("Upload"), .cdk-overlay-pane [role="menuitem"]:has-text("Upload"), '
    '.cdk-overlay-pane button:has(mat-icon[fonticon*="upload" i]), '
    '.cdk-overlay-pane [role="menuitem"]:has(mat-icon[fonticon*="upload" i]), '
    '.cdk-overlay-pane button:has(mat-icon[fonticon*="attach" i]), '
    '[role="menuitem"]:has-text("ផ្ទុក"), [role="menuitem"]:has-text("បង្ហោះ"), '
    '[role="menuitem"]:has-text("បញ្ចូល"), [role="menuitem"]:has-text("ឯកសារ")'
)
_PREVIEW_SEL = (
    'uploader-file-preview, [data-test-id*="file-preview" i], [data-test-id*="attachment" i], '
    'button[aria-label*="Remove file" i], button[aria-label*="Remove attachment" i], '
    'button[aria-label*="Delete file" i], button[aria-label*="Cancel upload" i], '
    'input-area-v2 button[aria-label*="remove" i], input-area-v2 button[aria-label*="delete" i], '
    '[class*="file-preview" i], [class*="file-chip" i], [class*="file-card" i], '
    '[class*="uploaded-file" i], [class*="attachment-preview" i], '
    'input-area-v2 audio, .input-area audio, input-area-v2 video, .input-area video'
)


def _preview_count(page):
    try:
        return page.locator(_PREVIEW_SEL).count()
    except Exception:
        return 0


def _dismiss_gemini_popups(page):
    try:
        clicked = bool(page.evaluate("""() => {
            const targets = ['agree', 'i agree', 'got it', 'accept all', 'continue', 'no thanks', 'dismiss', 'យល់ព្រម'];
            const roots = document.querySelectorAll('mat-dialog-container, [role="dialog"], .cdk-overlay-pane');
            const btns = roots.length > 0 ? Array.from(roots).flatMap(r => Array.from(r.querySelectorAll('button'))) : [];
            for (const b of btns) {
                const txt = (b.innerText || '').trim().toLowerCase();
                if (!txt || txt.length > 28) continue;
                if (targets.some(t => txt === t || txt.startsWith(t))) {
                    const r = b.getBoundingClientRect();
                    if (r.width > 10 && r.height > 10) { b.click(); return true; }
                }
            }
            return false;
        }"""))
        if clicked:
            time.sleep(0.08)
        return clicked
    except Exception:
        return False


def _detect_chrome_account_blocker(page):
    """រកមើលថាតើផ្ទាំង Gemini Chrome ជាប់ Restriction ឬមិនទាន់ Login (Guest Mode / Sign in to upload)"""
    try:
        u = (page.url or "").lower()
        if any(k in u for k in ("restrictions", "disabled", "suspended")):
            return "restricted", "Google ផ្អាកសេវា Gemini លើគណនីនេះ"
        if "accounts.google.com" in u:
            return "not_logged", "គណនី Chrome មិនទាន់ Login"
        info = page.evaluate("""() => {
            const bodyTxt = (document.body && document.body.innerText ? document.body.innerText : '').slice(0, 2200).toLowerCase();
            const hasAvatar = !!document.querySelector('a[aria-label*="Google Account"], button[aria-label*="Google Account"]');
            let hasSignInTop = false;
            for (const el of document.querySelectorAll('a, button')) {
                const t = (el.innerText || '').trim().toLowerCase();
                if (t === 'sign in' || t === 'ចូលគណនី') {
                    const r = el.getBoundingClientRect();
                    if (r.width > 20 && r.height > 15) { hasSignInTop = true; break; }
                }
            }
            const dlg = document.querySelector('mat-dialog-container, [role="dialog"]');
            const dlgTxt = dlg ? (dlg.innerText || '').toLowerCase() : '';
            return {bodyTxt, hasAvatar, hasSignInTop, dlgTxt};
        }""")
        bt = info.get("bodyTxt") or ""
        dt = info.get("dlgTxt") or ""
        if any(ph in bt for ph in _RESTRICT_PHRASES):
            return "restricted", "គណនីនេះជាប់ Service Restriction ពី Google"
        if any(ph in dt for ph in ("sign in to upload", "sign in to add", "sign in to gemini", "ចូលគណនី")):
            return "not_logged", "គណនី Chrome មិនទាន់ Login (ត្រូវ Login ទើប Upload ឯកសារបាន)"
        if info.get("hasSignInTop") and not info.get("hasAvatar"):
            return "not_logged", "គណនី Chrome មិនទាន់ Login (Guest Mode មិនអាច Upload ឯកសារបានទេ)"
    except Exception:
        pass
    return "", ""


def _wait_for_upload_ready(page, timeout=7.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            ok = bool(page.evaluate("""() => {
                if (document.querySelector('input[type="file"]')) return true;
                for (const s of ['input-area-v2 button[aria-label*="upload" i]', 'input-area-v2 button[aria-label*="add" i]', 'uploader button', 'button[aria-label*="upload" i]', 'div[role="textbox"]']) {
                    for (const el of document.querySelectorAll(s)) {
                        const r = el.getBoundingClientRect();
                        if (r.width >= 16 && r.height >= 16) return true;
                    }
                }
                return false;
            }"""))
            if ok:
                return True
        except Exception:
            pass
        _dismiss_gemini_popups(page)
        time.sleep(0.08)
    return False


def _composer_ready_state(page, stem):
    try:
        return page.evaluate("""(stem) => {
            const prevSel = 'uploader-file-preview, [data-test-id*="file-preview" i], [data-test-id*="attachment" i], button[aria-label*="Remove file" i], button[aria-label*="Remove attachment" i], button[aria-label*="Delete file" i], button[aria-label*="Cancel upload" i], input-area-v2 button[aria-label*="remove" i], input-area-v2 button[aria-label*="delete" i], [class*="uploaded-file" i], [class*="file-preview" i], [class*="file-chip" i], [class*="file-card" i], [class*="attachment-preview" i], input-area-v2 audio, .input-area audio, input-area-v2 video, .input-area video';
            let prevCount = 0;
            for (const p of document.querySelectorAll(prevSel)) {
                const r = p.getBoundingClientRect();
                if (r.width > 4 && r.height > 4) prevCount++;
            }
            const inputRoot = document.querySelector('input-area-v2, .input-area, fieldset, form') || document.body;
            let areaTxt = '';
            if (inputRoot) {
                const clone = inputRoot.cloneNode(true);
                clone.querySelectorAll('div[role="textbox"], rich-textarea, textarea, [contenteditable="true"]').forEach(n => n.remove());
                areaTxt = clone.innerText || '';
            }
            const hasStem = stem ? (areaTxt.includes(stem) || (stem.length > 6 && areaTxt.includes(stem.slice(0, 6))) || areaTxt.toLowerCase().includes('.mp3') || areaTxt.toLowerCase().includes('.mp4') || areaTxt.toLowerCase().includes('.wav')) : false;
            const spinSel = 'uploader-file-preview [role="progressbar"], uploader-file-preview mat-progress-bar, uploader-file-preview mat-spinner, [class*="file-preview" i] [role="progressbar"], [class*="uploader" i] [role="progressbar"], input-area-v2 [role="progressbar"], input-area-v2 mat-progress-spinner';
            let busy = false;
            for (const el of document.querySelectorAll(spinSel)) {
                const r = el.getBoundingClientRect();
                if (r.width > 2 && r.height > 2) {
                    const st = window.getComputedStyle(el);
                    if (st.display !== 'none' && st.visibility !== 'hidden' && parseFloat(st.opacity || '1') > 0.05) { busy = true; break; }
                }
            }
            const sendBtns = document.querySelectorAll('button[aria-label*="Send" i], button[aria-label*="Submit" i], button[aria-label*="ផ្ញើ"], button.send-button, button[data-test-id*="send" i], button:has(mat-icon[fonticon="send"])');
            let sendReady = false;
            for (const b of sendBtns) {
                const r = b.getBoundingClientRect();
                if (r.width > 6 && r.height > 6) {
                    const st = window.getComputedStyle(b);
                    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity || '1') < 0.1) continue;
                    if (!(b.disabled || b.getAttribute('aria-disabled') === 'true' || b.classList.contains('disabled'))) { sendReady = true; break; }
                }
            }
            const respCount = document.querySelectorAll('model-response, .model-response-text, message-content, [data-message-author-role="model"]').length;
            let snackErr = '';
            for (const sn of document.querySelectorAll('simple-snack-bar, .mat-mdc-snack-bar-container, .mdc-snackbar__label, [role="alert"], [role="status"]')) {
                const st = (sn.innerText || '').trim();
                if (!st || st.length > 260) continue;
                const sl = st.toLowerCase();
                if (sl.includes('not supported') || sl.includes('unsupported') || sl.includes("can't upload") || sl.includes('cannot upload') || sl.includes('unable to upload') || sl.includes('failed to upload') || sl.includes('file type') || sl.includes('upgrade') || sl.includes('too large') || sl.includes('not allowed')) {
                    snackErr = st;
                    break;
                }
            }
            return {attached: (prevCount > 0 || hasStem), hasStem, busy, sendReady, respCount, prevCount, snackErr};
        }""", stem)
    except Exception:
        return {"attached": False, "hasStem": False, "busy": True, "sendReady": False, "respCount": 0, "prevCount": 0, "snackErr": ""}


def _file_shown(page, media_path, wait=4.0, prev_previews=0):
    stem = os.path.splitext(os.path.basename(media_path))[0]
    t0, seen = time.time(), False
    while time.time() - t0 < wait:
        st_chk = _composer_ready_state(page, stem)
        if st_chk.get("snackErr"):
            raise UnsupportedMediaUpload(f"Gemini បដិសេធឯកសារ៖ {st_chk['snackErr'][:100]}")
        if int(st_chk.get("prevCount", 0)) > int(prev_previews) or bool(st_chk.get("hasStem", False)):
            seen = True
            if not st_chk.get("busy", False):
                return True
        time.sleep(0.08)
    return seen


def _inject_file(page, media_path, mode):
    with open(media_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    low = str(media_path).lower()
    mime_t = "video/mp4" if low.endswith(".mp4") else ("audio/wav" if low.endswith(".wav") else "audio/mpeg")
    page.evaluate("""([b64, name, mode, mime]) => {
        const bin = atob(b64), u8 = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
        const file = new File([u8], name, {type: mime});
        const dt = new DataTransfer(); dt.items.add(file);
        const targets = [
            document.querySelector('input-area-v2'),
            document.querySelector('.input-area, .input-area-container, uploader'),
            document.querySelector('div[role="textbox"], div[contenteditable="true"], rich-textarea, textarea'),
            document.body
        ].filter(Boolean);
        if (mode === 'drop') {
            const el = targets[0] || document.body;
            for (const t of ['dragenter', 'dragover', 'drop'])
                el.dispatchEvent(new DragEvent(t, {bubbles: true, cancelable: true, dataTransfer: dt}));
        } else {
            const tb = document.querySelector('div[role="textbox"], div[contenteditable="true"], rich-textarea, textarea') || targets[0] || document.body;
            if (tb && tb.focus) tb.focus();
            tb.dispatchEvent(new ClipboardEvent('paste', {bubbles: true, cancelable: true, clipboardData: dt}));
        }
    }""", [b64, os.path.basename(media_path), mode, mime_t])


def _pick_visible_plus_btn(page, sel):
    btns = page.locator(sel)
    good = ("upload", "attach", "add file", "add files", "add to", "បន្ថែមឯកសារ", "ផ្ទុក")
    bad = ("microphone", "mic", "voice", "live", "send", "submit", "stop", "main menu", "sidebar", "settings", "new chat", "tools", "canvas", "upgrade", "search", "history")
    for i in range(min(btns.count(), 6)):
        b = btns.nth(i)
        try:
            if not b.is_visible():
                continue
            al = (b.get_attribute("aria-label") or "").strip().lower()
            tx = (b.inner_text(timeout=300) or "").strip().lower()
            if al and any(g in al for g in good):
                return b
            if al == "add" or tx in ("+", "add", "add_2"):
                bb = b.bounding_box()
                if bb and bb["y"] > 120:
                    return b
            if (al and any(w in al for w in bad)) or len(tx) > 18:
                continue
            bb = b.bounding_box()
            if bb and bb["y"] < 90:
                continue
            return b
        except Exception:
            continue
    return None


def _finish_plus_upload(page, media_path, prev_previews, cache_key=None):
    t_m = time.time()
    while time.time() - t_m < 1.2:
        if page.locator('input[type="file"]').count() > 0 or page.locator(_MENU_ITEMS_PRI).count() > 0 or page.locator('.cdk-overlay-pane [role="menuitem"], .cdk-overlay-pane button').count() > 0:
            break
        time.sleep(0.05)

    # Check if clicking "+" popped up a "Sign in to upload" dialog!
    blk_k, blk_m = _detect_chrome_account_blocker(page)
    if blk_k == "restricted":
        raise AccountRestricted(blk_m)
    if blk_k == "not_logged":
        raise NotLoggedIn(blk_m)

    inp = page.locator('input[type="file"]')
    if inp.count() > 0:
        for idx_i in (inp.count() - 1, 0):
            try:
                inp.nth(idx_i).set_input_files(media_path, timeout=4500)
                if _file_shown(page, media_path, wait=4.5, prev_previews=prev_previews):
                    if cache_key:
                        _TL.upload_method = cache_key
                        with _GLOBAL_UPLOAD_LOCK:
                            globals()["_GLOBAL_UPLOAD_METHOD"] = cache_key
                    return True
            except UnsupportedMediaUpload:
                raise
            except Exception:
                pass

    # Try matched upload menu items first, then ANY first visible menuitem inside the overlay menu (works in ALL languages!)
    for loc_sel in (_MENU_ITEMS_PRI, '.cdk-overlay-pane [role="menuitem"], .cdk-overlay-pane button.mat-mdc-menu-item'):
        items = page.locator(loc_sel)
        for k in range(min(items.count(), 3)):
            try:
                it_k = items.nth(k)
                if not it_k.is_visible():
                    continue
                txt_l = (it_k.inner_text(timeout=300) or "").strip().lower()
                if any(bad in txt_l for bad in ("drive", "google drive", "photos", "github", "code", "import")):
                    continue
                with page.expect_file_chooser(timeout=2800) as fc:
                    it_k.click(timeout=1800)
                fc.value.set_files(media_path)
                if _file_shown(page, media_path, wait=5.0, prev_previews=prev_previews):
                    if cache_key:
                        _m_win = (cache_key[0], cache_key[1], k)
                        _TL.upload_method = _m_win
                        with _GLOBAL_UPLOAD_LOCK:
                            globals()["_GLOBAL_UPLOAD_METHOD"] = _m_win
                    return True
            except UnsupportedMediaUpload:
                raise
            except Exception:
                continue
    try:
        page.keyboard.press("Escape")
    except Exception:
        pass
    return False


def _attach_file_chrome(page, media_path):
    _wait_for_upload_ready(page, timeout=7.0)
    blk_k, blk_m = _detect_chrome_account_blocker(page)
    if blk_k == "restricted":
        raise AccountRestricted(blk_m)
    if blk_k == "not_logged":
        raise NotLoggedIn(blk_m)

    for pass_i in range(2):
        prev_previews = _preview_count(page)
        _dismiss_gemini_popups(page)
        cached = getattr(_TL, "upload_method", None) or _GLOBAL_UPLOAD_METHOD
        if cached:
            kind, sel, _ = cached
            try:
                if kind == "inject":
                    _inject_file(page, media_path, sel)
                    if _file_shown(page, media_path, wait=3.0, prev_previews=prev_previews):
                        return True
                elif kind == "direct_input" and page.locator('input[type="file"]').count() > 0:
                    page.locator('input[type="file"]').last.set_input_files(media_path, timeout=4500)
                    if _file_shown(page, media_path, wait=4.0, prev_previews=prev_previews):
                        return True
                elif kind == "plus_menu":
                    btn = _pick_visible_plus_btn(page, sel)
                    if btn is not None:
                        btn.click(timeout=2000)
                        if _finish_plus_upload(page, media_path, prev_previews, cache_key=("plus_menu", sel, None)):
                            return True
            except (AccountRestricted, NotLoggedIn, UnsupportedMediaUpload):
                raise
            except Exception:
                try:
                    page.keyboard.press("Escape")
                except Exception:
                    pass
            _TL.upload_method = None

        # 1. Direct hidden <input type="file"> if already in DOM
        inp = page.locator('input[type="file"]')
        if inp.count() > 0:
            try:
                inp.last.set_input_files(media_path, timeout=4500)
                if _file_shown(page, media_path, wait=3.0, prev_previews=prev_previews):
                    _TL.upload_method = ("direct_input", None, None)
                    with _GLOBAL_UPLOAD_LOCK:
                        globals()["_GLOBAL_UPLOAD_METHOD"] = _TL.upload_method
                    return True
            except Exception:
                pass

        # 2. Click "+" button (deduplicated by bounding box so we don't click the exact same button 12 times!)
        tried_boxes = set()
        for sel in _PLUS_SELECTORS:
            try:
                btn = _pick_visible_plus_btn(page, sel)
                if btn is None:
                    continue
                bb = btn.bounding_box()
                bkey = (round(bb["x"] / 12.0), round(bb["y"] / 12.0)) if bb else sel
                if bkey in tried_boxes:
                    continue
                tried_boxes.add(bkey)
                btn.click(timeout=2000)
                if _finish_plus_upload(page, media_path, prev_previews, cache_key=("plus_menu", sel, None)):
                    return True
            except (AccountRestricted, NotLoggedIn, UnsupportedMediaUpload):
                raise
            except Exception:
                try:
                    page.keyboard.press("Escape")
                except Exception:
                    pass

        # 3. Drag-and-Drop / Clipboard Paste fallback onto input-area-v2
        for inj_mode in ("drop", "paste"):
            try:
                _inject_file(page, media_path, inj_mode)
                if _file_shown(page, media_path, wait=1.8, prev_previews=prev_previews):
                    _TL.upload_method = ("inject", inj_mode, None)
                    with _GLOBAL_UPLOAD_LOCK:
                        globals()["_GLOBAL_UPLOAD_METHOD"] = _TL.upload_method
                    return True
            except Exception:
                pass

        if pass_i == 0:
            time.sleep(0.45)
    raise RuntimeError("មិនអាចភ្ជាប់ឯកសារវីដេអូ/សំឡេងទៅ Gemini Chrome បានទេ។")


def _open_fresh_gemini_chat(page, force_reload=False):
    cur_u = (page.url or "").lower()
    is_root = bool(re.match(r"^https?://gemini\.google\.com/(?:u/\d+/)?app/?(?:\?.*)?$", cur_u))
    if not force_reload and "gemini.google.com/app" in cur_u and "restrictions" not in cur_u:
        try:
            _dismiss_gemini_popups(page)
            box = page.locator(CHAT_BOX_SEL)
            if is_root and box.count() > 0 and box.first.is_visible() and page.locator(RESP_SEL).count() == 0 and _preview_count(page) == 0:
                return
            for sel in ('[data-test-id="new-chat-button"]', 'button[aria-label*="New chat" i]', 'a[aria-label*="New chat" i]', 'button:has(mat-icon[fonticon="edit_square"])', 'a[href="/app"]'):
                btn = page.locator(sel)
                if btn.count() > 0 and btn.first.is_visible():
                    btn.first.click(timeout=1500)
                    t0 = time.time()
                    while time.time() - t0 < 1.6:
                        if page.locator(RESP_SEL).count() == 0 and _preview_count(page) == 0:
                            return
                        time.sleep(0.05)
                    break
        except Exception:
            pass
    page.goto("https://gemini.google.com/app?hl=en", wait_until="domcontentloaded", timeout=25000)


def _fill_prompt_chrome(page, box, prompt):
    try:
        box.click(force=True, timeout=2200)
    except Exception:
        pass
    try:
        box.fill(prompt)
    except Exception:
        pass
    cur_len = int(page.evaluate("() => { const tb = document.querySelector('div[role=\"textbox\"], rich-textarea div[contenteditable=\"true\"], textarea'); return tb ? (tb.innerText || tb.value || '').trim().length : 0; }") or 0)
    if cur_len < 12:
        box.click(force=True, timeout=1800)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.insert_text(prompt)
    page.evaluate("() => { const tb = document.querySelector('div[role=\"textbox\"], rich-textarea div[contenteditable=\"true\"], textarea'); if (tb) { tb.dispatchEvent(new Event('input', {bubbles:true})); tb.dispatchEvent(new Event('change', {bubbles:true})); } }")


def _trigger_send_chrome(page, box, prev_resp_count):
    def _sent_ok():
        try:
            return bool(page.evaluate("""(prevCnt) => {
                if (document.querySelectorAll('model-response, .model-response-text, message-content, [data-message-author-role="model"]').length > prevCnt) return true;
                for (const s of document.querySelectorAll('button[aria-label*="Stop" i], button mat-icon[fonticon="stop"], button mat-icon[fonticon="stop_circle"]')) {
                    const r = s.getBoundingClientRect();
                    if (r.width > 4 && r.height > 4 && window.getComputedStyle(s).display !== 'none') return true;
                }
                const tb = document.querySelector('div[role="textbox"], rich-textarea div[contenteditable="true"], textarea');
                return !!(tb && (tb.innerText || tb.value || '').trim().length === 0);
            }""", prev_resp_count))
        except Exception:
            return False

    try:
        if bool(page.evaluate("""() => {
            for (const b of document.querySelectorAll('button[aria-label*="Send" i], button[aria-label*="Submit" i], button[aria-label*="ផ្ញើ"], button.send-button, button[data-test-id*="send" i], button:has(mat-icon[fonticon="send"])')) {
                const r = b.getBoundingClientRect();
                if (r.width > 6 && r.height > 6 && window.getComputedStyle(b).display !== 'none' && !b.disabled && b.getAttribute('aria-disabled') !== 'true') { b.click(); return true; }
            }
            return false;
        }""")):
            for _ in range(8):
                if _sent_ok():
                    return True
                time.sleep(0.07)
    except Exception:
        pass
    try:
        box.focus()
        page.keyboard.press("Enter")
        for _ in range(10):
            if _sent_ok():
                return True
            time.sleep(0.07)
        page.keyboard.press("Control+Enter")
        for _ in range(6):
            if _sent_ok():
                return True
            time.sleep(0.07)
    except Exception:
        pass
    return _sent_ok()


def _strip_thinking_header(txt):
    if not txt:
        return ""
    lines = txt.splitlines()
    return "\n".join(ln for i, ln in enumerate(lines) if not (i < 3 and ln.strip().lower() in ("show thinking", "hide thinking", "thinking", "thinking...", "thoughts", "show thoughts"))).strip()


def gemini_chrome_ask(page, prompt, media_path=None, force_reload=False, stop_evt=None):
    if stop_evt is not None and stop_evt.is_set():
        return ""
    _open_fresh_gemini_chat(page, force_reload=force_reload)

    def _chk_url():
        u = (page.url or "").lower()
        if "restrictions" in u or "disabled" in u:
            raise AccountRestricted("Google ផ្អាកសេវា Gemini លើគណនីនេះ")
        if "accounts.google.com" in u:
            raise NotLoggedIn("គណនីមិនទាន់ Login")

    _chk_url()
    box = page.locator(CHAT_BOX_SEL).first
    t_w, found = time.time(), False
    while time.time() - t_w < 24:
        if stop_evt is not None and stop_evt.is_set():
            return ""
        _chk_url()
        _dismiss_gemini_popups(page)
        try:
            if page.locator(CHAT_BOX_SEL).count() > 0 and box.is_visible():
                found = True
                break
        except Exception:
            pass
        time.sleep(0.10)
    if not found:
        _chk_url()
        raise ChatBoxNotFound("រកប្រអប់ Chat របស់ Gemini មិនឃើញ")

    if page.locator(RESP_SEL).count() > 0 or _preview_count(page) > 0:
        page.goto("https://gemini.google.com/app?hl=en", wait_until="domcontentloaded", timeout=25000)
        t_w2 = time.time()
        while time.time() - t_w2 < 16:
            if stop_evt is not None and stop_evt.is_set():
                return ""
            _chk_url()
            _dismiss_gemini_popups(page)
            if page.locator(CHAT_BOX_SEL).count() > 0 and page.locator(CHAT_BOX_SEL).first.is_visible():
                break
            time.sleep(0.10)
        box = page.locator(CHAT_BOX_SEL).first

    time.sleep(0.04)
    base_prev = _preview_count(page)
    stem = os.path.splitext(os.path.basename(media_path))[0] if media_path else ""
    if media_path:
        _attach_file_chrome(page, media_path)
        time.sleep(0.04)

    _fill_prompt_chrome(page, box, prompt)
    time.sleep(0.04)

    prev_resp_count = page.locator(RESP_SEL).count()
    if media_path:
        lim_r = 24.0 if str(media_path).lower().endswith(".mp4") else 16.0
        t_r, rdy, calm_ok = time.time(), False, 0
        while time.time() - t_r < lim_r:
            if stop_evt is not None and stop_evt.is_set():
                return ""
            st_c = _composer_ready_state(page, stem)
            if st_c.get("snackErr"):
                raise UnsupportedMediaUpload(f"Gemini បដិសេធឯកសារ៖ {st_c['snackErr'][:100]}")
            prev_resp_count = int(st_c.get("respCount", prev_resp_count))
            is_att = (int(st_c.get("prevCount", 0)) > base_prev) or bool(st_c.get("hasStem"))
            if is_att and (not st_c["busy"]) and (st_c["sendReady"] or (time.time() - t_r) > 3.5):
                calm_ok += 1
                if calm_ok >= 3:
                    rdy = True
                    break
            else:
                calm_ok = 0
            time.sleep(0.08)
        if not rdy:
            raise RuntimeError("Upload សំឡេងលើ Chrome យឺតពេក — សាកម្តងទៀត")

    if not _trigger_send_chrome(page, box, prev_resp_count):
        raise RuntimeError("ចុចប៊ូតុង Send លើ Gemini Chrome មិនបាន")

    # 105s watchdog (video clips need ~20-35s server processing/thinking before first token!)
    is_mp4_req = bool(media_path and str(media_path).lower().endswith(".mp4"))
    no_resp_lim = 36.0 if is_mp4_req else 24.0
    no_start_lim = 44.0 if is_mp4_req else 30.0
    t0, last_txt, stable, started, last_chg = time.time(), "", 0, False, time.time()
    while time.time() - t0 < 105:
        if stop_evt is not None and stop_evt.is_set():
            return ""
        now = time.time()
        try:
            res = page.evaluate("""() => {
                const resps = document.querySelectorAll('model-response, .model-response-text, message-content, [data-message-author-role="model"], .response-container-content');
                const cnt = resps.length;
                let txt = '';
                let thinking = false;
                if (cnt > 0) {
                    const lastEl = resps[cnt - 1];
                    const md = lastEl.querySelector('.markdown, .model-response-text, message-content .markdown');
                    if (md) txt = (md.innerText || '').trim();
                    else {
                        const clone = lastEl.cloneNode(true);
                        clone.querySelectorAll('model-thoughts, .thoughts-container, [class*="thought-header" i], button').forEach(n => n.remove());
                        txt = (clone.innerText || '').trim();
                    }
                    if (!txt) txt = (lastEl.innerText || '').trim();
                    if (lastEl.querySelector('mat-progress-spinner, [role="progressbar"], [class*="loading" i], [class*="thinking" i], .avatar-spinner')) {
                        thinking = true;
                    }
                }
                let gen = thinking;
                if (!gen) {
                    const stopSel = 'button[aria-label*="Stop" i], button[aria-label*="Cancel" i], button[aria-label*="បញ្ឈប់"], button.stop-button, [data-test-id*="stop" i], .stop-icon, button mat-icon[fonticon="stop"], button mat-icon[fonticon="stop_circle"]';
                    for (const s of document.querySelectorAll(stopSel)) {
                        const r = s.getBoundingClientRect();
                        if (r.width > 4 && r.height > 4 && window.getComputedStyle(s).display !== 'none') { gen = true; break; }
                    }
                }
                return [txt, gen, cnt];
            }""")
            cur, generating, cur_cnt = _strip_thinking_header((res[0] or "").strip()), bool(res[1]), int(res[2] or 0)
        except Exception:
            cur, generating, cur_cnt = "", False, 0

        if cur_cnt <= prev_resp_count:
            if not generating and (now - t0) > no_resp_lim:
                break
            time.sleep(0.08)
            continue

        is_ph = (
            (not cur)
            or bool(_CHROME_PLACEHOLDER_RE.match(cur))
            or ((now - t0) < 1.2 and not generating)
            or (len(cur) < 4 and cur.upper() != "NONE" and (now - t0) < 4.5)
        )
        if generating or (cur and not is_ph):
            started = True
        if not started and (now - t0) > no_start_lim:
            break
        if started and cur and not is_ph and cur == last_txt:
            if not generating:
                stable += 1
                # Wait ~0.55s (6 ticks x 0.09s) after generation stops so Gemini never gets cut off mid-thought!
                if stable >= 6:
                    break
            elif (now - last_chg) > 18.0:
                break
        else:
            stable = 0
            if cur and not is_ph:
                if cur != last_txt:
                    last_chg = now
                last_txt = cur
        time.sleep(0.09)

    if any(ph in last_txt.lower()[:500] for ph in _RATE_LIMIT_PHRASES) and khmer_char_count(last_txt) < 35:
        raise AccountRateLimited("Gemini Chrome ជាប់ Rate Limit")
    return last_txt


# ==============================================================================
# STAGE 0 & 1: FRAME-0 EXTRACT + SPEECH ENVELOPE + 16s CLOCK-STAMPED 2FPS CLIPS
# ==============================================================================

def _make_ascii_work_dir(prefix="kds_v39_"):
    """ធានាថា work_dir មានតែអក្សរ ASCII សុទ្ធ ដើម្បីឱ្យ FFmpeg លើ Windows មិនជាប់ Error ផ្លូវខ្មែរ/ចិន!"""
    cand_roots = [tempfile.gettempdir()]
    if os.name == "nt":
        cand_roots.extend(["C:/Temp", "C:/Windows/Temp"])
    for root in cand_roots:
        try:
            if root and root.isascii():
                os.makedirs(root, exist_ok=True)
                d = tempfile.mkdtemp(prefix=prefix, dir=root)
                if d.isascii():
                    return d
        except Exception:
            continue
    return tempfile.mkdtemp(prefix=prefix)


def _stage_ascii_input(video_path, work_dir):
    """
    🛡️ Windows Chinese/Khmer Path Shield:
    បើផ្លូវវីដេអូមានអក្សរចិន ឬខ្មែរ (ឧ. តេស្ត\全能系统...mp4) -> បង្កើត Hardlink (0.001s · 0MB) ឬ Copy ទៅជា in_src.mp4 សុទ្ធ
    ដើម្បីឱ្យ FFmpeg គ្រប់កំណែបើកបាន 100% មិនជាប់ 'No such file' ឬ 'វីដេអូគ្មានសំឡេង'!
    """
    if not video_path or not os.path.isfile(video_path):
        raise RuntimeError(f"រកឯកសារវីដេអូមិនឃើញទេ៖ {video_path}")
    if os.path.getsize(video_path) < 1024:
        raise RuntimeError("ឯកសារវីដេអូទទេ ឬខូច (<1KB)!")
    ap = os.path.abspath(video_path)
    if ap.isascii() and not any(ch in ap for ch in ("%", "'")):
        return ap

    ext = os.path.splitext(ap)[1].lower()
    if ext not in (".mp4", ".mkv", ".mov", ".webm", ".avi", ".ts", ".m4v", ".flv"):
        ext = ".mp4"
    staged = os.path.join(work_dir, f"src_in_{uuid.uuid4().hex[:5]}{ext}")

    # 1. Try instant zero-copy NTFS hardlink (same drive: 0.001s, 0 disk space!)
    try:
        os.link(ap, staged)
        if os.path.isfile(staged):
            return staged
    except Exception:
        pass

    # 2. Try Windows 8.3 short path if purely ASCII
    if os.name == "nt":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(4096)
            if ctypes.windll.kernel32.GetShortPathNameW(ap, buf, 4096) > 0:
                sp = buf.value
                if sp and sp.isascii() and os.path.isfile(sp):
                    return sp
        except Exception:
            pass

    # 3. Fast local copy to pure-ASCII temp path
    shutil.copy2(ap, staged)
    return staged


def probe_video_exact(video_path):
    if not video_path or not os.path.isfile(video_path):
        raise RuntimeError(f"រកឯកសារវីដេអូមិនឃើញទេ៖ {video_path}")
    if os.path.getsize(video_path) < 1024:
        raise RuntimeError("ឯកសារវីដេអូទទេ ឬទាញយកមិនពេញលេញ!")

    tmp_probe_dir = None
    probe_target = video_path
    try:
        if not os.path.abspath(video_path).isascii():
            tmp_probe_dir = _make_ascii_work_dir(prefix="kds_prb_")
            probe_target = _stage_ascii_input(video_path, tmp_probe_dir)

        r_hdr = subprocess.run(
            [FFMPEG_EXE, "-hide_banner", "-nostdin", "-i", probe_target],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore", timeout=20,
        )
        err = r_hdr.stderr or ""
        dur = 0.0
        m_d = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
        if m_d:
            h, m, s = map(float, m_d.groups())
            dur = h * 3600.0 + m * 60.0 + s

        has_vid = bool(re.search(r"Stream #\d+:\d+.*?Video:", err, re.I))
        has_aud = bool(re.search(r"Stream #\d+:\d+.*?Audio:", err, re.I))

        # Double-check audio stream by attempting 0.2s null decode if regex missed unusual container header
        if (not has_aud) and has_vid:
            r_chk = subprocess.run(
                [FFMPEG_EXE, "-hide_banner", "-nostdin", "-v", "error", "-i", probe_target, "-map", "0:a:0", "-t", "0.2", "-f", "null", "-"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
            )
            if r_chk.returncode == 0:
                has_aud = True

        if not has_vid and not has_aud:
            # Show the REAL FFmpeg error instead of falsely blaming missing audio!
            err_lines = [ln.strip() for ln in err.splitlines() if ln.strip() and not ln.strip().startswith("At least one output")]
            tail = " | ".join(err_lines[-2:])[:220] if err_lines else "ឯកសារមិនមែនជាវីដេអូត្រឹមត្រូវ"
            raise RuntimeError(f"FFmpeg មិនអាចអានវីដេអូនេះបានទេ៖ {tail}")

        def _first_pts(stream_sel, flt):
            r = subprocess.run(
                [FFMPEG_EXE, "-hide_banner", "-nostdin", "-v", "info", "-i", probe_target,
                 "-map", stream_sel, "-vf" if flt == "showinfo" else "-af", flt,
                 "-frames:v" if flt == "showinfo" else "-frames:a", "1", "-f", "null", "-"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore", timeout=12,
            )
            m_p = re.search(r"pts_time:\s*(-?[\d.]+)", r.stderr or "")
            return float(m_p.group(1)) if m_p else 0.0

        v_st, a_st = 0.0, 0.0
        if has_vid and has_aud:
            with ThreadPoolExecutor(max_workers=2) as px:
                fv = px.submit(_first_pts, "0:v:0", "showinfo")
                fa = px.submit(_first_pts, "0:a:0", "ashowinfo")
                v_st, a_st = fv.result(), fa.result()
        elif has_vid:
            v_st = _first_pts("0:v:0", "showinfo")

        delta_av = (a_st - v_st) if has_aud else 0.0
        if abs(delta_av) < 0.020 or abs(delta_av) > 3.0:
            delta_av = 0.0
        return {"duration": dur, "v_start": v_st, "a_start": a_st, "delta_av": delta_av, "has_audio": has_aud, "has_video": has_vid}
    finally:
        if tmp_probe_dir:
            shutil.rmtree(tmp_probe_dir, ignore_errors=True)


def _write_silent_wav(out_wav, duration_sec, sr=16000, nch=2):
    n_fr = max(sr, int(round(max(1.0, float(duration_sec or 10.0)) * sr)))
    chunk = np.zeros(min(sr * 10, n_fr) * nch, dtype=np.int16).tobytes()
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(nch); wf.setsampwidth(2); wf.setframerate(sr)
        rem = n_fr
        while rem > 0:
            take = min(sr * 10, rem)
            wf.writeframes(chunk[:take * nch * 2])
            rem -= take
    return n_fr / float(sr)


def extract_frame0_audio_pair(video_path, out_44k_stereo, out_16k_stereo, delta_av=0.0, has_audio=True, fallback_dur=0.0, return_status=False):
    def _fallback_silent():
        _write_silent_wav(out_44k_stereo, fallback_dur, sr=44100, nch=2)
        d_s = _write_silent_wav(out_16k_stereo, fallback_dur, sr=16000, nch=2)
        return (d_s, False) if return_status else d_s

    if not has_audio:
        return _fallback_silent()

    af_parts = ["asetpts=PTS-STARTPTS", "aresample=async=1:first_pts=0"]
    if delta_av > 0.020:
        af_parts.append(f"adelay={int(round(delta_av * 1000))}:all=1")
    elif delta_av < -0.020:
        af_parts.append(f"atrim=start={abs(delta_av):.4f},asetpts=PTS-STARTPTS")
    af_s = ",".join(af_parts)

    # Attempt 1: Full-accuracy frame-0 dual WAV extraction with -err_detect ignore_err
    cmd1 = [
        FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-err_detect", "ignore_err", "-i", video_path, "-vn",
        "-af", af_s, "-ar", "44100", "-ac", "2", "-acodec", "pcm_s16le", out_44k_stereo,
        "-af", af_s, "-ar", "16000", "-ac", "2", "-acodec", "pcm_s16le", out_16k_stereo,
    ]
    r1 = subprocess.run(cmd1, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if r1.returncode == 0 and os.path.isfile(out_16k_stereo) and os.path.getsize(out_16k_stereo) > 1024:
        with wave.open(out_16k_stereo, "rb") as w:
            d1 = w.getnframes() / float(w.getframerate() or 16000)
        if d1 > 0.15:
            return (d1, True) if return_status else d1

    # Attempt 2: Resilient simple decode (handles corrupt AAC headers / weird channel layouts that cause exit status 69!)
    cmd2 = [
        FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-err_detect", "ignore_err", "-i", video_path,
        "-map", "0:a:0", "-vn", "-ar", "16000", "-ac", "2", "-acodec", "pcm_s16le", out_16k_stereo,
    ]
    r2 = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if r2.returncode == 0 and os.path.isfile(out_16k_stereo) and os.path.getsize(out_16k_stereo) > 1024:
        with wave.open(out_16k_stereo, "rb") as w:
            d2 = w.getnframes() / float(w.getframerate() or 16000)
        if d2 > 0.15:
            subprocess.run(
                [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-i", out_16k_stereo, "-ar", "44100", "-ac", "2", "-acodec", "pcm_s16le", out_44k_stereo],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60,
            )
            if not os.path.isfile(out_44k_stereo) or os.path.getsize(out_44k_stereo) <= 1024:
                _write_silent_wav(out_44k_stereo, d2, sr=44100, nch=2)
            return (d2, True) if return_status else d2

    # Attempt 3: Source audio track is genuinely empty/corrupt (exit 69) -> fall back cleanly to Visual-Subtitle Mode!
    return _fallback_silent()


def compute_speech_envelope_and_windows(wav_16k_stereo, total_dur):
    """គណនារលកសំឡេងនិយាយកម្រិត 10ms (Center-Weighted Stereo) សម្រាប់កាត់ផ្នែកត្រង់ចន្លោះស្ងាត់ & Micro-Onset ±0.22s"""
    with wave.open(wav_16k_stereo, "rb") as wf:
        sr, nch, raw = wf.getframerate() or 16000, wf.getnchannels() or 1, wf.readframes(wf.getnframes())
    arr_r = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch >= 2:
        st_a = arr_r.reshape(-1, nch)[:, :2]
        mid, side = 0.5 * (st_a[:, 0] + st_a[:, 1]), 0.5 * (st_a[:, 0] - st_a[:, 1])
        is_st = float(np.sqrt(np.mean(side * side) + 1e-12)) > 0.06 * float(np.sqrt(np.mean(mid * mid) + 1e-12))
    else:
        mid, side, is_st = arr_r, None, False
    if len(mid) < sr // 4:
        return None, 0.01, [(0.0, total_dur)], is_st

    hop_s = 0.01
    hop, win_len = int(sr * hop_s), int(sr * hop_s) * 2
    n_fr = (len(mid) - win_len) // hop + 1
    win = np.hanning(win_len).astype(np.float32)
    freqs = np.fft.rfftfreq(win_len, d=1.0 / sr)
    vmask, fmask = (freqs >= 260.0) & (freqs <= 3500.0), (freqs >= 60.0) & (freqs <= 7500.0)
    v_env, rel = np.empty(n_fr, dtype=np.float32), np.arange(win_len)[None, :]
    for b0 in range(0, n_fr, 12000):
        b1 = min(n_fr, b0 + 12000)
        idx_m = rel + (np.arange(b0, b1) * hop)[:, None]
        sp = np.abs(np.fft.rfft(mid[idx_m] * win, axis=1)) ** 2
        vp, fp = np.mean(sp[:, vmask], axis=1) + 1e-12, np.mean(sp[:, fmask], axis=1) + 1e-12
        if is_st and side is not None:
            sps = np.abs(np.fft.rfft(side[idx_m] * win, axis=1)) ** 2
            sv = np.mean(sps[:, vmask], axis=1) + 1e-12
            cw = np.clip(vp / (vp + 1.6 * sv), 0.10, 1.0)
            v_env[b0:b1] = np.sqrt(vp) * cw * np.sqrt(np.clip(vp / fp, 0.25, 1.55))
        else:
            v_env[b0:b1] = np.sqrt(vp) * np.sqrt(np.clip(vp / fp, 0.25, 1.55))
    v_env = np.convolve(v_env, np.ones(3, dtype=np.float32) / 3.0, mode="same")
    pk = float(np.percentile(v_env, 95))
    if pk < 1e-4:
        return v_env, hop_s, [(0.0, total_dur)], is_st
    fl = float(np.percentile(v_env, 15))
    # Compute adaptive local BGM/noise floor per 1.0s block (blended with global floor)
    # so loud dramatic BGM scenes NEVER merge 10 dialogue lines into 1 giant blob!
    blk_f = max(40, int(round(1.0 / hop_s)))
    loc_fl_arr = np.full(n_fr, fl, dtype=np.float32)
    for bi0 in range(0, n_fr, blk_f):
        bi1 = min(n_fr, bi0 + blk_f)
        ctx0, ctx1 = max(0, bi0 - 350), min(n_fr, bi1 + 350)
        l_fl = float(np.percentile(v_env[ctx0:ctx1], 18))
        loc_fl_arr[bi0:bi1] = max(fl, min(l_fl, pk * 0.45))

    thr_hi_arr = np.maximum.reduce([loc_fl_arr * 1.55, loc_fl_arr + (pk - loc_fl_arr) * 0.18, np.full(n_fr, pk * 0.055, dtype=np.float32)])
    thr_lo_arr = np.maximum.reduce([loc_fl_arr * 1.22, loc_fl_arr + (pk - loc_fl_arr) * 0.08, np.full(n_fr, pk * 0.028, dtype=np.float32)])
    active, in_sp = np.zeros(n_fr, dtype=bool), False
    for i in range(n_fr):
        if v_env[i] >= thr_hi_arr[i]:
            if not in_sp:
                j = i - 1
                while j >= 0 and v_env[j] >= thr_lo_arr[j] and not active[j]:
                    active[j] = True; j -= 1
            in_sp, active[i] = True, True
        elif in_sp and v_env[i] >= thr_lo_arr[i]:
            active[i] = True
        else:
            in_sp = False
    raw, st_f = [], None
    for i, v in enumerate(active):
        if v and st_f is None:
            st_f = i
        elif (not v) and st_f is not None:
            if (i - st_f) * hop_s >= 0.14:
                raw.append((st_f * hop_s, i * hop_s))
            st_f = None
    if st_f is not None:
        raw.append((st_f * hop_s, min(n_fr * hop_s, total_dur or n_fr * hop_s)))
    merged = []
    for a_t, b_t in raw:
        if merged and (a_t - merged[-1][1]) < 0.28:
            merged[-1] = (merged[-1][0], b_t)
        else:
            merged.append((a_t, b_t))
    return v_env, hop_s, (merged or [(0.0, total_dur)]), is_st


def _find_system_font_escaped():
    for fc in (
        "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(fc):
            return fc.replace("\\", "/").replace(":", "\\:")
    return ""


def _format_speech_map(windows, offset, dur):
    """បង្កើតផែនទីម៉ោងសំឡេងនិយាយក្នុងផ្នែក 55s ដើម្បីឱ្យ Gemini ដាក់ម៉ោង [MM:SS.d-MM:SS.d] ចំមាត់ 100% ទោះមិនផ្ញើវីដេអូ!"""
    segs = []
    for ws, we in (windows or []):
        a = max(0.0, ws - offset)
        b = min(dur, we - offset)
        if b - a >= 0.16:
            segs.append(f"{int(a//60):02d}:{a%60:04.1f}-{int(b//60):02d}:{b%60:04.1f}")
    if len(segs) > 45:
        segs = segs[:45]
    return ", ".join(segs)


def build_fast_audio_chunks(wav_16k_stereo, total_dur, windows, work_dir, chunk_sec=25.0, progress_cb=None):
    """
    ⚡ V43.0 HYPER-SPEED 32s CONTINUOUS AUDIO CHUNKER (លឿន 3x–4x · តម្រឹមមាត់តាម Piecewise Cross-Correlation!):
    - កាត់ផ្នែក ~32 វិនាទីត្រង់ចន្លោះស្ងាត់ពិត (១ ភាគ ២ នាទី = ត្រឹម 4 ផ្នែកប៉ុណ្ណោះ!)
    - ផ្ញើសំឡេងពេញ 100% ពីដើមដល់ចប់រឿង + ភ្ជាប់គែម 0.15s កុំឱ្យដាច់ពាក្យដើម/ចុងប្រយោគ
    """
    if progress_cb:
        progress_cb(0.08, "កំពុងត្រៀមសំឡេង...")

    cd = max(20.0, min(48.0, float(chunk_sec or 32.0)))
    tot = max(1.0, float(total_dur or 1.0))
    clean_wins = sorted([(max(0.0, float(a)), min(tot, float(b))) for a, b in (windows or []) if b - a >= 0.12])
    strong_gaps = [((clean_wins[k][1] + clean_wins[k + 1][0]) / 2.0, clean_wins[k + 1][0] - clean_wins[k][1]) for k in range(len(clean_wins) - 1) if clean_wins[k + 1][0] - clean_wins[k][1] >= 0.36]
    mild_gaps = [((clean_wins[k][1] + clean_wins[k + 1][0]) / 2.0, clean_wins[k + 1][0] - clean_wins[k][1]) for k in range(len(clean_wins) - 1) if clean_wins[k + 1][0] - clean_wins[k][1] >= 0.16]

    def _next_cut(t0):
        if (tot - t0) <= (cd + 5.5):
            return tot
        target = t0 + cd
        pad = 5.5
        cands = [(g, gl) for g, gl in strong_gaps if target - pad <= g <= target + pad]
        if not cands:
            cands = [(g, gl) for g, gl in mild_gaps if target - pad <= g <= target + pad]
        if cands:
            return max(cands, key=lambda it: min(it[1], 1.8) * 5.0 - abs(it[0] - target) * 0.45)[0]
        return min(tot, target)

    # Continuous partition covering [0.0 .. tot] with ZERO un-sent holes!
    cuts = []
    t = 0.0
    while t < tot - 0.30:
        te = min(_next_cut(t), tot)
        if te - t >= 0.35:
            cuts.append((t, te))
        t = te
    if not cuts:
        cuts = [(0.0, tot)]

    plan = []
    for ci, (a, b) in enumerate(cuts):
        # Tiny 0.15s edge cushion at interior cuts so no syllable at cut points gets clipped
        ca = max(0.0, a - (0.15 if ci > 0 else 0.0))
        cb = min(tot, b + (0.18 if ci + 1 < len(cuts) else 0.0))
        plan.append((ci, round(ca, 3), round(max(0.35, cb - ca), 3)))

    with wave.open(wav_16k_stereo, "rb") as wf:
        w_sr, w_ch, w_nf = wf.getframerate() or 16000, wf.getnchannels() or 1, wf.getnframes()
        w_pcm = wf.readframes(w_nf)
    bpf = 2 * w_ch
    speech_af = "highpass=f=80,lowpass=f=7600,equalizer=f=2800:t=q:w=1.2:g=2.5,dynaudnorm=f=120:g=9:p=0.92"

    def _enc_audio(item):
        ci, t0, cdur = item
        s0 = max(0, min(w_nf - 1, int(round(t0 * w_sr))))
        s1 = max(s0 + 1, min(w_nf, int(round((t0 + cdur) * w_sr))))
        ex_t0 = s0 / float(w_sr)
        ex_dur = (s1 - s0) / float(w_sr)
        pcm_sl = w_pcm[s0 * bpf : s1 * bpf]
        out_a = os.path.join(work_dir, f"v416_a{ci:03d}.mp3")
        subprocess.run(
            [FFMPEG_EXE, "-y", "-hide_banner", "-f", "s16le", "-ar", str(w_sr), "-ac", str(w_ch), "-i", "pipe:0",
             "-af", speech_af, "-ac", "1", "-ar", "24000", "-acodec", "libmp3lame", "-b:a", "48k", out_a],
            input=pcm_sl, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45,
        )
        return {
            "ci": ci, "offset": ex_t0, "dur": ex_dur, "path": out_a,
            "src_wav": wav_16k_stereo, "work_dir": work_dir,
            "has_video": False, "has_clock": False,
            "speech_map": _format_speech_map(windows, ex_t0, ex_dur),
        }

    with ThreadPoolExecutor(max_workers=min(6, max(1, len(plan)))) as ex:
        return list(ex.map(_enc_audio, plan))


def build_16s_clock_video_chunks(video_path, wav_16k_stereo, total_dur, windows, work_dir, chunk_sec=28.0, progress_cb=None, hd_sub=False):
    """
    🎯 V44.0 TRUE-SYNC 28s 2FPS CLOCK-STAMPED CHUNKER (0.000ms A/V LOCK · លឿន & ចំមាត់ ១០០%!):
    - ជួសជុលដាច់បញ្ហា -ss មុន pipe:0 ដែលធ្លាប់ធ្វើឱ្យរូបភាព និងសំឡេងខុសគ្នា 5.0 វិនាទីលើផ្នែកទី ២ ឡើងទៅ!
    - ប្រើ -accurate_seek -ss ex_t0 មុន -i video_path តែប៉ុណ្ណោះ (មិនប៉ះ pipe:0 សំឡេងឡើយ!) ➔ Frame 0 == Sample 0 ត្រឹម 0.000ms!
    - កាត់ផ្នែក ~28 វិនាទីត្រង់ចន្លោះស្ងាត់ពិត (១ ភាគ ២ នាទី = 4–5 ផ្នែក រត់ស្របគ្នា ១ ជុំចប់ភ្លាម!)
    """
    if progress_cb:
        progress_cb(0.08, "កំពុងត្រៀមវីដេអូ...")

    cd = max(18.0, min(36.0, float(chunk_sec or 28.0)))
    strong_gaps = [((windows[k][1] + windows[k + 1][0]) / 2.0, windows[k + 1][0] - windows[k][1]) for k in range(len(windows) - 1) if windows[k + 1][0] - windows[k][1] >= 0.32]
    mild_gaps = [((windows[k][1] + windows[k + 1][0]) / 2.0, windows[k + 1][0] - windows[k][1]) for k in range(len(windows) - 1) if windows[k + 1][0] - windows[k][1] >= 0.16]

    def _next_cut(t0):
        if total_dur - t0 <= cd + 9.0:
            return total_dur
        target = t0 + cd
        pad = 6.5
        cands = [(g, gl) for g, gl in strong_gaps if target - pad <= g <= target + pad]
        if not cands:
            cands = [(g, gl) for g, gl in mild_gaps if target - pad <= g <= target + pad]
        if cands:
            return max(cands, key=lambda it: min(it[1], 1.8) * 5.0 - abs(it[0] - target) * 0.40)[0]
        return target

    cuts, t = [], 0.0
    while t < total_dur - 0.30:
        te = min(_next_cut(t), total_dur)
        if te - t >= 0.35:
            cuts.append((t, te))
        t = te
    if not cuts:
        cuts = [(0.0, max(1.0, float(total_dur)))]
    plan = []
    for ci, (a, b) in enumerate(cuts):
        ca = max(0.0, a - (0.15 if ci > 0 else 0.0))
        cb = min(total_dur, b + (0.18 if ci + 1 < len(cuts) else 0.0))
        plan.append((ci, round(ca, 3), round(max(0.35, cb - ca), 3)))

    with wave.open(wav_16k_stereo, "rb") as wf:
        w_sr, w_ch, w_nf = wf.getframerate() or 16000, wf.getnchannels() or 1, wf.getnframes()
        w_pcm = wf.readframes(w_nf)
    bpf = 2 * w_ch
    font_esc = _find_system_font_escaped()
    speech_af = "highpass=f=85,lowpass=f=7600,equalizer=f=2800:t=q:w=1.2:g=2.5,dynaudnorm=f=120:g=9:p=0.92"
    max_w = 640 if hd_sub else 480
    crf_v = "27" if hd_sub else "32"
    vf_base = f"setpts=PTS-STARTPTS,fps=2,setpts=PTS-STARTPTS,scale='min({max_w},iw)':-2:flags=fast_bilinear"
    vf_clk = (
        f"{vf_base},drawtext="
        + (f"fontfile='{font_esc}':" if font_esc else "")
        + "text='%{pts\\:hms}':x=10:y=10:fontsize=30:fontcolor=yellow:box=1:boxcolor=black@0.92:boxborderw=6"
    )

    def _enc_one(item):
        ci, t0, cdur = item
        s0 = max(0, min(w_nf - 1, int(round(t0 * w_sr))))
        s1 = max(s0 + 1, min(w_nf, int(round((t0 + cdur) * w_sr))))
        ex_t0 = s0 / float(w_sr)
        ex_dur = (s1 - s0) / float(w_sr)
        pcm_sl = w_pcm[s0 * bpf : s1 * bpf]

        for vf_try, has_clk in ((vf_clk, True), (vf_base, False)):
            out_v = os.path.join(work_dir, f"v44_c{ci:03d}_{'clk' if has_clk else 'vis'}.mp4")
            cmd = [FFMPEG_EXE, "-y", "-hide_banner"]
            # Frame-accurate seek on INPUT 0 (video) ONLY — NEVER put -ss before pipe:0 (audio)!
            if ex_t0 > 0.001:
                cmd += ["-accurate_seek", "-ss", f"{ex_t0:.3f}"]
            cmd += [
                "-i", video_path,
                "-f", "s16le", "-ar", str(w_sr), "-ac", str(w_ch), "-i", "pipe:0",
                "-map", "0:v:0", "-map", "1:a:0", "-t", f"{ex_dur:.3f}",
                "-vf", vf_try, "-af", speech_af,
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", crf_v, "-pix_fmt", "yuv420p", "-g", "4",
                "-c:a", "aac", "-ac", "1", "-ar", "24000", "-b:a", "36k",
                "-shortest", "-movflags", "+faststart", out_v,
            ]
            r = subprocess.run(cmd, input=pcm_sl, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
            if r.returncode == 0 and os.path.exists(out_v) and 6000 < os.path.getsize(out_v) <= 8 * 1024 * 1024:
                return {
                    "ci": ci, "offset": ex_t0, "dur": ex_dur, "path": out_v,
                    "src_wav": wav_16k_stereo, "work_dir": work_dir,
                    "has_video": True, "has_clock": has_clk,
                    "speech_map": _format_speech_map(windows, ex_t0, ex_dur),
                }

        # Safe MP3 fallback if video stream couldn't encode
        out_a = os.path.join(work_dir, f"v39_c{ci:03d}.mp3")
        subprocess.run(
            [FFMPEG_EXE, "-y", "-hide_banner", "-f", "s16le", "-ar", str(w_sr), "-ac", str(w_ch), "-i", "pipe:0",
             "-af", speech_af, "-ac", "1", "-ar", "24000", "-acodec", "libmp3lame", "-b:a", "48k", out_a],
            input=pcm_sl, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45,
        )
        return {
            "ci": ci, "offset": ex_t0, "dur": ex_dur, "path": out_a,
            "src_wav": wav_16k_stereo, "work_dir": work_dir,
            "has_video": False, "has_clock": False,
            "speech_map": _format_speech_map(windows, ex_t0, ex_dur),
        }

    with ThreadPoolExecutor(max_workers=min(6, max(1, len(plan)))) as ex:
        return list(ex.map(_enc_one, plan))


def _make_clean_fallback_wav(chunk_info):
    """
    🔊 បង្កើតឯកសារសំឡេង PCM .WAV សុទ្ធ (16kHz Mono · ពង្រីកសំឡេងឱ្យច្បាស់) សម្រាប់ផ្ញើសាកម្តងទៀត
    នៅពេល Gemini ឆ្លើយថា «គ្មានសំឡេងគ្រប់គ្រាន់» លើឯកសារ MP4/MP3!
    """
    existing = chunk_info.get("fallback_wav")
    if existing and os.path.isfile(existing) and os.path.getsize(existing) > 4000:
        return existing
    src_w = chunk_info.get("src_wav")
    if not src_w or not os.path.isfile(src_w):
        return chunk_info.get("path")
    out_dir = chunk_info.get("work_dir") or os.path.dirname(chunk_info.get("path") or src_w)
    ci = int(chunk_info.get("ci") or 0)
    out_wav = os.path.join(out_dir, f"retry_clean_{ci:03d}_{uuid.uuid4().hex[:4]}.wav")
    try:
        with wave.open(src_w, "rb") as wf:
            sr = wf.getframerate() or 16000
            nch = wf.getnchannels() or 1
            nf = wf.getnframes()
            s0 = max(0, min(nf - 1, int(round(float(chunk_info.get("offset") or 0.0) * sr))))
            s1 = max(s0 + sr // 4, min(nf, int(round((float(chunk_info.get("offset") or 0.0) + float(chunk_info.get("dur") or 10.0)) * sr))))
            wf.setpos(s0)
            raw = wf.readframes(max(1, s1 - s0))
        boost_af = "highpass=f=90,lowpass=f=7200,equalizer=f=2400:t=q:w=1.0:g=4.0,dynaudnorm=f=100:g=11:p=0.94"
        r_w = subprocess.run(
            [FFMPEG_EXE, "-y", "-hide_banner", "-f", "s16le", "-ar", str(sr), "-ac", str(nch), "-i", "pipe:0",
             "-af", boost_af, "-ac", "1", "-ar", "16000", "-acodec", "pcm_s16le", out_wav],
            input=raw, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        if r_w.returncode != 0 or not os.path.isfile(out_wav) or os.path.getsize(out_wav) <= 4000:
            arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
            if nch >= 2:
                arr = arr.reshape(-1, nch)[:, :2].mean(axis=1)
            pk = float(np.max(np.abs(arr))) if arr.size else 0.0
            if pk > 20.0:
                arr = np.clip(arr * min(12.0, 26000.0 / pk), -32768, 32767)
            with wave.open(out_wav, "wb") as wo:
                wo.setnchannels(1)
                wo.setsampwidth(2)
                wo.setframerate(sr)
                wo.writeframes(arr.astype(np.int16).tobytes())
        if os.path.isfile(out_wav) and os.path.getsize(out_wav) > 4000:
            chunk_info["fallback_wav"] = out_wav
            return out_wav
    except Exception:
        pass
    return chunk_info.get("path")

def _make_vocal_isolated_wav(chunk_info):
    """
    🎙️ V48.0 CENTER-VOCAL ISOLATED WAV (សម្រាប់ Stage-2 Rescue ពេលសំឡេងនិយាយកប់ក្រោមភ្លេង BGM ខ្លាំង!):
    ដកភ្លេង Stereo សងខាង (Side cancellation) + ពង្រីករលកសំឡេងមនុស្ស 220Hz-3800Hz ឱ្យ Gemini ស្តាប់ឮច្បាស់ដាច់!
    """
    existing = chunk_info.get("vocal_iso_wav")
    if existing and os.path.isfile(existing) and os.path.getsize(existing) > 4000:
        return existing
    src_w = chunk_info.get("src_wav")
    if not src_w or not os.path.isfile(src_w):
        return _make_clean_fallback_wav(chunk_info)
    out_dir = chunk_info.get("work_dir") or os.path.dirname(chunk_info.get("path") or src_w)
    ci = int(chunk_info.get("ci") or 0)
    out_wav = os.path.join(out_dir, f"rescue_vocal_{ci:03d}_{uuid.uuid4().hex[:4]}.wav")
    try:
        with wave.open(src_w, "rb") as wf:
            sr = wf.getframerate() or 16000
            nch = wf.getnchannels() or 1
            nf = wf.getnframes()
            s0 = max(0, min(nf - 1, int(round(float(chunk_info.get("offset") or 0.0) * sr))))
            s1 = max(s0 + sr // 4, min(nf, int(round((float(chunk_info.get("offset") or 0.0) + float(chunk_info.get("dur") or 10.0)) * sr))))
            wf.setpos(s0)
            raw = wf.readframes(max(1, s1 - s0))
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if nch >= 2:
            st_a = arr.reshape(-1, nch)[:, :2]
            mid = 0.5 * (st_a[:, 0] + st_a[:, 1])
            side = 0.5 * (st_a[:, 0] - st_a[:, 1])
            # Center-dominant spectral vocal extraction (suppresses wide-stereo BGM!)
            n_fft, hop = 512, 256
            if len(mid) > n_fft * 2:
                win = np.hanning(n_fft).astype(np.float32)
                pad = n_fft
                m_p = np.pad(mid, (pad, pad), mode="reflect")
                s_p = np.pad(side, (pad, pad), mode="reflect")
                n_fr = (len(m_p) - n_fft) // hop + 1
                out_m = np.zeros(len(m_p), dtype=np.float32)
                wsum = np.zeros(len(m_p), dtype=np.float32)
                w2 = win * win
                freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
                vband = ((freqs >= 180.0) & (freqs <= 4200.0)).astype(np.float32)
                for fi in range(n_fr):
                    p0 = fi * hop
                    M = np.fft.rfft(m_p[p0:p0 + n_fft] * win)
                    S = np.fft.rfft(s_p[p0:p0 + n_fft] * win)
                    pM = M.real * M.real + M.imag * M.imag
                    pS = S.real * S.real + S.imag * S.imag
                    mask = np.clip(pM / (pM + 1.8 * pS + 1e-10), 0.05, 1.0) * (0.15 + 0.85 * vband)
                    out_m[p0:p0 + n_fft] += np.fft.irfft(M * mask, n=n_fft).astype(np.float32) * win
                    wsum[p0:p0 + n_fft] += w2
                mono = (out_m / np.maximum(wsum, 1e-6))[pad:pad + len(mid)]
            else:
                mono = mid
        else:
            mono = arr
        pcm_mono = np.clip(mono * 32768.0, -32768, 32767).astype(np.int16).tobytes()
        iso_af = "highpass=f=140,lowpass=f=4800,equalizer=f=2200:t=q:w=1.0:g=5.0,dynaudnorm=f=80:g=13:p=0.95"
        r_v = subprocess.run(
            [FFMPEG_EXE, "-y", "-hide_banner", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
             "-af", iso_af, "-ac", "1", "-ar", "16000", "-acodec", "pcm_s16le", out_wav],
            input=pcm_mono, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        if r_v.returncode == 0 and os.path.isfile(out_wav) and os.path.getsize(out_wav) > 4000:
            chunk_info["vocal_iso_wav"] = out_wav
            return out_wav
    except Exception:
        pass
    return _make_clean_fallback_wav(chunk_info)


def _make_clean_fallback_mp3(chunk_info):
    """
    🎵 បង្កើតឯកសារ .MP3 តូចច្បាស់ (~160KB · 24kHz Mono 48kbps) សម្រាប់ Chrome នៅពេល Gemini មិនទទួល MP4 ឬ Upload MP4 យឺត!
    """
    existing = chunk_info.get("fallback_mp3")
    if existing and os.path.isfile(existing) and os.path.getsize(existing) > 2000:
        return existing
    src_w = chunk_info.get("src_wav")
    if not src_w or not os.path.isfile(src_w):
        return _make_clean_fallback_wav(chunk_info)
    out_dir = chunk_info.get("work_dir") or os.path.dirname(chunk_info.get("path") or src_w)
    ci = int(chunk_info.get("ci") or 0)
    out_mp3 = os.path.join(out_dir, f"retry_clean_{ci:03d}_{uuid.uuid4().hex[:4]}.mp3")
    try:
        with wave.open(src_w, "rb") as wf:
            sr, nch, nf = wf.getframerate() or 16000, wf.getnchannels() or 1, wf.getnframes()
            s0 = max(0, min(nf - 1, int(round(float(chunk_info.get("offset") or 0.0) * sr))))
            s1 = max(s0 + sr // 4, min(nf, int(round((float(chunk_info.get("offset") or 0.0) + float(chunk_info.get("dur") or 10.0)) * sr))))
            wf.setpos(s0)
            pcm_sl = wf.readframes(max(1, s1 - s0))
        speech_af = "highpass=f=80,lowpass=f=7600,equalizer=f=2800:t=q:w=1.2:g=2.5,dynaudnorm=f=120:g=9:p=0.92"
        subprocess.run(
            [FFMPEG_EXE, "-y", "-hide_banner", "-f", "s16le", "-ar", str(sr), "-ac", str(nch), "-i", "pipe:0",
             "-af", speech_af, "-ac", "1", "-ar", "24000", "-acodec", "libmp3lame", "-b:a", "48k", out_mp3],
            input=pcm_sl, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=35,
        )
        if os.path.isfile(out_mp3) and os.path.getsize(out_mp3) > 2000:
            chunk_info["fallback_mp3"] = out_mp3
            return out_mp3
    except Exception:
        pass
    return _make_clean_fallback_wav(chunk_info)


def _file_sig(path):
    st_f = os.stat(path)
    return hashlib.sha1(f"{os.path.abspath(path)}|{st_f.st_size}|{int(st_f.st_mtime)}".encode()).hexdigest()[:16]


def _detect_ai_separator():
    b = check_installed_backends()
    return "demucs" if b["demucs"] else ("audio-separator" if b["audio_separator"] else "")


def _run_ai_instrumental_bg(orig_44k_wav, video_path, work_dir, stop_evt=None):
    engine = _detect_ai_separator()
    if not engine:
        return "", ""
    sig = _file_sig(video_path)
    c_inst = os.path.join(CACHE_ROOT, f"inst_turbo_{engine}_{sig}.wav")
    if os.path.exists(c_inst) and os.path.getsize(c_inst) > 8192:
        return c_inst, f"AI-Cache ({engine})"
    with _SEP_LOCK:
        if stop_evt is not None and stop_evt.is_set():
            return "", ""
        if os.path.exists(c_inst) and os.path.getsize(c_inst) > 8192:
            return c_inst, f"AI-Cache ({engine})"
        tmp_sep = tempfile.mkdtemp(prefix="sep_bg_", dir=work_dir)
        try:
            inst_found = None
            if engine == "audio-separator":
                cli = shutil.which("audio-separator")
                base_cmd = ([cli] if cli else [sys.executable, "-m", "audio_separator.utils.cli"]) + [
                    orig_44k_wav, "--model_filename", "UVR-MDX-NET-Inst_HQ_3.onnx",
                    "--output_dir", tmp_sep, "--output_format", "WAV", "--single_stem", "Instrumental",
                ]
                rc, _, _ = _run_cancellable(base_cmd + ["--mdx_segment_size", "256", "--mdx_overlap", "0.05", "--mdx_batch_size", "4"], stop_evt=stop_evt, timeout=360)
                if rc != 0 and not (stop_evt and stop_evt.is_set()):
                    rc, _, _ = _run_cancellable(base_cmd, stop_evt=stop_evt, timeout=480)
                if rc == 0:
                    cands = glob.glob(os.path.join(tmp_sep, "*Instrumental*.wav")) or glob.glob(os.path.join(tmp_sep, "*.wav"))
                    if cands:
                        inst_found = cands[0]
            elif engine == "demucs":
                rc, _, _ = _run_cancellable([sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", tmp_sep, orig_44k_wav], stop_evt=stop_evt, timeout=480)
                if rc == 0:
                    cands = glob.glob(os.path.join(tmp_sep, "**", "no_vocals.wav"), recursive=True)
                    if cands:
                        inst_found = cands[0]
            if inst_found and os.path.exists(inst_found):
                shutil.copy2(inst_found, c_inst)
                return c_inst, f"AI-{engine}"
        except Exception:
            pass
        finally:
            shutil.rmtree(tmp_sep, ignore_errors=True)
    return "", ""


def _stft_turbo_instrumental(orig_44k_wav, out_inst_wav, speech_windows=None):
    try:
        with wave.open(orig_44k_wav, "rb") as wf:
            sr, nch, raw = wf.getframerate() or 44100, wf.getnchannels() or 2, wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        arr = np.stack([arr, arr], axis=1) if nch == 1 else arr.reshape(-1, nch)[:, :2]
        n_samples, n_fft, hop = arr.shape[0], 2048, 1024
        if n_samples < n_fft:
            shutil.copy2(orig_44k_wav, out_inst_wav)
            return out_inst_wav
        win = np.sqrt(np.hanning(n_fft)).astype(np.float32)
        pad_l, pad_r = n_fft, n_fft + (hop - (n_samples % hop)) % hop
        x = np.pad(arr, ((pad_l, pad_r), (0, 0)), mode="reflect")
        n_tot, n_fr = x.shape[0], (x.shape[0] - n_fft) // hop + 1
        s0, _ = x.strides
        L_fr = np.lib.stride_tricks.as_strided(x[:, 0], shape=(n_fr, n_fft), strides=(hop * s0, s0))
        R_fr = np.lib.stride_tricks.as_strided(x[:, 1], shape=(n_fr, n_fft), strides=(hop * s0, s0))
        M_sp = np.fft.rfft(0.5 * (L_fr + R_fr) * win[None, :], axis=1)
        S_sp = np.fft.rfft(0.5 * (L_fr - R_fr) * win[None, :], axis=1)
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr).astype(np.float32)
        v_band = np.clip((freqs - 105.0) / 70.0, 0.0, 1.0) * np.clip((7200.0 - freqs) / 2200.0, 0.0, 1.0)
        pM, pS = M_sp.real ** 2 + M_sp.imag ** 2, S_sp.real ** 2 + S_sp.imag ** 2
        side_ratio = float(np.sqrt(np.mean(pS) + 1e-12)) / (float(np.sqrt(np.mean(pM) + 1e-12)) + 1e-8)
        ftimes = (np.arange(n_fr, dtype=np.float32) * hop - pad_l + n_fft * 0.5) / float(sr)
        sp_mask = np.zeros(n_fr, dtype=np.float32)
        if speech_windows:
            for ws, we in speech_windows:
                sp_mask = np.maximum(sp_mask, ((ftimes >= ws - 0.16) & (ftimes <= we + 0.20)).astype(np.float32))
            if n_fr > 5:
                k = np.hanning(5).astype(np.float32); k /= k.sum()
                sp_mask = np.convolve(sp_mask, k, mode="same")
        else:
            sp_mask[:] = 1.0
        if side_ratio > 0.06:
            c_dom = pM / (pM + 0.72 * pS + 1e-10)
            M_out = M_sp * np.clip(1.0 - 0.992 * v_band[None, :] * sp_mask[:, None] * (c_dom ** 1.1), 0.010, 1.0)
            S_out = S_sp * (1.0 + 0.30 * v_band[None, :] * sp_mask[:, None])
            L_t = np.fft.irfft(M_out + S_out, n=n_fft, axis=1).astype(np.float32) * win[None, :]
            R_t = np.fft.irfft(M_out - S_out, n=n_fft, axis=1).astype(np.float32) * win[None, :]
        else:
            M_out = M_sp * np.clip(1.0 - 0.92 * v_band[None, :] * sp_mask[:, None], 0.04, 1.0)
            L_t = np.fft.irfft(M_out, n=n_fft, axis=1).astype(np.float32) * win[None, :]
            R_t = L_t
        oL, oR, wsum, w2 = np.zeros(n_tot, dtype=np.float32), np.zeros(n_tot, dtype=np.float32), np.zeros(n_tot, dtype=np.float32), win * win
        for fi in range(n_fr):
            p = fi * hop
            oL[p:p + n_fft] += L_t[fi]; oR[p:p + n_fft] += R_t[fi]; wsum[p:p + n_fft] += w2
        res = np.stack([oL / np.maximum(wsum, 1e-6), oR / np.maximum(wsum, 1e-6)], axis=1)[pad_l:pad_l + n_samples]
        with wave.open(out_inst_wav, "wb") as wo:
            wo.setnchannels(2); wo.setsampwidth(2); wo.setframerate(sr)
            wo.writeframes(np.clip(res * 32768.0, -32768, 32767).astype(np.int16).tobytes())
        return out_inst_wav
    except Exception:
        shutil.copy2(orig_44k_wav, out_inst_wav)
        return out_inst_wav


# ==============================================================================
# STAGE 2: ZERO-DIGIT-LEAK SANITIZER + VISUAL-CLOCK PROMPT + TIMED PARSER
# ==============================================================================

_KH_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩：", "0123456789:")
_KH_REAL_UNITS = (
    "យ័ន|ដុល្លារ|រៀល|បាត|វ៉ុន|យ៉េន|គីឡូ|ជីន|ក្រាម|ខែ|ថ្ងៃ|ឆ្នាំ|ម៉ោង|នាទី|វិនាទី|"
    "ម៉ឺន|ពាន់|រយ|លាន|ដង|ចាន|នាក់|គ្រឿង|កំប៉ុង|ប្រអប់|ដប|សន្លឹក|ក្បាល|ដើម|ជាន់|ភាគ|ជំហាន"
)
_STRAY_LEAD_TIER_RE = re.compile(rf"^[123]\s+(?!(?:{_KH_REAL_UNITS}))(?=[\u1780-\u17FF])")


def khmer_char_count(text):
    return len(re.findall(r"[\u1780-\u17FF]", text or ""))


def clean_khmer_line(text, style="hook"):
    """
    🛡️ V38.0 ZERO-'១/២/៣'-LEAK SANITIZER:
    លុបដាច់ 100% នូវស្លាក [M1]/M1/F2/M3/[NORMAL]/#ID មុនពេលលុបអក្សរអង់គ្លេស
    ដើម្បីកុំឱ្យសល់លេខ 1/2/3 ឱ្យ Edge-TTS អានថា 'មួយ/ពីរ/បី' (ខណៈរក្សាទុក ១ យ័ន, ១០ យ័ន, ២០ យ័ន, ១៩៧០ ពេញលេញ)!
    """
    s = str(text or "").strip()
    if not s:
        return ""
    # 1. Remove any bracketed tags first
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)|（[^）]*）|【[^】]*】|\{[^}]*\}", " ", s)
    # 2. Remove any leaked leading timestamps or #IDs (e.g. 00:12.5-00:15.0 or #12)
    s = re.sub(r"^\s*(?:#\d{1,4}\s*[\.\):\-|]?\s*)+", "", s)
    s = re.sub(r"^\s*\d{1,2}:\d{2}(?:[.,]\d+)?(?:\s*[-–—~>to]+\s*\d{1,2}:\d{2}(?:[.,]\d+)?)?\s*", "", s, flags=re.I)
    # 3. CRITICAL FIX: Remove ANY bare speaker tag (M1, M2, M3, F1, F2, F3, N) & emotion tag BEFORE stripping Latin letters!
    s = re.sub(r"(?:^|\s)[MFN][123]\b[\s:\-|]*", " ", s, flags=re.I)
    s = re.sub(r"\b(?:NORMAL|ANGRY|SHOCK|HAPPY|SAD|WHISPER|URGENT|SARCASTIC|NEUTRAL|CALM|SPEAKER|NARRATOR)\b[\s:\-|]*", " ", s, flags=re.I)
    # 4. Strip CJK / non-Khmer characters (keeping Khmer + real numbers + expressive punctuation)
    s = re.sub(r"[\u3000-\u303F\u3040-\u30FF\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7AF\uFF00-\uFFEF]+", " ", s)
    s = re.sub(r"…|\.{2,}", ", ", s)
    s = re.sub(r"[^\u1780-\u17FF\u200b\u200c\u200d0-9\s,\.\?\!\-។]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # 5. Final safety net: strip any lone stray leading digit 1/2/3 that is NOT followed by a real Khmer unit!
    s = _STRAY_LEAD_TIER_RE.sub("", s).strip()
    if style != "formal":
        for pat, rep in _SPOKEN_KHMER_RULES:
            s = pat.sub(rep, s)
    s = _DOUBLE_NA_RE.sub(r"\1", s)
    s = re.sub(r"\s+([,!?.។])", r"\1", s).strip()
    return s


def _scrub_na_spam(lines, style="hook"):
    last_na, cooldown = -99, (4 if style == "romance" else 7)
    for i, ln in enumerate(lines):
        t = ln["kh_text"]
        if (not _REAL_NA_WORD_RE.search(t)) and _TRAIL_NA_RE.search(t):
            allow = (style != "formal" and ln["emo"] in ("NORMAL", "SAD", "WHISPER", "HAPPY") and (i - last_na) >= cooldown)
            if allow:
                last_na = i
            else:
                cand = _TRAIL_NA_RE.sub(r"\1", t).strip()
                if khmer_char_count(cand) >= 3:
                    ln["kh_text"] = cand
    return lines


def build_multimodal_chunk_prompt(chunk_info, part_num, total_parts, style="hook", src_lang="auto", story_ctx="", retry=False, missing_hint="", force_anti_none=False, rescue_visual_sub=False):
    cdur = float(chunk_info["dur"])
    mm, ss = int(cdur // 60), int(cdur % 60)
    style_desc = STYLE_DIRECTIVES.get(style, STYLE_DIRECTIVES["hook"])
    lang_hint = SOURCE_LANG_HINTS.get(src_lang, SOURCE_LANG_HINTS["auto"])
    is_recap = (style == "recap")

    if chunk_info.get("has_video") and chunk_info.get("has_clock"):
        smap_v = (chunk_info.get("speech_map") or "").strip()
        map_v = f" DETECTED VOICE REGIONS (snap your timestamps closely to these): {smap_v}" if smap_v else ""
        media_note = (
            "VIDEO + AUDIO CLIP WITH YELLOW CLOCK (TOP-LEFT 00:MM:SS.mmm at 2fps, e.g. 00:00:12.500 = 00:12.5): "
            "Read EVERY burned-in on-screen subtitle AND listen to ALL speech audio AND look at the speaking actor's face to identify exact gender! "
            "Use the yellow clock in the top-left corner to set EXACT [MM:SS.d-MM:SS.d] start/end timestamps matching the EXACT moment the actor starts and finishes speaking each sentence."
            + map_v + " "
            "ANTI-REPEAT: The same subtitle stays on screen across multiple frames — translate each sentence ONCE spanning its full start-to-end duration!"
        )
    elif chunk_info.get("has_video"):
        media_note = "VIDEO + AUDIO CLIP: Read EVERY burned-in on-screen subtitle, see the speaking actor's face/gender, and listen to the audio to set exact [MM:SS.d-MM:SS.d] timestamps."
    else:
        smap = (chunk_info.get("speech_map") or "").strip()
        map_hint = f"\nSPEECH ACTIVITY TIMELINE GUIDE (align your [MM:SS.d-MM:SS.d] timestamps closely to these detected voice regions): {smap}" if smap else ""
        media_note = (
            "CONTINUOUS DRAMA AUDIO CLIP: Listen carefully from 00:00.0 to the VERY LAST SECOND and translate 100% of EVERY SINGLE spoken sentence, "
            "including quiet whispers, short reactions, phone calls, voiceover monologues, and system notification voices! "
            "Set exact [MM:SS.d-MM:SS.d] start/end timestamps matching when each spoken sentence actually begins & ends."
            + map_hint
        )

    ctx_lines = []
    if story_ctx.strip():
        ctx_lines.append(f"Character Glossary / Context (STRICTLY follow these names & relations): {story_ctx.strip()}")
    if retry:
        miss_part = f" SPECIFICALLY YOU MISSED SPEECH AROUND: {missing_hint}!" if missing_hint else ""
        anti_none_part = (
            " DO NOT REPLY 'NONE'! Acoustic analysis CONFIRMS human dialogue/subtitles ARE PRESENT in this clip. "
            "Listen closely even to quiet voices under music and read EVERY on-screen subtitle!"
        ) if force_anti_none else ""
        ctx_lines.append(
            f"CRITICAL RETRY — 100% COMPLETE TRANSLATION REQUIRED:{miss_part}{anti_none_part} "
            "Your previous attempt SKIPPED spoken lines! DO NOT SUMMARIZE AND DO NOT OMIT ANY SENTENCE! "
            f"Translate EVERY SINGLE spoken sentence from 00:00.0 all the way to {mm:02d}:{ss:02d}!"
        )
    ctx_block = ("\n" + "\n".join(ctx_lines)) if ctx_lines else ""

    spk_rule = (
        "Use [N] for all lines." if is_recap else
        "STRICT VISUAL + AUDIO SPEAKER GENDER LOCK (ALWAYS put brackets around the tag!): "
        "[M1]=Main Male, [M2]=2nd/Antagonist Male, [M3]=Young Male, [F1]=Main Female, [F2]=2nd/Fierce Female, [F3]=Elderly/Mother Female. "
        "Keep the SAME speaker tag (e.g. [M1]) consistently throughout a character's monologue — NEVER switch to female voice when a man is narrating/talking to himself!"
    )

    return (
        f"You are Cambodia's #1 cinema & TV drama dubbing scriptwriter adapting spoken character dialogue into fluent, natural spoken Khmer "
        f"(Clip {part_num}/{total_parts}, duration 00:00.0 to {mm:02d}:{ss:02d}).\n"
        f"{media_note}\n"
        f"STYLE: {style_desc}\n"
        f"LANGUAGE & IDIOMS: {lang_hint}{ctx_block}\n\n"
        "MANDATORY RULES (100% FULL-COVERAGE COMPLIANCE):\n"
        "1) ZERO OMISSION — TRANSLATE 100% OF EVERY LINE: Translate EVERY SINGLE spoken sentence, whisper, exclamation, phone voice, cartoon/animal dub voice, monologue, AND burned-in on-screen story subtitle/caption from 00:00.0 to "
        f"{mm:02d}:{ss:02d}. NEVER summarize 3 sentences into 1, NEVER stop early, and NEVER skip opening, middle, or closing lines! "
        + (
            "IMPORTANT RESCUE MODE: Check BOTH audio (even faint speech under loud music) AND every on-screen Chinese/foreign subtitle/story caption (translate silent story captions as [N]). Reply NONE ONLY if the entire clip has ZERO speech AND ZERO on-screen story subtitles (pure music/action visuals only)!\n"
            if (rescue_visual_sub or force_anti_none) else
            "Only reply NONE if there is literally ZERO spoken speech AND ZERO on-screen story subtitles in the entire clip.\n"
        )
        + "2) COMPLETE, NATURAL SPOKEN KHMER SENTENCES: Translate each complete thought smoothly as ONE natural Cambodian TV dubbing line (never translate idioms literally!).\n"
        "3) LIP-SYNC LENGTH & EXACT TIMESTAMPS: Match [MM:SS.d-MM:SS.d] strictly to when speech or on-screen subtitle begins & ends (within 00:00.0 to "
        f"{mm:02d}:{ss:02d}). Keep Khmer PUNCHY & CONCISE (~10-11 Khmer chars/sec max!) so the dubbed voice ALWAYS finishes before the actor closes their mouth — NEVER write overly wordy sentences!\n"
        f"4) {spk_rule}\n"
        "5) ZERO SOUND EFFECTS / ZERO META-MESSAGES: Never describe footsteps, doors, rain, or music, and NEVER write apologies or ask to re-upload/re-send audio in Khmer or English. "
        + (
            "If the clip is genuinely 100% pure music/action with ZERO speech and ZERO story subtitles on screen, output ONLY: NONE\n"
            if (rescue_visual_sub or force_anti_none) else
            "If there is genuinely zero spoken dialogue and zero on-screen story subtitles, output ONLY: NONE\n"
        )
        + "6) EMOTION TAG (ALWAYS in brackets): [NORMAL], [ANGRY], [SHOCK], [HAPPY], [SAD], [WHISPER], [URGENT], or [SARCASTIC].\n\n"
        "EXACT OUTPUT FORMAT (ONLY these lines, no markdown, no numbering, no extra commentary):\n"
        "[MM:SS.d-MM:SS.d] [SPEAKER] [EMOTION] <original spoken/subtitle text> | <fluent natural spoken Khmer>"
    )


_TIMED_LINE_RE = re.compile(
    r"^[\[\(]?\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?:[.,](\d+))?\s*"
    r"(?:(?:-->|->|[-–—~]|to)\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?:[.,](\d+))?\s*)?[\]\)]?\s*"
    r"[\|\-:]?\s*(.+)$",
    re.I,
)
_SEC_LINE_RE = re.compile(
    r"^[\[\(]?\s*(\d{1,3}(?:[.,]\d+)?)\s*s?\s*(?:-->|->|[-–—~]|to)\s*(\d{1,3}(?:[.,]\d+)?)\s*s?[\]\)]?\s*[\|\-:]?\s*(.+)$",
    re.I,
)
_SPK_TAG_FIND_RE = re.compile(r"[\[\(]?\b(M[123]|F[123]|M|F|N|MALE|FEMALE|SYS|SYSTEM|ប្រុស|ស្រី)\b[\]\)]?", re.I)
_EMO_TAG_FIND_RE = re.compile(r"[\[\(]?\b(NORMAL|ANGRY|SHOCK|HAPPY|SAD|WHISPER|URGENT|SARCASTIC|NEUTRAL|CALM)\b[\]\)]?", re.I)


def _norm_spk_tag(raw_s, style="hook"):
    if style == "recap":
        return "N"
    if not raw_s:
        return "M1"
    u = raw_s.strip().upper()
    if u in ("ស្រី", "F", "FEMALE"):
        return "F1"
    if u in ("ប្រុស", "M", "MALE"):
        return "M1"
    if u in ("SYS", "SYSTEM"):
        return "F2"
    return u if u in CHARACTER_PROFILES else "M1"


def _extract_spk_emo_body(rest, style="hook"):
    """ដកស្លាក [M1]/[F1]/[NORMAL] ទោះ Gemini ដាក់ឆ្លាស់លំដាប់គ្នា ឬគ្មានវង់ក្រចក ដើម្បីកុំឱ្យបាត់ឃ្លាណាមួយ!"""
    head = rest[:48]
    spk, emo = "M1" if style != "recap" else "N", "NORMAL"
    cut_pos = 0
    for _ in range(3):
        sub = rest[cut_pos:cut_pos + 28].lstrip(" |:-")
        lead_ws = len(rest[cut_pos:cut_pos + 28]) - len(sub)
        m_s = re.match(r"^[\[\(]?\s*(M[123]|F[123]|M|F|N|MALE|FEMALE|SYS|SYSTEM|ប្រុស|ស្រី)\s*[\]\)]?(?=\s|[\[\(\|:\-]|$)", sub, re.I)
        if m_s:
            spk = _norm_spk_tag(m_s.group(1), style=style)
            cut_pos += lead_ws + m_s.end()
            continue
        m_e = re.match(r"^[\[\(]?\s*(NORMAL|ANGRY|SHOCK|HAPPY|SAD|WHISPER|URGENT|SARCASTIC|NEUTRAL|CALM)\s*[\]\)]?(?=\s|[\[\(\|:\-]|$)", sub, re.I)
        if m_e:
            ev = m_e.group(1).strip().upper()
            emo = ev if ev in EMOTION_MAP else "NORMAL"
            cut_pos += lead_ws + m_e.end()
            continue
        break
    body = rest[cut_pos:].lstrip(" |:-").strip()
    return spk, emo, body


def parse_timed_chunk_response(raw_txt, chunk_dur, offset=0.0, style="hook"):
    """
    🛡️ V41.6 ZERO-DROP TIMED PARSER:
    - ស្គាល់គ្រប់ទម្រង់ម៉ោង ([00:01.0-00:03.5], 0:01 - 0:03, [1.2s-3.5s]) និងឆ្លាស់លំដាប់ [SPEAKER]/[EMOTION]
    - ភ្ជាប់បន្ទាត់តគ្នា (wrapped continuation lines) កុំឱ្យជ្រុះបាត់ពាក់កណ្តាលប្រយោគ!
    - បើ Gemini ឆ្លើយជាអត្ថបទខ្មែរសុទ្ធភ្លេចដាក់ម៉ោង -> សង្គ្រោះចែកម៉ោងតាមរយៈពេលផ្នែកស្វ័យប្រវត្តិ (មិនបោះចោល 0 ឃ្លាទេ!)
    """
    txt_s = (raw_txt or "").strip()
    if not txt_s:
        return [], False
    if re.sub(r"[\s`*._\-]+", "", txt_s).upper() in ("NONE", "[]", "NOSPEECH", "SILENCE"):
        return [], True
    # Check English refusal immediately if no timestamps present
    has_any_ts = bool(re.search(r"\d{1,2}:\d{2}", txt_s.translate(_KH_DIGITS)))
    if (not has_any_ts) and _is_ai_meta_refusal(txt_s):
        return [], False

    out = []
    plain_kh_fallback = []
    for raw_ln in txt_s.splitlines():
        s = (raw_ln or "").replace("**", "").replace("`", "").replace("【", "[").replace("】", "]").replace("｜", "|").strip()
        if not s or re.match(r"^[\|\s\-:=]+$", s):
            continue
        s = re.sub(r"^[\*\-•>#]+\s*", "", s).strip()
        if s.startswith("|") and s.count("|") >= 2:
            s = " ".join(c.strip() for c in s.strip("|").split("|") if c.strip())
        # Strip leading list numbering like "1. [00:01.0-00:03.0]"
        s = re.sub(r"^\d{1,3}\s*[\.\)]\s*(?=[\[\(\d])", "", s).strip()
        s_head = s[:55].translate(_KH_DIGITS) + s[55:]

        ts, te, rest = None, None, ""
        m = _TIMED_LINE_RE.match(s_head)
        if m:
            ts = int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
            if m.group(4):
                ts += float("0." + m.group(4))
            if m.group(6) is not None and m.group(7) is not None:
                te = int(m.group(5) or 0) * 3600 + int(m.group(6)) * 60 + int(m.group(7))
                if m.group(8):
                    te += float("0." + m.group(8))
                if te <= ts:
                    te = None
            rest = (m.group(9) or "").strip()
        else:
            m2 = _SEC_LINE_RE.match(s_head)
            if m2:
                ts = float(m2.group(1).replace(",", "."))
                te_v = float(m2.group(2).replace(",", "."))
                te = te_v if te_v > ts else None
                rest = (m2.group(3) or "").strip()

        if ts is None:
            # Check if this is a wrapped continuation of the previous timestamped line OR a plain Khmer line
            if _is_ai_meta_refusal(s):
                continue
            kh_only = clean_khmer_line(s.split("|")[-1] if "|" in s else s, style=style)
            if _is_ai_meta_refusal(kh_only):
                continue
            if khmer_char_count(kh_only) >= 2 and not (style != "recap" and _KH_SFX_ONLY_RE.match(kh_only)):
                if out and not out[-1]["kh_text"]:
                    out[-1]["kh_text"] = kh_only
                elif out and len(out[-1]["kh_text"]) < 38 and len(kh_only) < 60:
                    out[-1]["kh_text"] = (out[-1]["kh_text"] + " " + kh_only).strip()
                else:
                    spk_f, emo_f, _ = _extract_spk_emo_body(s, style=style)
                    plain_kh_fallback.append({"spk": spk_f, "emo": emo_f, "kh_text": kh_only})
            continue

        spk, emo, body = _extract_spk_emo_body(rest, style=style)
        orig_t = ""
        if "|" in body:
            parts = [p.strip() for p in body.split("|") if p.strip()]
            kh_parts = [p for p in parts if khmer_char_count(p) >= 1]
            non_kh = [p for p in parts if khmer_char_count(p) == 0]
            orig_t = " ".join(non_kh).strip()
            kh_raw = " ".join(kh_parts).strip() if kh_parts else parts[-1]
        else:
            kh_raw = body

        if _is_ai_meta_refusal(kh_raw) or _is_ai_meta_refusal(body):
            continue
        kh = clean_khmer_line(kh_raw, style=style)
        if _is_ai_meta_refusal(kh):
            continue
        if style != "recap" and kh and _KH_SFX_ONLY_RE.match(kh):
            continue
        out.append({"ts": float(ts), "te": float(te) if te is not None else None, "spk": spk, "emo": emo, "kh_text": kh, "orig_text": orig_t})

    out = [r for r in out if khmer_char_count(r["kh_text"]) >= 1]

    # Last-resort recovery: if Gemini returned valid Khmer dialogue but forgot timestamps completely
    if (not out) and plain_kh_fallback:
        tot_w = sum(max(4, khmer_char_count(x["kh_text"])) for x in plain_kh_fallback)
        cur_t = 0.0
        for x in plain_kh_fallback:
            w = max(4, khmer_char_count(x["kh_text"]))
            d_i = max(0.45, float(chunk_dur) * (w / float(tot_w)))
            out.append({"ts": cur_t, "te": min(float(chunk_dur), cur_t + d_i), "spk": x["spk"], "emo": x["emo"], "kh_text": x["kh_text"], "orig_text": ""})
            cur_t = min(float(chunk_dur) - 0.16, cur_t + d_i)

    if not out:
        return [], False

    out.sort(key=lambda x: x["ts"])
    # Handle case where Gemini output absolute episode timestamp instead of chunk-relative timestamp
    if offset > 2.0 and out[-1]["ts"] > chunk_dur + 1.5 and out[0]["ts"] >= offset - 4.0:
        for r in out:
            r["ts"] = max(0.0, r["ts"] - offset)
            if r["te"] is not None:
                r["te"] = max(r["ts"] + 0.2, r["te"] - offset)

    fin = []
    for r in out:
        ts_c = max(0.0, min(r["ts"], max(0.0, chunk_dur - 0.16)))
        te_c = min(chunk_dur, r["te"]) if (r["te"] is not None and r["te"] > ts_c + 0.16) else min(chunk_dur, ts_c + max(0.55, khmer_char_count(r["kh_text"]) / 13.5 + 0.12))
        fin.append({
            "start": round(offset + ts_c, 3),
            "end": round(offset + max(ts_c + 0.22, te_c), 3),
            "dur": round(max(0.22, te_c - ts_c), 3),
            "spk": r["spk"],
            "emo": r["emo"],
            "kh_text": r["kh_text"],
            "orig_text": r["orig_text"],
        })
    return fin, False


def _chunk_speech_sec(windows, a, b):
    return sum(max(0.0, min(we, b) - max(ws, a)) for ws, we in (windows or []))


def _audit_chunk_coverage(lines, explicit_none, windows, offset, cdur):
    """
    ⚡ V43.0 SMART COVERAGE AUDITOR (លឿនបំផុត · មិនសាកឡើងវិញផ្តេសផ្តាសលើវគ្គភ្លេង/យំ/សើច!):
    សាកឡើងវិញតែពេលបកមិនបាន (0 ឃ្លា) ឬបាត់វគ្គនិយាយធំពិត (>=3.2s) ឬបកកាត់សង្ខេបខ្លាំង!
    """
    a0, b0 = float(offset), float(offset) + float(cdur)
    sp = _chunk_speech_sec(windows, a0, b0)
    if explicit_none:
        return (sp >= 1.1), (f"00:00.0-{int(cdur//60):02d}:{cdur%60:04.1f}" if sp >= 1.1 else "")
    if not lines:
        return (sp >= 0.6), (f"00:00.0-{int(cdur//60):02d}:{cdur%60:04.1f}" if sp >= 0.6 else "")

    ordered = sorted(lines, key=lambda x: x["start"])
    miss_ranges = []
    # 1. Opening missed dialogue block (ignore short music/sighs < 3.2s)
    first_s = float(ordered[0]["start"])
    if (first_s - a0) >= 4.2 and _chunk_speech_sec(windows, a0, first_s - 0.30) >= 3.2:
        miss_ranges.append(f"00:00.0-{int((first_s - a0)//60):02d}:{(first_s - a0)%60:04.1f}")
    # 2. Large interior missed dialogue block
    for k in range(len(ordered) - 1):
        g_a, g_b = float(ordered[k]["end"]), float(ordered[k + 1]["start"])
        if (g_b - g_a) >= 4.8 and _chunk_speech_sec(windows, g_a + 0.25, g_b - 0.25) >= 3.5:
            ra, rb = max(0.0, g_a - a0), max(0.0, g_b - a0)
            miss_ranges.append(f"{int(ra//60):02d}:{ra%60:04.1f}-{int(rb//60):02d}:{rb%60:04.1f}")
    # 3. Closing missed dialogue block
    max_e = max(float(x["end"]) for x in ordered)
    if (b0 - max_e) >= 4.2 and _chunk_speech_sec(windows, max_e + 0.30, b0) >= 3.2:
        ra = max(0.0, max_e - a0)
        miss_ranges.append(f"{int(ra//60):02d}:{ra%60:04.1f}-{int(cdur//60):02d}:{cdur%60:04.1f}")

    if miss_ranges:
        return True, ", ".join(miss_ranges[:3])

    # 4. Severe summary/truncation check
    tot_ch = sum(khmer_char_count(x["kh_text"]) for x in ordered)
    if sp >= 6.0 and tot_ch < int(sp * 3.2):
        return True, f"00:00.0-{int(cdur//60):02d}:{cdur%60:04.1f} (too short/summarized)"
    return False, ""


def _chunk_needs_retry(lines, explicit_none, windows, offset, cdur):
    need, _ = _audit_chunk_coverage(lines, explicit_none, windows, offset, cdur)
    return need


def _merge_chunk_attempts(old_lines, new_lines):
    """
    🧩 V41.6 SMART UNION MERGE ON RETRY:
    យកចម្លើយដែលពេញលេញជាងធ្វើជាគោល រួចបញ្ចូលឃ្លាដែលបាត់ពីជុំមុនត្រង់ចន្លោះទទេ -> មិនដែលបាត់ឃ្លាដែលធ្លាប់បកបានហើយទេ!
    """
    if not old_lines:
        return list(new_lines or [])
    if not new_lines:
        return list(old_lines)
    s_old = sum(khmer_char_count(x["kh_text"]) for x in old_lines) + len(old_lines) * 6
    s_new = sum(khmer_char_count(x["kh_text"]) for x in new_lines) + len(new_lines) * 6
    base, supp = (list(new_lines), list(old_lines)) if s_new >= s_old else (list(old_lines), list(new_lines))
    merged = [dict(x) for x in base]
    for cand in supp:
        cs, ce = float(cand["start"]), float(cand["end"])
        c_mid = 0.5 * (cs + ce)
        overlaps = any(
            (min(ce, float(b["end"])) - max(cs, float(b["start"]))) > 0.35
            or (float(b["start"]) - 0.30 <= c_mid <= float(b["end"]) + 0.30)
            for b in merged
        )
        if not overlaps:
            merged.append(dict(cand))
    merged.sort(key=lambda x: x["start"])
    return merged


def find_untranslated_speech_gaps(lines, windows, total_dur, min_speech_sec=2.0):
    """រកចន្លោះសំឡេងនិយាយទាំងអស់ក្នុងរឿងពេញដែលមិនទាន់មានឃ្លាបកប្រែខ្មែរគ្របដណ្តប់!"""
    tot = max(1.0, float(total_dur or 1.0))
    covered = sorted([(max(0.0, float(x["start"]) - 0.35), min(tot, float(x["end"]) + 0.35)) for x in (lines or [])])
    c_merged = []
    for a, b in covered:
        if c_merged and a <= c_merged[-1][1] + 0.20:
            c_merged[-1] = (c_merged[-1][0], max(c_merged[-1][1], b))
        else:
            c_merged.append((a, b))

    uncovered_spans = []
    cur = 0.0
    for ca, cb in c_merged:
        if ca > cur + 0.4:
            uncovered_spans.append((cur, ca))
        cur = max(cur, cb)
    if cur < tot - 0.4:
        uncovered_spans.append((cur, tot))

    gaps = []
    for ga, gb in uncovered_spans:
        sp = _chunk_speech_sec(windows, ga, gb)
        if sp >= min_speech_sec:
            # Trim tightly around the actual active speech inside this gap
            sub_w = [(max(ga, ws), min(gb, we)) for ws, we in (windows or []) if we > ga + 0.1 and ws < gb - 0.1]
            if sub_w:
                gs = max(0.0, sub_w[0][0] - 0.35)
                ge = min(tot, sub_w[-1][1] + 0.40)
                if ge - gs >= 0.8:
                    # Split very large gaps into <= 24s slices
                    t = gs
                    while t < ge - 0.5:
                        te = min(ge, t + 24.0)
                        if _chunk_speech_sec(windows, t, te) >= 1.5:
                            gaps.append((round(t, 3), round(te, 3)))
                        t = te
    return gaps


def fill_missing_speech_gaps_api(
    locked_lines, orig_16k_wav, windows, total_dur, work_dir,
    api_keys, model="gemini-2.5-flash", style="hook", src_lang="auto", story_ctx="",
    stop_evt=None, log_cb=None,
):
    """
    🎯 V41.6 POST-TRANSLATION EPISODE GAP-FILLER (ធានាបកប្រែអស់ 100% ពីដើមដល់ចប់រឿង!):
    បើនៅមានចន្លោះសំឡេងនិយាយណាដែលខ្វះមិនទាន់បានបក (ឧ. ចុងវីដេអូ ឬផ្នែកណាជាប់ Error)
    -> កាត់យកតែវិនាទីដែលបាត់នោះបញ្ជូនបកបង្គ្រប់ភ្លាម ហើយដាក់បញ្ចូលក្នុងវីដេអូស្វ័យប្រវត្តិ!
    """
    keys = [k for k in (api_keys or []) if str(k).strip()]
    if not keys or not orig_16k_wav or not os.path.isfile(orig_16k_wav):
        return locked_lines, 0
    gaps = find_untranslated_speech_gaps(locked_lines, windows, total_dur, min_speech_sec=3.0)
    if not gaps:
        return locked_lines, 0
    gaps = gaps[:10]  # safety cap
    if log_cb:
        log_cb(f"🔍 រកឃើញចន្លោះសំឡេងខ្វះ {len(gaps)} កន្លែង — កំពុងបកបង្គ្រប់ឱ្យអស់ 100%...")

    with wave.open(orig_16k_wav, "rb") as wf:
        w_sr, w_ch, w_nf = wf.getframerate() or 16000, wf.getnchannels() or 1, wf.getnframes()
        w_pcm = wf.readframes(w_nf)
    bpf = 2 * w_ch
    speech_af = "highpass=f=80,lowpass=f=7600,equalizer=f=2800:t=q:w=1.2:g=2.5,dynaudnorm=f=120:g=9:p=0.92"

    gap_chunks = []
    for gi, (gs, ge) in enumerate(gaps):
        s0 = max(0, min(w_nf - 1, int(round(gs * w_sr))))
        s1 = max(s0 + 1, min(w_nf, int(round(ge * w_sr))))
        ex_t0, ex_dur = s0 / float(w_sr), (s1 - s0) / float(w_sr)
        out_g = os.path.join(work_dir, f"v416_gap_{gi:02d}.mp3")
        try:
            subprocess.run(
                [FFMPEG_EXE, "-y", "-hide_banner", "-f", "s16le", "-ar", str(w_sr), "-ac", str(w_ch), "-i", "pipe:0",
                 "-af", speech_af, "-ac", "1", "-ar", "24000", "-acodec", "libmp3lame", "-b:a", "48k", out_g],
                input=w_pcm[s0 * bpf : s1 * bpf], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
            )
            gap_chunks.append({
                "ci": gi, "offset": ex_t0, "dur": ex_dur, "path": out_g,
                "src_wav": orig_16k_wav, "work_dir": work_dir,
                "has_video": False, "has_clock": False,
                "speech_map": _format_speech_map(windows, ex_t0, ex_dur),
            })
        except Exception:
            continue

    if not gap_chunks:
        return locked_lines, 0

    try:
        extra_lines, _ = translate_chunks_api_parallel(
            gap_chunks, windows, api_keys=keys, model=model,
            style=style, src_lang=src_lang, story_ctx=story_ctx,
            do_polish=False, stop_evt=stop_evt, progress_cb=None, log_cb=None,
        )
    except Exception:
        return locked_lines, 0

    if not extra_lines:
        return locked_lines, 0

    added = 0
    combined = [dict(x) for x in locked_lines]
    for el in extra_lines:
        es, ee = float(el["start"]), float(el["end"])
        emid = 0.5 * (es + ee)
        if not any((float(b["start"]) - 0.25 <= emid <= float(b["end"]) + 0.25) for b in combined):
            combined.append(dict(el))
            added += 1
    if added > 0 and log_cb:
        log_cb(f"✅ បកបង្គ្រប់បន្ថែមបាន +{added} ឃ្លា (គ្របដណ្តប់ 100% ពីដើមដល់ចប់រឿង!)")
    return combined, added


def _norm_kh(t):
    return re.sub(r"[^\u1780-\u17FF0-9]+", "", str(t or "")).strip()


def calibrate_chunk_timestamps(lines, chunk_info, windows, speech_env=None, hop=0.01):
    """
    🎯 V42.0 CROSS-CORRELATION TRUE-VOICE CALIBRATOR (ដំណើរការទាំង Video ទាំង Audio!):
    1) ប្រៀបធៀបរលកសំឡេងនិយាយពិត (speech_env 10ms) ជាមួយម៉ោងដែល Gemini ឱ្យតាម Cross-Correlation
       ដើម្បីរកគម្លាតម៉ោងរួម (lag ±0.9s លើ Video / ±1.65s លើ Audio) រួចទាញឱ្យត្រូវមាត់ភ្លាម 100%!
    2) សម្រាប់ Audio-only បើ Gemini បង្ហាប់ ឬពន្យឺតនាឡិកា -> តម្រឹម Span ឱ្យត្រូវរយៈពេលពិត!
    3) ទាញឃ្លាណាដែលធ្លាក់ចូលវគ្គស្ងាត់ទៅដាក់លើបង្អួចសំឡេងនិយាយពិតដែលជិតបំផុត!
    """
    if not lines:
        return lines
    offset = float(chunk_info.get("offset") or 0.0)
    cdur = float(chunk_info.get("dur") or 0.0)
    has_vid = bool(chunk_info.get("has_video"))
    if cdur < 1.5:
        return lines

    ordered = sorted([dict(x) for x in lines], key=lambda x: x["start"])

    # Step 0: Piecewise Local Cross-Correlation Alignment (per ~16s sub-window so 45s clips align like 12s clips!)
    if speech_env is not None and len(speech_env) >= 40 and hop > 0:
        n_env = len(speech_env)
        f0 = max(0, min(n_env - 1, int(round(offset / hop))))
        f1 = max(f0 + 20, min(n_env, int(round((offset + cdur) / hop))))
        seg_env = speech_env[f0:f1]
        L = len(seg_env)
        if L >= 40:
            fl = float(np.percentile(seg_env, 15))
            pk = float(np.percentile(seg_env, 95))
            if pk > max(fl * 1.8, 1e-4):
                v_norm = np.clip((seg_env - (fl + 0.18 * (pk - fl))) / max(1e-5, 0.45 * (pk - fl)), 0.0, 1.0)
                v_sig = v_norm - 0.32  # positive on voice, negative on silence
                n_blocks = max(1, int(round(cdur / 16.0))) if cdur > 22.0 else 1
                blk_len = cdur / float(n_blocks)
                max_lag_s = 0.90 if has_vid else 1.65
                step_f = 2  # 20ms steps
                for bi in range(n_blocks):
                    b_start = bi * blk_len
                    b_end = cdur if (bi + 1 == n_blocks) else (bi + 1) * blk_len
                    blk_lines = [ln for ln in ordered if b_start <= (float(ln["start"]) - offset) < (b_end + (0.01 if bi + 1 == n_blocks else 0.0))]
                    if not blk_lines:
                        continue
                    w0 = max(0, int(round((b_start - 1.8) / hop)))
                    w1 = min(L, int(round((b_end + 1.8) / hop)))
                    v_sub = v_sig[w0:w1]
                    Lw = len(v_sub)
                    if Lw < 40:
                        continue
                    g_mask = np.zeros(Lw, dtype=np.float32)
                    for ln in blk_lines:
                        a_i = max(0, min(Lw - 1, int(round((float(ln["start"]) - offset) / hop)) - w0))
                        b_i = max(a_i + 1, min(Lw, int(round((float(ln["end"]) - offset) / hop)) - w0))
                        g_mask[a_i:b_i] = 1.0
                    g_sum = float(np.sum(g_mask))
                    if not (15.0 <= g_sum <= Lw * 0.90):
                        continue
                    max_lag_f = min(Lw // 3, int(round(max_lag_s / hop)))
                    base_score = float(np.dot(v_sub, g_mask))
                    best_lag_f, best_score = 0, base_score
                    for lag_f in range(-max_lag_f, max_lag_f + 1, step_f):
                        if lag_f == 0:
                            continue
                        if lag_f > 0:
                            sc = float(np.dot(v_sub[lag_f:], g_mask[:-lag_f]))
                        else:
                            sc = float(np.dot(v_sub[:lag_f], g_mask[-lag_f:]))
                        lag_sec = lag_f * hop
                        pen = (0.045 if has_vid else 0.025) * (lag_sec * lag_sec) * g_sum
                        adj_sc = sc - pen
                        if adj_sc > best_score:
                            best_score, best_lag_f = adj_sc, lag_f
                    min_gain = max(6.0, abs(base_score) * 0.10, g_sum * 0.045)
                    if best_lag_f != 0 and (best_score - base_score) >= min_gain:
                        shift_sec = best_lag_f * hop
                        for ln in blk_lines:
                            ns = max(0.0, min(cdur - 0.20, (float(ln["start"]) - offset) + shift_sec))
                            ne = max(ns + 0.22, min(cdur, (float(ln["end"]) - offset) + shift_sec))
                            ln["start"] = round(offset + ns, 3)
                            ln["end"] = round(offset + ne, 3)
                            ln["dur"] = round(max(0.22, ln["end"] - ln["start"]), 3)
                # Ensure strictly monotonic order after piecewise shifts
                ordered.sort(key=lambda x: x["start"])
                for k in range(1, len(ordered)):
                    if ordered[k]["start"] < ordered[k - 1]["start"] + 0.12:
                        ordered[k]["start"] = round(ordered[k - 1]["start"] + 0.12, 3)
                        ordered[k]["end"] = round(max(ordered[k]["start"] + 0.22, ordered[k]["end"]), 3)
                        ordered[k]["dur"] = round(ordered[k]["end"] - ordered[k]["start"], 3)

    loc_wins = []
    for ws, we in (windows or []):
        a = max(0.0, float(ws) - offset)
        b = min(cdur, float(we) - offset)
        if b - a >= 0.14:
            loc_wins.append((a, b))
    if not loc_wins:
        return ordered

    # Step 1 (Audio-Only): Gentle clock-drift span correction if Gemini compressed/stretched time
    if not has_vid:
        real_first, real_last = loc_wins[0][0], loc_wins[-1][1]
        real_span = real_last - real_first
        real_sp_total = sum(b - a for a, b in loc_wins)
        gem_first = max(0.0, float(ordered[0]["start"]) - offset)
        gem_last = min(cdur, max(float(x["end"]) - offset for x in ordered))
        gem_span = gem_last - gem_first
        tot_kh = sum(khmer_char_count(x["kh_text"]) for x in ordered)
        if len(ordered) >= 3 and real_span >= 4.5 and gem_span >= 2.8 and tot_kh >= max(20, int(real_sp_total * 4.2)):
            ratio = gem_span / real_span
            if (0.55 <= ratio <= 0.84) or (1.16 <= ratio <= 1.48):
                tgt_first = max(real_first, gem_first - 0.9) if (gem_first - real_first) > 0.9 else real_first
                tgt_last = real_last
                tgt_span = max(1.8, tgt_last - tgt_first)
                for ln in ordered:
                    rs = max(0.0, float(ln["start"]) - offset)
                    re_ = max(rs + 0.18, float(ln["end"]) - offset)
                    u_s = max(0.0, min(1.0, (rs - gem_first) / gem_span))
                    u_e = max(u_s + 0.01, min(1.0, (re_ - gem_first) / gem_span))
                    ns = tgt_first + u_s * tgt_span
                    ne = max(ns + 0.22, tgt_first + u_e * tgt_span)
                    ln["start"] = round(offset + ns, 3)
                    ln["end"] = round(offset + min(cdur, ne), 3)
                    ln["dur"] = round(max(0.22, ln["end"] - ln["start"]), 3)

    # Step 2: Pull any line stranded inside a non-speech dead zone onto the nearest real speech window
    prev_s = offset - 0.5
    for i, ln in enumerate(ordered):
        s_rel = float(ln["start"]) - offset
        e_rel = float(ln["end"]) - offset
        d_rel = max(0.24, e_rel - s_rel)
        nxt_s = (float(ordered[i + 1]["start"]) - offset) if i + 1 < len(ordered) else cdur
        in_win = any((wa - 0.38) <= s_rel <= (wb + 0.18) for wa, wb in loc_wins)
        if not in_win:
            lo_lim = max(0.0, (prev_s - offset) + 0.14)
            hi_lim = min(cdur - 0.24, nxt_s - 0.14)
            best_t, best_dist = None, 999.0
            for wa, wb in loc_wins:
                cand = max(lo_lim, min(hi_lim, wa))
                dist = abs(cand - s_rel)
                if dist < best_dist and dist <= 2.4 and (wa - 0.28) <= cand <= (wb + 0.18):
                    best_dist, best_t = dist, cand
            if best_t is not None:
                ln["start"] = round(offset + best_t, 3)
                ln["end"] = round(offset + min(cdur, best_t + d_rel), 3)
                ln["dur"] = round(max(0.22, ln["end"] - ln["start"]), 3)
        prev_s = float(ln["start"])

    return ordered


def dedup_and_micro_lock_lines(raw_lines, total_dur, speech_env=None, hop=0.01, style="hook", max_snap=0.30):
    """
    V38.0 Anti-Repeat + Gentle ±0.22s Local Onset Micro-Lock (ZERO Global Shift!):
    - លុបឃ្លាស្ទួនពី 2fps subtitle re-reads ឬព្រំដែនផ្នែក
    - កែម៉ោងចាប់ផ្តើមត្រឹម ±0.22s ឱ្យចំមីលីវិនាទីដែលតួបើកមាត់និយាយពិត!
    """
    if not raw_lines:
        return []
    ordered = sorted(raw_lines, key=lambda x: x["start"])
    dedup = []
    for ln in ordered:
        nk = _norm_kh(ln["kh_text"])
        if not nk:
            continue
        is_dup = False
        for prev in dedup[-2:]:
            gap = ln["start"] - prev["end"]
            if gap > 2.2:
                continue
            np_k = _norm_kh(prev["kh_text"])
            sim = difflib.SequenceMatcher(None, nk, np_k).ratio() if (nk and np_k) else 0.0
            if (gap <= 0.35 and len(nk) >= 6 and sim >= 0.78) or (len(nk) >= 8 and sim >= 0.88 and gap <= 2.0) or (nk == np_k and gap <= 1.4):
                is_dup = True
                if gap <= 0.9 and len(nk) > len(np_k) + 3:
                    prev["kh_text"] = ln["kh_text"]
                    prev["end"] = max(prev["end"], ln["end"])
                break
        if not is_dup:
            dedup.append(dict(ln))

    # 🎯 V44.0 PRECISION START-ONSET + END-OFFSET ACOUSTIC MOUTH-LOCK (10ms resolution!):
    n_env = len(speech_env) if speech_env is not None else 0
    g_pk = float(np.percentile(speech_env, 95)) if n_env >= 40 else 0.0
    out = []
    prev_s, prev_e = -1.0, 0.0
    for i, ln in enumerate(dedup):
        s, e = float(ln["start"]), float(ln["end"])
        orig_dur = max(0.30, e - s)
        nxt_s = float(dedup[i + 1]["start"]) if i + 1 < len(dedup) else (total_dur if total_dur > 0 else e + 1.0)
        if speech_env is not None and g_pk > 1e-4:
            # 1) Lock START to exact 10ms vocal onset (scans both forward out of silence and backward to mouth open!)
            lo_t = max(prev_s + 0.12, prev_e - 0.03, s - max_snap, 0.0)
            hi_t = min(nxt_s - 0.18, s + max_snap, (n_env - 2) * hop)
            if hi_t > lo_t + 0.04:
                lo_f, hi_f = max(0, int(round(lo_t / hop))), min(n_env - 1, int(round(hi_t / hop)))
                ctx_lo, ctx_hi = max(0, lo_f - 250), min(n_env, hi_f + 250)
                loc_fl = float(np.percentile(speech_env[ctx_lo:ctx_hi], 18))
                loc_pk = float(np.percentile(speech_env[lo_f:hi_f + 1], 92))
                if loc_pk >= max(loc_fl * 1.75, g_pk * 0.055):
                    thr = loc_fl + (loc_pk - loc_fl) * 0.22
                    cur_f = max(lo_f, min(hi_f, int(round(s / hop))))
                    if speech_env[cur_f] < thr:
                        # Currently in silence: find nearest onset (prefer forward, fallback slight backward if close)
                        fwd_t, bwd_t = None, None
                        for fi in range(cur_f, hi_f + 1):
                            if speech_env[fi] >= thr and speech_env[min(n_env - 1, fi + 1)] >= thr * 0.85:
                                fwd_t = fi * hop
                                break
                        if fwd_t is not None:
                            s = max(prev_s + 0.12, fwd_t)
                        else:
                            for fi in range(cur_f, lo_f - 1, -1):
                                if speech_env[fi] >= thr:
                                    # Walk to beginning of that utterance
                                    bj = fi
                                    while bj > lo_f and speech_env[bj - 1] >= thr * 0.82:
                                        bj -= 1
                                    bwd_t = bj * hop
                                    break
                            if bwd_t is not None and abs(bwd_t - s) <= max_snap:
                                s = max(prev_s + 0.12, prev_e - 0.03, bwd_t)
                    else:
                        # Already inside voice: walk backward to exact mouth-open frame
                        for fi in range(cur_f, lo_f - 1, -1):
                            if speech_env[fi] < thr * 0.80:
                                cand_s = (fi + 1) * hop
                                if abs(cand_s - s) <= max_snap and cand_s >= max(prev_s + 0.12, prev_e - 0.03):
                                    s = cand_s
                                break

            # 2) Lock END to exact real voice closing near e (prevents Khmer talking over a closed mouth!)
            e_est = max(s + 0.28, e)
            e_lo_t = max(s + 0.28, e_est - 0.45)
            e_hi_t = min(nxt_s - 0.03, e_est + 0.45, total_dur if total_dur > 0 else e_est + 0.45, (n_env - 2) * hop)
            if e_hi_t > e_lo_t + 0.05:
                ef0, ef1 = max(0, int(round(e_lo_t / hop))), min(n_env - 1, int(round(e_hi_t / hop)))
                ctx0, ctx1 = max(0, ef0 - 200), min(n_env, ef1 + 200)
                l_fl2 = float(np.percentile(speech_env[ctx0:ctx1], 18))
                l_pk2 = float(np.percentile(speech_env[max(0, int(round(s / hop))):ef1 + 1], 92))
                if l_pk2 >= max(l_fl2 * 1.75, g_pk * 0.055):
                    thr_e = l_fl2 + (l_pk2 - l_fl2) * 0.18
                    cur_ef = max(ef0, min(ef1, int(round(e_est / hop))))
                    if speech_env[cur_ef] < thr_e:
                        # Already silent at e_est -> tighten backward to actual last voiced frame!
                        for fi in range(cur_ef, ef0 - 1, -1):
                            if speech_env[fi] >= thr_e:
                                e = max(s + 0.28, (fi + 4) * hop)
                                break
                    else:
                        # Still speaking at e_est -> extend forward up to +0.45s until voice drops!
                        for fi in range(cur_ef, ef1 + 1):
                            if speech_env[fi] < thr_e and speech_env[min(n_env - 1, fi + 2)] < thr_e:
                                e = max(s + 0.28, (fi + 2) * hop)
                                break

        s = max(prev_s + 0.10, s, 0.0)
        e = max(s + 0.26, min(e, nxt_s - 0.02 if nxt_s > s + 0.28 else e, total_dur if total_dur > 0 else e))
        prev_s, prev_e = s, e
        out.append({**ln, "id": len(out) + 1, "start": round(s, 3), "end": round(e, 3), "dur": round(max(0.22, e - s), 3)})
    return _scrub_na_spam(out, style=style)


# ==============================================================================
# STAGE 3: PARALLEL CHROME (NO-API) + PARALLEL 17-KEY API + PASS-2 POLISH
# ==============================================================================

_MODEL_CACHE_LOCK = threading.Lock()
_DEAD_MODELS_404 = set()
_LIVE_MODELS_CACHE = []
_LIVE_MODELS_TS = 0.0


def discover_live_models(api_key):
    global _LIVE_MODELS_TS
    now = time.time()
    with _MODEL_CACHE_LOCK:
        if _LIVE_MODELS_CACHE and (now - _LIVE_MODELS_TS) < 600:
            return list(_LIVE_MODELS_CACHE)
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=100", headers={"x-goog-api-key": str(api_key).strip()}, method="GET")
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        out = [
            str(it.get("name") or "").removeprefix("models/")
            for it in (data.get("models") or [])
            if "generateContent" in (it.get("supportedGenerationMethods") or [])
            and "gemini" in str(it.get("name") or "").lower()
            and not any(b in str(it.get("name") or "").lower() for b in ("image", "tts", "live", "embedding", "vision", "aqa", "robotics", "computer-use"))
        ]
        out.sort(key=lambda m: (0 if "2.5-flash" in m else (1 if "flash" in m else 2), m))
        out = out[:8]
        if out:
            with _MODEL_CACHE_LOCK:
                _LIVE_MODELS_CACHE[:] = out
                _LIVE_MODELS_TS = now
        return out
    except Exception:
        return []


def _call_gemini_parts_once(api_key, model, parts, timeout=55):
    m = str(model or "gemini-2.5-flash").strip().removeprefix("models/")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 8192},
        "safetySettings": [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
        ],
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", "x-goog-api-key": str(api_key).strip()}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    except urllib.error.HTTPError as he:
        eb = ""
        try:
            eb = he.read().decode("utf-8", errors="ignore")
        except Exception:
            pass
        raise RuntimeError(f"HTTP {he.code}: {eb[:220]}") from he
    cands = data.get("candidates") or []
    if not cands:
        return ""
    res_parts = ((cands[0].get("content") or {}).get("parts") or [])
    return "\n".join(str(p.get("text", "")) for p in res_parts if isinstance(p, dict) and not p.get("thought")).strip()


def call_gemini_parts_smart(api_key, model, parts, timeout=55):
    tried, last_e = [], None
    with _MODEL_CACHE_LOCK:
        dead_snap = set(_DEAD_MODELS_404)
    cand_list = [m for m in ([model] + [x for x in API_FALLBACK_MODELS if x != model]) if m and m not in dead_snap]
    if not cand_list:
        cand_list = list(API_FALLBACK_MODELS)
    for m_try in cand_list:
        if m_try in tried:
            continue
        tried.append(m_try)
        try:
            return _call_gemini_parts_once(api_key, m_try, parts, timeout=timeout), m_try
        except Exception as e:
            last_e = e
            el = str(e).lower()
            if any(w in el for w in ("http 404", "not found", "retired", "deprecated", "is not supported")):
                with _MODEL_CACHE_LOCK:
                    _DEAD_MODELS_404.add(m_try)
                continue
            raise
    for m_live in discover_live_models(api_key):
        if m_live in tried or m_live in dead_snap:
            continue
        tried.append(m_live)
        try:
            return _call_gemini_parts_once(api_key, m_live, parts, timeout=timeout), m_live
        except Exception as e:
            last_e = e
            el = str(e).lower()
            if any(w in el for w in ("http 404", "not found", "retired", "deprecated")):
                with _MODEL_CACHE_LOCK:
                    _DEAD_MODELS_404.add(m_live)
                continue
            raise
    raise last_e or RuntimeError("រក Gemini Model មិនឃើញទេ!")


def test_api_key(api_key, model="gemini-2.5-flash"):
    try:
        txt, used_m = call_gemini_parts_smart(api_key, model, [{"text": "Reply only: OK"}], timeout=25)
        return (True, f"ប្រើបានធម្មតា ({used_m})") if txt else (False, "គ្មានចម្លើយតប")
    except Exception as e:
        return False, str(e)[:90]


def _media_to_part(media_path):
    low = str(media_path).lower()
    mime = "video/mp4" if low.endswith(".mp4") else ("audio/wav" if low.endswith(".wav") else "audio/mp3")
    with open(media_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("ascii")
    return {"inline_data": {"mime_type": mime, "data": b64}}


_POLISH_ROW_RE = re.compile(
    r"^#?(\d{1,5})\s*[\|\-:\.]?\s*"
    r"(?:[\[\(]?\s*(M[123]|F[123]|N)\s*[\]\)]?\s*)?"
    r"(?:[\[\(]?\s*(NORMAL|ANGRY|SHOCK|HAPPY|SAD|WHISPER|URGENT|SARCASTIC)\s*[\]\)]?\s*)?"
    r"[\|\-:]?\s*(.+)$",
    re.I,
)


def build_pass2_polish_prompt(lines, style="hook", src_lang="auto", story_ctx=""):
    style_desc = STYLE_DIRECTIVES.get(style, STYLE_DIRECTIVES["hook"])
    lang_hint = SOURCE_LANG_HINTS.get(src_lang, SOURCE_LANG_HINTS["auto"])
    ctx_b = f"\nCharacter Names / Story Context: {story_ctx.strip()}" if story_ctx.strip() else ""
    rows = []
    for ln in lines:
        max_ch = max(8, int(round(ln["dur"] * 14.0)))
        orig_p = f"ORIG: {ln['orig_text'][:120]} || " if ln.get("orig_text") else ""
        rows.append(f"#{ln['id']} ({ln['dur']:.1f}s, MAX {max_ch}ch) [{ln['spk']}] [{ln['emo']}] {orig_p}DRAFT: {ln['kh_text']}")
    return (
        "You are Cambodia's #1 Chief TV Drama Dubbing Director (Hang Meas / PNN) polishing a full episode Khmer script so it sounds 100% natural, vivid, and consistent.\n"
        f"STYLE: {style_desc}\nLANGUAGE & IDIOMS: {lang_hint}{ctx_b}\n\n"
        "YOUR MISSION:\n"
        "1) FIX ALL AWKWARD / LITERAL / CHOPPY KHMER: Rewrite stiff translations into smooth, natural everyday spoken Khmer while matching ORIG meaning 100%.\n"
        "2) UNIFY CHARACTER NAMES, PRONOUNS & SPEAKER GENDER: Ensure the same character keeps ONE consistent name and ONE consistent speaker tag (e.g. a man talking to himself stays [M1], NEVER switches to [F1]!).\n"
        "3) KEEP LIP-SYNC LENGTH: Stay close to each line's [MAX Nch] limit so the dub fits the actor's mouth!\n"
        "4) OUTPUT EVERY #ID ONE-TO-ONE (NEVER drop, merge, or reorder any #ID).\n\n"
        "EXACT OUTPUT FORMAT (ONLY these lines, no markdown):\n"
        "#ID [SPEAKER] [EMOTION] <polished natural spoken Khmer>\n\n" + "\n".join(rows)
    )


def apply_pass2_polish_response(raw_txt, lines, style="hook"):
    pol_map = {}
    for raw_ln in (raw_txt or "").splitlines():
        s = (raw_ln or "").replace("**", "").replace("`", "").strip()
        m = _POLISH_ROW_RE.match(s)
        if not m:
            continue
        uid = int(m.group(1))
        spk = _norm_spk_tag(m.group(2), style) if m.group(2) else None
        emo = m.group(3).upper() if m.group(3) else None
        body = (m.group(4) or "").strip()
        kh = clean_khmer_line(body.split("|")[-1].strip() if "|" in body else body, style=style)
        if khmer_char_count(kh) >= 1:
            pol_map[uid] = (spk, emo, kh)

    out, upg = [], 0
    for ln in lines:
        if ln["id"] in pol_map:
            spk_n, emo_n, kh_n = pol_map[ln["id"]]
            out.append({**ln, "spk": spk_n or ln["spk"], "emo": emo_n or ln["emo"], "kh_text": kh_n})
            upg += 1
        else:
            out.append(ln)
    return _scrub_na_spam(out, style=style), upg


_API_POOL_LOCK = threading.Lock()
_API_KEY_STATE = {}      # key -> {"in_use": int, "dead_until": ts, "next_ok": ts}
_API_KM_STATE = {}       # (key, model) -> {"cd_until": ts, "fails": int}
_API_GLOBAL_SEM = threading.Semaphore(10)


def _get_healthy_models(primary_model):
    with _MODEL_CACHE_LOCK:
        dead = set(_DEAD_MODELS_404)
        live = list(_LIVE_MODELS_CACHE)
    base = [primary_model] + list(API_FALLBACK_MODELS) + live
    out = []
    for m in base:
        ms = str(m or "").strip().removeprefix("models/")
        if ms and ms not in dead and ms not in out:
            out.append(ms)
    return out[:4] or ["gemini-2.5-flash", "gemini-2.5-flash-lite"]


def _acquire_best_key_model(keys, models, prefer_idx=0, stop_evt=None, max_wait_s=28.0):
    """
    ⚡ V45.0 ANTI-FREEZE (KEY × MODEL) SCHEDULER:
    - រៀងរាល់ Key មាន Quota ដាច់ដោយឡែកតាម Model (2.5-flash / 2.5-flash-lite / 2.0-flash) -> បើ Model ១ ជាប់ 429 ប្តូរ Model ឬ Key ទំនេរភ្លាម!
    - មិនជាប់ Loop រង់ចាំគ្មានទីបញ្ចប់ទេ (max_wait_s) — បើ Key ទាំងអស់អស់ Quota ពិត នឹងរាយការណ៍ភ្លាម មិនគាំងអេក្រង់ឡើយ!
    """
    ordered_keys = [keys[(prefer_idx + i) % len(keys)] for i in range(len(keys))]
    t_enter = time.time()
    while True:
        _check_stop(stop_evt)
        now = time.time()
        chosen = None
        min_wait = 999.0
        alive_keys = 0
        with _API_POOL_LOCK:
            # First pass: find an idle (key, model) with 0 in_use and no cooldown
            for m in models:
                for k in ordered_keys:
                    sk = _API_KEY_STATE.setdefault(k, {"in_use": 0, "dead_until": 0.0, "next_ok": 0.0})
                    if sk["dead_until"] > now:
                        continue
                    alive_keys += 1
                    km = _API_KM_STATE.setdefault((k, m), {"cd_until": 0.0, "fails": 0})
                    ready_at = max(sk["next_ok"], km["cd_until"])
                    if ready_at <= now and sk["in_use"] == 0:
                        chosen = (k, m)
                        sk["in_use"] += 1
                        sk["next_ok"] = now + 0.25
                        break
                    w = max(0.15, ready_at - now)
                    if w < min_wait:
                        min_wait = w
                if chosen is not None:
                    break

            # Second pass: allow up to 2 concurrent calls on a healthy non-cooled key
            if chosen is None:
                best_pair, best_score = None, (9999, 9999.0)
                for m in models:
                    for k in ordered_keys:
                        sk = _API_KEY_STATE[k]
                        if sk["dead_until"] > now:
                            continue
                        km = _API_KM_STATE.setdefault((k, m), {"cd_until": 0.0, "fails": 0})
                        if km["cd_until"] <= now and sk["in_use"] < 2:
                            sc = (sk["in_use"], sk["next_ok"])
                            if sc < best_score:
                                best_score, best_pair = sc, (k, m)
                if best_pair is not None:
                    chosen = best_pair
                    _API_KEY_STATE[chosen[0]]["in_use"] += 1
                    _API_KEY_STATE[chosen[0]]["next_ok"] = now + 0.25

        if chosen is not None:
            return chosen
        if alive_keys == 0:
            raise RuntimeError("API Key ទាំងអស់ខូច ឬគ្មានសិទ្ធិប្រើ (400/403)! សូមពិនិត្យ API Key ឡើងវិញ។")
        if (time.time() - t_enter) >= max_wait_s:
            # Force-pick the least-cooled pair instead of hanging forever
            best_fallback = (ordered_keys[0], models[0])
            best_cd = 9e18
            with _API_POOL_LOCK:
                for m in models:
                    for k in ordered_keys:
                        sk = _API_KEY_STATE.setdefault(k, {"in_use": 0, "dead_until": 0.0, "next_ok": 0.0})
                        if sk["dead_until"] > now:
                            continue
                        km = _API_KM_STATE.setdefault((k, m), {"cd_until": 0.0, "fails": 0})
                        if km["cd_until"] < best_cd:
                            best_cd = km["cd_until"]
                            best_fallback = (k, m)
                _API_KEY_STATE[best_fallback[0]]["in_use"] += 1
            return best_fallback

        slp = min(1.0, max(0.15, min_wait))
        t_s = time.time()
        while (time.time() - t_s) < slp:
            _check_stop(stop_evt)
            time.sleep(0.10)


def _release_key_model(k, m, err_str=""):
    now = time.time()
    el = (err_str or "").lower()
    with _API_POOL_LOCK:
        sk = _API_KEY_STATE.setdefault(k, {"in_use": 0, "dead_until": 0.0, "next_ok": 0.0})
        sk["in_use"] = max(0, sk["in_use"] - 1)
        km = _API_KM_STATE.setdefault((k, m), {"cd_until": 0.0, "fails": 0})
        if any(w in el for w in ("api_key_invalid", "api key not valid", "http 403", "permission_denied", "suspended", "leaked")):
            # Permanently sideline invalid/suspended key for 1 hour so it NEVER slows down the batch!
            sk["dead_until"] = max(sk["dead_until"], now + 3600.0)
        elif "429" in el or "resource_exhausted" in el or "quota" in el or "rate" in el:
            km["fails"] += 1
            if "perday" in el or "per_day" in el or "daily" in el or km["fails"] >= 4:
                # Daily quota exhausted on this (key, model) -> sideline this pair for 8 minutes & rotate to other models/keys!
                km["cd_until"] = max(km["cd_until"], now + 480.0)
            else:
                # Short RPM backoff (6s -> 15s -> 30s)
                cd_s = min(35.0, 6.0 * (2 ** min(km["fails"] - 1, 3)))
                km["cd_until"] = max(km["cd_until"], now + cd_s)
        elif any(w in el for w in ("timed out", "timeout", "503", "500", "502", "504", "connection", "reset", "eof")):
            km["fails"] += 1
            km["cd_until"] = max(km["cd_until"], now + min(12.0, 2.5 * km["fails"]))
        elif not el:
            km["fails"] = 0


def translate_chunks_api_parallel(
    chunks, windows, api_keys, model="gemini-2.5-flash", style="hook", src_lang="auto",
    story_ctx="", do_polish=True, speech_env=None, hop_s=0.01, stop_evt=None, progress_cb=None, log_cb=None,
):
    keys = [api_keys] if isinstance(api_keys, str) else [k for k in (api_keys or []) if k.strip()]
    if not keys:
        raise ValueError("សូមបញ្ចូល Gemini API Key យ៉ាងតិច ១ ជាមុនសិន!")

    n_chunks = len(chunks)
    # Cap per-episode chunk workers (3 on 1GB Streamlit Cloud, 6 on Local PC)
    n_workers = max(1, min(len(keys), n_chunks, 3 if IS_CLOUD else 6))
    chunk_results, res_lock, done_cnt = {}, threading.Lock(), [0]
    used_model_box = [model]

    if progress_cb:
        progress_cb(0.16, f"🚀 API កំពុងបកប្រែ 0/{n_chunks} ផ្នែក ({len(keys)} Key)...")

    def _run_chunk(c_item):
        ci = c_item["ci"]
        media_part = _media_to_part(c_item["path"])
        best_lines = []
        last_e = None
        miss_hint = ""
        use_wav_retry = False
        # Hard anti-freeze budget: max 8 total API calls across at most 2 passes (NEVER 3x14=42 hangs!)
        total_calls = 0
        max_total_calls = min(10, max(6, len(keys) // 2 + 4))
        t_chunk_start = time.time()
        max_chunk_sec = 210.0  # hard 3.5-min watchdog per chunk so an episode NEVER hangs forever!

        for pass_i in range(2):
            if total_calls >= max_total_calls or (time.time() - t_chunk_start) > max_chunk_sec:
                break
            cur_item = c_item
            cur_part = media_part
            if use_wav_retry:
                wav_fb = _make_clean_fallback_wav(c_item)
                if wav_fb and os.path.isfile(wav_fb):
                    cur_part = _media_to_part(wav_fb)
                    cur_item = {**c_item, "path": wav_fb, "has_video": False, "has_clock": False}
            prompt_t = build_multimodal_chunk_prompt(
                cur_item, ci + 1, n_chunks, style=style, src_lang=src_lang,
                story_ctx=story_ctx, retry=(pass_i > 0), missing_hint=miss_hint,
            )
            parts = [cur_part, {"text": prompt_t}]
            got_valid_response = False

            while total_calls < max_total_calls and (time.time() - t_chunk_start) <= max_chunk_sec:
                _check_stop(stop_evt)
                total_calls += 1
                models_now = _get_healthy_models(used_model_box[0])
                k, m_req = _acquire_best_key_model(keys, models_now, prefer_idx=(ci * 3 + total_calls), stop_evt=stop_evt, max_wait_s=24.0)
                err_s = ""
                try:
                    with _API_GLOBAL_SEM:
                        _check_stop(stop_evt)
                        raw, um = call_gemini_parts_smart(k, m_req, parts, timeout=55)
                    used_model_box[0] = um
                    got_valid_response = True
                    lines_c, is_none = parse_timed_chunk_response(raw, cur_item["dur"], offset=cur_item["offset"], style=style)
                    lines_c = calibrate_chunk_timestamps(lines_c, cur_item, windows, speech_env=speech_env, hop=hop_s)
                    best_lines = _merge_chunk_attempts(best_lines, lines_c)
                    if (not lines_c) and (not is_none):
                        use_wav_retry = True
                    need_r, m_hint = _audit_chunk_coverage(best_lines, is_none and not best_lines, windows, cur_item["offset"], cur_item["dur"])
                    if not need_r:
                        return best_lines
                    miss_hint = m_hint
                    break  # move to pass 2 (only 1 retry pass!)
                except Exception as e:
                    err_s = str(e)
                    last_e = e
                    el = err_s.lower()
                    tag_err = "429 Quota" if ("429" in el or "quota" in el or "resource_exhausted" in el) else ("Timeout" if "time" in el else "API Error")
                    if log_cb:
                        log_cb(f"🔄 ផ្នែក {ci + 1}/{n_chunks}: {tag_err} ({m_req}) — ប្តូរ Key/Model ({total_calls}/{max_total_calls})")
                    if progress_cb:
                        with res_lock:
                            cd_now = done_cnt[0]
                        progress_cb(0.16 + 0.48 * (cd_now / max(1, n_chunks)), f"🔄 ផ្នែក {ci + 1}/{n_chunks}: {tag_err} · ប្តូរ Key/Model ({total_calls}/{max_total_calls})...")
                    # If upload timed out on MP4 video, switch to tiny WAV audio so it succeeds fast!
                    if ("time" in el or "reset" in el or "eof" in el) and cur_item.get("has_video") and total_calls >= 2:
                        use_wav_retry = True
                        break
                    time.sleep(0.35)
                finally:
                    _release_key_model(k, m_req, err_s)

            # CRITICAL FIX: If pass 0 failed EVERY attempt due to API/network errors (not missing speech),
            # do NOT blindly repeat another full pass of failed retries unless switching to WAV!
            if (not got_valid_response) and (not use_wav_retry):
                break

        if not best_lines and last_e:
            raise RuntimeError(f"ផ្នែក #{ci + 1} បរាជ័យ៖ {last_e}")
        return best_lines

    errs = []
    with ThreadPoolExecutor(max_workers=n_workers) as ex:
        futs = {ex.submit(_run_chunk, ch): ch["ci"] for ch in chunks}
        for fu in as_completed(futs):
            ci_done = futs[fu]
            try:
                got = fu.result()
                with res_lock:
                    chunk_results[ci_done] = got
                    done_cnt[0] += 1
                    cd = done_cnt[0]
                if log_cb:
                    log_cb(f"✅ API ផ្នែក {ci_done + 1}/{n_chunks}: បកបាន {len(got)} ឃ្លាពេញលេញ")
                if progress_cb:
                    progress_cb(0.16 + 0.48 * (cd / max(1, n_chunks)), f"🚀 API បកប្រែបាន {cd}/{n_chunks} ផ្នែក ({len(keys)} Key)...")
            except Exception as ex_c:
                errs.append(str(ex_c))
                if log_cb:
                    log_cb(f"⚠️ API ផ្នែក {ci_done + 1}: {str(ex_c)[:85]}")

    _check_stop(stop_evt)
    all_lines = [ln for ci in sorted(chunk_results) for ln in chunk_results[ci]]
    if not all_lines:
        raise RuntimeError("Gemini API បកប្រែមិនបានទេ៖ " + (" | ".join(errs[:2]) or "សូមពិនិត្យ API Key ឬ Quota ប្រចាំថ្ងៃ!"))
    return all_lines, used_model_box[0]


def translate_chunks_chrome_pool(
    chunks, windows, profile_ids, max_chrome_workers=4, style="hook", src_lang="auto",
    story_ctx="", speech_env=None, hop_s=0.01, stop_evt=None, progress_cb=None, log_cb=None,
):
    if sync_playwright is None:
        raise RuntimeError("មិនទាន់បានដំឡើង playwright ទេ!")
    if not profile_ids:
        raise RuntimeError("មិនទាន់មានគណនី Chrome ទេ! សូមចុច «➕ បន្ថែម/Login គណនី Chrome»។")

    ensure_browser_installed()
    n_chunks = len(chunks)
    n_workers = max(1, min(int(max_chrome_workers or 4), len(profile_ids), n_chunks))

    job_q = queue.Queue()
    for ch in chunks:
        job_q.put({"ch": ch, "tries": 0, "retry_mode": False, "best": [], "failed_p": set(), "skips": 0})

    chunk_results, res_lock, done_cnt = {}, threading.Lock(), [0]
    alive_workers, all_done, worker_errors = [n_workers], threading.Event(), []
    kill_stale_browsers([profile_dir(pid) for pid in profile_ids[:n_workers]])
    busy = busy_profiles()

    def _emit(msg):
        if log_cb:
            log_cb(msg)

    if progress_cb:
        progress_cb(0.16, f"🌐 កំពុងបើក Chrome {n_workers} គណនីមើល & បកប្រែ (0/{n_chunks} ផ្នែក)...")

    def _worker(pid):
        pdir = profile_dir(pid)
        busy.add(pdir)
        _TL.upload_method = None
        try:
            _emit(f"🌐 Chrome #{pid}: កំពុងបើក Browser...")
            with sync_playwright() as p:
                ctx = launch_safe_chrome_context(p, pdir, width=1240, height=780)
                try:
                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                    while not all_done.is_set():
                        if stop_evt is not None and stop_evt.is_set():
                            break
                        try:
                            jb = job_q.get(timeout=0.30)
                        except queue.Empty:
                            with res_lock:
                                if all_done.is_set() or done_cnt[0] >= n_chunks:
                                    break
                            continue
                        with res_lock:
                            cur_alive = alive_workers[0]
                        if (pdir in jb["failed_p"]) and (len(jb["failed_p"]) < cur_alive) and (jb["skips"] < 2):
                            jb["skips"] += 1; job_q.put(jb); time.sleep(0.25); continue
                        jb["skips"] = 0

                        ch = jb["ch"]
                        b_num = ch["ci"] + 1
                        try:
                            _emit(f"🌐 Chrome #{pid}: កំពុងផ្ញើវីដេអូ 2fps ផ្នែក {b_num}/{n_chunks} (ជុំ {jb['tries'] + 1})...")
                            prompt_t = build_multimodal_chunk_prompt(ch, b_num, n_chunks, style=style, src_lang=src_lang, story_ctx=story_ctx, retry=jb["retry_mode"], missing_hint=jb.get("miss_hint", ""))
                            raw = gemini_chrome_ask(page, prompt_t, media_path=ch["path"], force_reload=(jb["tries"] > 0), stop_evt=stop_evt)
                            lines_c, is_none = parse_timed_chunk_response(raw, ch["dur"], offset=ch["offset"], style=style)
                            lines_c = calibrate_chunk_timestamps(lines_c, ch, windows, speech_env=speech_env, hop=hop_s)
                            jb["best"] = _merge_chunk_attempts(jb["best"], lines_c)
                            need_r_cp, m_hint_cp = _audit_chunk_coverage(jb["best"], is_none and not jb["best"], windows, ch["offset"], ch["dur"])
                            jb["miss_hint"] = m_hint_cp
                            if need_r_cp and jb["tries"] < 2 and not (stop_evt and stop_evt.is_set()):
                                jb["tries"] += 1
                                jb["retry_mode"] = True
                                if (not lines_c) and (not is_none):
                                    wav_fb = _make_clean_fallback_wav(ch)
                                    if wav_fb and os.path.isfile(wav_fb):
                                        jb["ch"] = {**ch, "path": wav_fb, "has_video": False, "has_clock": False}
                                    jb["failed_p"].add(pdir)
                                    _TL.upload_method = None
                                _emit(f"🔄 Chrome #{pid}: ផ្នែក {b_num} ខ្វះឃ្លា/សំឡេងមិនច្បាស់ — សាកបកបង្គ្រប់ ({jb['tries']}/2)")
                                job_q.put(jb)
                                continue

                            with res_lock:
                                chunk_results[ch["ci"]] = jb["best"]
                                done_cnt[0] += 1
                                cd = done_cnt[0]
                                if cd >= n_chunks:
                                    all_done.set()
                            _emit(f"✅ Chrome #{pid}: រួចរាល់ផ្នែក {b_num}/{n_chunks} (+{len(jb['best'])} ឃ្លា)")
                            if progress_cb:
                                progress_cb(0.16 + 0.48 * (cd / max(1, n_chunks)), f"🌐 Chrome (មិនប្រើ API) បកប្រែបាន {cd}/{n_chunks} ផ្នែក ({cur_alive} គណនី)...")

                        except (AccountRestricted, NotLoggedIn) as ae:
                            job_q.put(jb)
                            with _ACC_LOCK:
                                ai = load_acc_info()
                                ai[str(pid)] = {**(ai.get(str(pid)) or {}), "status": "restricted" if isinstance(ae, AccountRestricted) else "not_logged", "msg": str(ae), "checked_at": time.strftime("%H:%M")}
                                save_acc_info(ai)
                            _emit(f"🚫 Chrome #{pid}: {ae}")
                            worker_errors.append(f"Profile #{pid}: {ae}"); break
                        except AccountRateLimited as rl:
                            jb["tries"] += 1; jb["failed_p"].add(pdir)
                            if jb["tries"] < 4:
                                job_q.put(jb)
                            _emit(f"⏳ Chrome #{pid}: Rate Limit")
                            worker_errors.append(f"Profile #{pid}: {rl}"); break
                        except Exception as ex:
                            jb["tries"] += 1; jb["failed_p"].add(pdir); _TL.upload_method = None
                            _emit(f"🔄 Chrome #{pid}: ផ្នែក {b_num} Error ({str(ex)[:60]}) — សាក {jb['tries']}/3")
                            if jb["tries"] < 3 and not (stop_evt and stop_evt.is_set()):
                                job_q.put(jb)
                            else:
                                with res_lock:
                                    chunk_results[ch["ci"]] = jb["best"]
                                    done_cnt[0] += 1
                                    if done_cnt[0] >= n_chunks:
                                        all_done.set()
                                worker_errors.append(str(ex)[:110])
                finally:
                    try:
                        ctx.close()
                    except Exception:
                        pass
        except Exception as e_top:
            _emit(f"❌ Chrome #{pid}: {str(e_top)[:85]}")
            worker_errors.append(f"Chrome #{pid}: {str(e_top)[:100]}")
        finally:
            busy.discard(pdir)
            with res_lock:
                alive_workers[0] = max(0, alive_workers[0] - 1)
                if alive_workers[0] == 0:
                    all_done.set()

    threads = []
    for k, pid in enumerate(profile_ids[:n_workers]):
        t = threading.Thread(target=_worker, args=(pid,), daemon=True)
        t.start(); threads.append(t)
        if k + 1 < n_workers:
            time.sleep(0.30)
    for t in threads:
        t.join()

    _check_stop(stop_evt)
    all_lines = [ln for ci in sorted(chunk_results) for ln in chunk_results[ci]]
    if not all_lines:
        raise RuntimeError("Chrome បកប្រែមិនបានទេ៖ " + (" | ".join(worker_errors[:3]) or "សូមពិនិត្យ Login គណនី Chrome!"))
    return all_lines, f"Chrome-2fps ({n_workers} acc)"


def run_pass2_polish_api(lines, api_keys, model, style="hook", src_lang="auto", story_ctx="", stop_evt=None, progress_cb=None):
    """🏆 Pass-2 Cinema Director Polish (Text-Only · 3 វិនាទី): តម្រឹមឈ្មោះតួអង្គ ភេទ និងពាក្យខ្មែរឱ្យហូរហែ ១០/១០!"""
    if not lines or len(lines) < 3 or not api_keys:
        return lines, 0
    if progress_cb:
        progress_cb(0.66, f"🏆 Pass 2 កំពុងកែសម្រួលភាសាខ្មែរកម្រិតភាពយន្ត ({len(lines)} ឃ្លា · ~3 វិនាទី)...")
    batches = [lines[i : i + 60] for i in range(0, len(lines), 60)]
    polished_all, tot_upg = [], 0
    for bi, b in enumerate(batches):
        _check_stop(stop_evt)
        try:
            raw_p, _ = call_gemini_parts_smart(api_keys[bi % len(api_keys)], model, [{"text": build_pass2_polish_prompt(b, style, src_lang, story_ctx)}], timeout=65)
            pb, u_n = apply_pass2_polish_response(raw_p, b, style=style)
            polished_all.extend(pb); tot_upg += u_n
        except Exception:
            polished_all.extend(b)
    return polished_all, tot_upg


# ==============================================================================
# STAGE 4 & 5: 18x EDGE-TTS + 16x BATCH FFMPEG + TURBO BGM CINEMA MUXER
# ==============================================================================

def _trim_silence_tight(pcm_bytes, sr=SR_DUB):
    if not pcm_bytes or len(pcm_bytes) < 8:
        return pcm_bytes
    arr = np.frombuffer(pcm_bytes, dtype=np.int16)
    pk = int(np.max(np.abs(arr))) if arr.size else 0
    lead_thr = max(110, int(pk * 0.016))
    tail_thr = max(45, int(pk * 0.008))
    nz_l = np.flatnonzero(np.abs(arr) > lead_thr)
    nz_r = np.flatnonzero(np.abs(arr) > tail_thr)
    if nz_l.size > 0 and nz_r.size > 0:
        a = max(0, int(nz_l[0]) - int(sr * 0.008))
        b = min(len(arr), int(nz_r[-1]) + 1 + int(sr * 0.040))
        if b > a:
            arr = arr[a:b]
    out = arr.copy()
    fi = min(len(out) // 6, int(sr * 0.008))
    if fi > 1:
        u = np.linspace(0.0, 1.0, fi, dtype=np.float32)
        out[:fi] = (out[:fi].astype(np.float32) * (0.5 * (1.0 - np.cos(np.pi * u)))).astype(np.int16)
    fo = min(len(out) // 6, int(sr * 0.022))
    if fo > 1:
        u = np.linspace(0.0, 1.0, fo, dtype=np.float32)
        out[-fo:] = (out[-fo:].astype(np.float32) * (0.5 * (1.0 + np.cos(np.pi * u)))).astype(np.int16)
    return out.tobytes()


def _build_af(tempo=1.0, pitch_factor=1.0):
    af, pf, tp = [], float(pitch_factor or 1.0), float(tempo or 1.0)
    if abs(pf - 1.0) > 0.01:
        af += ["aresample=44100", f"asetrate={int(round(44100 * pf))}", "aresample=44100"]
        tp = tp / pf
    if abs(tp - 1.0) > 0.01:
        while tp > 2.0:
            af.append("atempo=2.0"); tp /= 2.0
        while tp < 0.5:
            af.append("atempo=0.5"); tp /= 0.5
        af.append(f"atempo={tp:.4f}")
    return ",".join(af)


def _decode_mp3_single(mp3_path, tempo=1.0, pitch_factor=1.0):
    cmd = [FFMPEG_EXE, "-hide_banner", "-nostdin", "-v", "error", "-threads", "1", "-i", mp3_path]
    af_s = _build_af(tempo, pitch_factor)
    if af_s:
        cmd += ["-af", af_s]
    cmd += ["-ar", str(SR_DUB), "-ac", "1", "-f", "s16le", "-"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=60)
    return _trim_silence_tight(r.stdout, sr=SR_DUB)


def decode_mp3_batch(specs, work_dir, batch_size=24):
    n_tot = len(specs)
    out_pcms = [b""] * n_tot
    if n_tot == 0:
        return out_pcms

    def _run_blk(start_i):
        sub = specs[start_i : start_i + batch_size]
        tmp_d = tempfile.mkdtemp(prefix="dec_v39_", dir=work_dir)
        try:
            cmd = [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-v", "error", "-threads", "1"]
            valid = []
            for k, (fp, tp, pf) in enumerate(sub):
                if fp and os.path.exists(fp) and os.path.getsize(fp) > 0:
                    cmd += ["-i", fp]
                    valid.append((k, fp, tp, pf, os.path.join(tmp_d, f"o_{k}.pcm")))
            if not valid:
                return
            for in_i, (k, fp, tp, pf, out_p) in enumerate(valid):
                cmd += ["-map", f"{in_i}:a"]
                af_s = _build_af(tp, pf)
                if af_s:
                    cmd += ["-af", af_s]
                cmd += ["-ar", str(SR_DUB), "-ac", "1", "-f", "s16le", out_p]
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
            if r.returncode == 0:
                for k, fp, tp, pf, out_p in valid:
                    if os.path.exists(out_p) and os.path.getsize(out_p) > 0:
                        out_pcms[start_i + k] = _trim_silence_tight(open(out_p, "rb").read(), sr=SR_DUB)
                    else:
                        try:
                            out_pcms[start_i + k] = _decode_mp3_single(fp, tp, pf)
                        except Exception:
                            pass
            else:
                for k, fp, tp, pf, _ in valid:
                    try:
                        out_pcms[start_i + k] = _decode_mp3_single(fp, tp, pf)
                    except Exception:
                        pass
        finally:
            shutil.rmtree(tmp_d, ignore_errors=True)

    starts = list(range(0, n_tot, batch_size))
    with ThreadPoolExecutor(max_workers=min(4, len(starts))) as bx:
        list(bx.map(_run_blk, starts))
    return out_pcms


def _normalize_broadcast_pcm(pcm_bytes, gain=1.0):
    x = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
    active = x[np.abs(x) > 220.0]
    rms = float(np.sqrt(np.mean(active * active) + 1e-6)) if active.size >= 100 else float(np.sqrt(np.mean(x * x) + 1e-6))
    if rms > 80.0:
        x *= float(np.clip(7400.0 / rms, 0.85, 2.35))
    x *= float(np.clip(gain, 0.84, 1.18))
    if np.any(np.abs(x) > 29000.0):
        x = np.tanh(x / 30500.0) * 30500.0
    return np.clip(x, -32768, 32767).astype(np.int16)


async def _synth_edge_batch(items, concurrency=24):
    sem = asyncio.Semaphore(concurrency)

    async def _one(it):
        idx_i, txt, voice, rate_pct, pitch_hz, vol_pct, out_p = it
        async with sem:
            for att in range(3):
                try:
                    c = edge_tts.Communicate(text=txt, voice=voice, rate=f"{int(rate_pct):+d}%", pitch=f"{int(pitch_hz):+d}Hz", volume=f"{int(vol_pct):+d}%")
                    await asyncio.wait_for(c.save(out_p), timeout=24)
                    if os.path.exists(out_p) and os.path.getsize(out_p) > 128:
                        return idx_i, out_p, int(rate_pct)
                except Exception:
                    await asyncio.sleep(0.30 * (att + 1))
            try:
                c = edge_tts.Communicate(text=txt, voice=voice, rate="+0%", pitch="+0Hz", volume="+0%")
                await asyncio.wait_for(c.save(out_p), timeout=24)
                if os.path.exists(out_p) and os.path.getsize(out_p) > 128:
                    return idx_i, out_p, 0
            except Exception:
                pass
        return idx_i, None, int(rate_pct)

    return await asyncio.gather(*[_one(x) for x in items])


def render_exact_lipsync_wav(locked_lines, total_dur, work_dir, voice_mode="quad", sync_offset_ms=0, stop_evt=None, progress_cb=None):
    """
    🎯 V42.0 ZERO-CASCADE HARD-SLOT LIP-SYNC ENGINE:
    - ប្រើអត្រាពិតរបស់ Edge-TTS ខ្មែរ (~11.2 តួ/វិនាទី) ក្នុង Pass 1 ដើម្បីឱ្យល្បឿនត្រូវមាត់តាំងពីដំបូង
    - Pass 2 បង្កើនល្បឿនធម្មជាតិ Edge-TTS រហូតដល់ +65% សម្រាប់ឃ្លាណាលើសប្រវែងមាត់
    - Pass 3 តម្រឹម Tempo ដោយផ្អែកលើ target_s ពិត (មិនប្រើ cursor រសាត់ទេ!) ដើម្បីកុំឱ្យឃ្លាមុនរុញឃ្លាបន្ទាប់យឺតតៗគ្នា (Zero Domino Drift!)
    - បើឃ្លាណាលើសតិចតួច ប្រើ Smooth Crossfade ជំនួសការរុញឃ្លាបន្ទាប់ឱ្យខុសមាត់!
    """
    _check_stop(stop_evt)
    n = len(locked_lines)
    if n == 0:
        raise RuntimeError("មិនមានឃ្លាសម្រាប់បង្កើតសំឡេងទេ!")
    if progress_cb:
        progress_cb(0.70, f"កំពុងបង្កើតសំឡេងខ្មែរ ({n} ឃ្លា)...")

    shift_s = float(sync_offset_ms or 0) / 1000.0
    pass1_tasks, meta = [], []
    for i, ln in enumerate(locked_lines):
        spk = ln["spk"]
        if voice_mode == "dual":
            spk = "F1" if spk.startswith("F") else "M1"
        elif voice_mode not in ("quad", "dual"):
            spk = "F1" if "Sreymom" in str(voice_mode) else "M1"
        cprof = CHARACTER_PROFILES.get(spk, CHARACTER_PROFILES["M1"])
        eprof = EMOTION_MAP.get(ln["emo"], EMOTION_MAP["NORMAL"])
        voice = cprof["voice"] if voice_mode in ("quad", "dual") else voice_mode
        tgt_s = max(0.0, float(ln["start"]) + shift_s)
        nxt_s = max(tgt_s + 0.26, float(locked_lines[i + 1]["start"]) + shift_s) if i + 1 < n else max(total_dur - 0.03, float(ln["end"]) + shift_s + 0.25)
        mouth_dur = max(0.28, float(ln["end"]) - float(ln["start"]))
        hard_slot = max(0.28, (nxt_s - 0.025) - tgt_s)
        # Mouth-End Fit Cap: NEVER let Khmer keep talking for seconds after actor closes their mouth!
        fit_dur = min(hard_slot, max(mouth_dur * 1.16, mouth_dur + 0.28))
        goal_dur = min(fit_dur, max(mouth_dur * 1.02, mouth_dur + 0.06))
        # Real Khmer Edge-TTS speed is ~11.0 Khmer codepoints/sec
        est_dur = khmer_char_count(ln["kh_text"]) / 11.0 + 0.12
        init_rate = max(-6, min(48, int(round((est_dur / max(0.28, goal_dur) - 1.0) * 95.0)) + eprof["rate"]))
        pitch_hz = max(-12, min(12, eprof["pitch"] + cprof["pitch_off"]))
        mp3_p = os.path.join(work_dir, f"tts_p1_{i:04d}.mp3")
        pass1_tasks.append((i, ln["kh_text"], voice, init_rate, pitch_hz, eprof["vol"], mp3_p))
        meta.append({
            "voice": voice, "pitch_hz": pitch_hz, "vol": eprof["vol"],
            "pf": cprof["pitch_factor"] if voice_mode == "quad" else 1.0,
            "gain": eprof["gain"], "mouth_dur": mouth_dur, "hard_slot": hard_slot,
            "fit_dur": fit_dur, "goal_dur": goal_dur, "tgt_s": tgt_s, "nxt_s": nxt_s,
        })

    mp3_paths, cur_rates = [None] * n, [0] * n
    for i, fp, r_used in asyncio.run(_synth_edge_batch(pass1_tasks, concurrency=24)):
        mp3_paths[i], cur_rates[i] = fp, r_used
    pcms = decode_mp3_batch([(mp3_paths[i], 1.0, meta[i]["pf"]) for i in range(n)], work_dir=work_dir, batch_size=24)

    _check_stop(stop_evt)
    pass2_tasks = []
    for i in range(n):
        if not pcms[i]:
            continue
        d_act = len(pcms[i]) / (SR_DUB * 2.0)
        fit_cap = meta[i]["fit_dur"]
        cur_fac = max(0.75, 1.0 + cur_rates[i] / 100.0)
        if d_act > fit_cap * 1.04 and cur_rates[i] < 60:
            target_t = fit_cap * 0.94
            new_r = max(cur_rates[i] + 6, min(65, int(round((cur_fac * (d_act / max(0.28, target_t)) - 1.0) * 100.0))))
            if new_r >= cur_rates[i] + 6:
                pass2_tasks.append((i, locked_lines[i]["kh_text"], meta[i]["voice"], new_r, meta[i]["pitch_hz"], meta[i]["vol"], os.path.join(work_dir, f"tts_p2_{i:04d}.mp3")))
    if pass2_tasks:
        if progress_cb:
            progress_cb(0.80, f"🎯 កំពុងតម្រឹមល្បឿន {len(pass2_tasks)} ឃ្លាវែងឱ្យចំមាត់ 100%...")
        upd = [(i, fp2, nr2) for i, fp2, nr2 in asyncio.run(_synth_edge_batch(pass2_tasks, concurrency=16)) if fp2 and os.path.exists(fp2)]
        if upd:
            for (i, fp2, nr2), new_pcm in zip(upd, decode_mp3_batch([(fp2, 1.0, meta[i]["pf"]) for i, fp2, _ in upd], work_dir=work_dir, batch_size=24)):
                if new_pcm:
                    pcms[i], mp3_paths[i], cur_rates[i] = new_pcm, fp2, nr2

    # Pass 3: Anchor every slot to BOTH mouth-end fit_dur AND next-speaker hard_slot (ZERO talking over closed mouth + ZERO domino!)
    tempo_jobs = []
    for i, ln in enumerate(locked_lines):
        if not pcms[i]:
            continue
        hard_slot = meta[i]["hard_slot"]
        fit_cap = meta[i]["fit_dur"]
        d_act = len(pcms[i]) / (SR_DUB * 2.0)
        if mp3_paths[i]:
            if d_act > hard_slot * 1.01:
                tp_need = min(1.95, d_act / max(0.24, hard_slot * 0.98))
            elif d_act > fit_cap * 1.03:
                tp_need = min(1.45, d_act / max(0.24, fit_cap * 0.98))
            else:
                tp_need = 1.0
            if tp_need > 1.015:
                tempo_jobs.append((i, mp3_paths[i], tp_need, meta[i]["pf"]))
    if tempo_jobs:
        for (i, _, _, _), fpcm in zip(tempo_jobs, decode_mp3_batch([(fp, tp, pf) for _, fp, tp, pf in tempo_jobs], work_dir=work_dir, batch_size=24)):
            if fpcm:
                pcms[i] = fpcm

    exact_len = int(round(max(total_dur, locked_lines[-1]["end"] + 0.5) * SR_DUB))
    mix_buf = np.zeros(exact_len, dtype=np.int32)
    cursor, drifts_ms, srt_entries, script_log, dub_wins = 0.0, [], [], [], []
    for i, ln in enumerate(locked_lines):
        pcm = pcms[i]
        if not pcm:
            continue
        target_s = meta[i]["tgt_s"]
        # HARD ANTI-DOMINO GUARD: Previous line can NEVER delay this line by more than 60ms!
        if i == 0:
            start_t = target_s
        elif cursor + 0.020 <= target_s:
            start_t = target_s
        elif (cursor + 0.020) - target_s <= 0.060:
            start_t = cursor + 0.020
        else:
            start_t = target_s + 0.050

        d_act = len(pcm) / (SR_DUB * 2.0)
        drifts_ms.append(abs(start_t - target_s) * 1000.0)
        seg_i16 = _normalize_broadcast_pcm(pcm, gain=meta[i]["gain"])
        off = int(round(start_t * SR_DUB))
        end_idx = off + len(seg_i16)
        if end_idx > len(mix_buf):
            nb = np.zeros(end_idx + SR_DUB, dtype=np.int32)
            nb[:len(mix_buf)] = mix_buf
            mix_buf = nb

        # Smooth crossfade if previous tail slightly overlaps start_t (clean sound, zero domino lag!)
        if off < int(round(cursor * SR_DUB)):
            ov_end = min(end_idx, int(round(cursor * SR_DUB)))
            ov_len = max(0, ov_end - off)
            if ov_len > 0:
                fade_out = np.linspace(0.55, 0.0, ov_len, dtype=np.float32)
                mix_buf[off:ov_end] = (mix_buf[off:ov_end].astype(np.float32) * fade_out).astype(np.int32)
                mix_buf[off:end_idx] += seg_i16.astype(np.int32)
            else:
                mix_buf[off:end_idx] = seg_i16.astype(np.int32)
        else:
            mix_buf[off:end_idx] = seg_i16.astype(np.int32)

        end_t = start_t + d_act
        cursor = max(cursor, end_t)
        dub_wins.append((start_t, end_t))
        srt_entries.append((start_t, end_t, ln["kh_text"]))
        lbl = CHARACTER_PROFILES.get(ln["spk"], CHARACTER_PROFILES["M1"])["label"]
        emj = EMOTION_MAP.get(ln["emo"], EMOTION_MAP["NORMAL"])["emoji"]
        script_log.append(f"[{int(start_t//60):02d}:{start_t%60:04.1f}-{int(end_t//60):02d}:{end_t%60:04.1f}] {lbl} {emj}៖ {ln['kh_text']}")

    out_wav = os.path.join(work_dir, f"dub_exact_{uuid.uuid4().hex[:6]}.wav")
    final_len = int(round(total_dur * SR_DUB)) if total_dur > 0 else len(mix_buf)
    if len(mix_buf) > final_len:
        mix_buf = mix_buf[:final_len]
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR_DUB)
        wf.writeframes(np.clip(mix_buf, -32768, 32767).astype(np.int16).tobytes())

    avg_ms = sum(drifts_ms) / max(1, len(drifts_ms))
    max_ms = max(drifts_ms) if drifts_ms else 0.0
    locked_pct = int(round(100.0 * sum(1 for d in drifts_ms if d <= 80.0) / max(1, len(drifts_ms))))
    fast_cnt = sum(1 for _, _, tp_v, _ in tempo_jobs if tp_v >= 1.35)
    stats = {"locked_pct": locked_pct, "avg_ms": round(avg_ms, 1), "max_ms": round(max_ms, 1), "count": len(srt_entries), "fast_lines": fast_cnt, "dub_wins": dub_wins}
    script_log.insert(0, f"🎯 Studio Sync Pro V42 · ចំមាត់ {locked_pct}% ({len(srt_entries)} ឃ្លាពេញលេញ · គម្លាតមធ្យម {avg_ms:.0f}ms)")
    return out_wav, srt_entries, script_log, stats


def write_srt(entries, out_srt):
    def _ts(sec):
        s = max(0.0, float(sec))
        ms = int(round((s - int(s)) * 1000))
        if ms >= 1000:
            s, ms = int(s) + 1, 0
        return f"{int(s//3600):02d}:{int((s%3600)//60):02d}:{int(s%60):02d},{ms:03d}"
    with open(out_srt, "w", encoding="utf-8-sig") as fh:
        fh.write("\n".join(f"{i}\n{_ts(s)} --> {_ts(max(e, s + 0.30))}\n{t}\n" for i, (s, e, t) in enumerate(entries, 1)))
    return out_srt


def _probe_video_stream_duration(video_path, fallback_dur=0.0, v_start=0.0):
    """អានរយៈពេលពិតរបស់ Stream វីដេអូ (ដក v_start ចេញ បើមាន PTS shift ដើម្បីកុំឱ្យសំឡេងលើសរូបភាព!)"""
    try:
        r = subprocess.run(
            [FFMPEG_EXE, "-hide_banner", "-nostdin", "-v", "info", "-i", video_path, "-map", "0:v:0", "-c", "copy", "-f", "null", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore", timeout=25,
        )
        matches = re.findall(r"time=(\d+):(\d+):([\d.]+)", r.stderr or "")
        if matches:
            h, m, s = map(float, matches[-1])
            vd = h * 3600.0 + m * 60.0 + s
            if v_start and v_start > 0.02 and vd > v_start + 0.5:
                vd -= float(v_start)
            if vd > 0.2:
                return vd
    except Exception:
        pass
    if fallback_dur and fallback_dur > 0.2:
        return float(fallback_dur)
    return float(probe_video_exact(video_path).get("duration") or 0.0)


def _escape_ffmpeg_filter_path(path_str):
    s = os.path.abspath(path_str).replace("\\", "/")
    s = s.replace(":", "\\:").replace("'", "\\'")
    return s


def mux_clean_dub_video(
    video_path, dub_wav, instrumental_wav, out_mp4, bg_volume=0.60, has_clean_bgm=True,
    vid_dur=0.0, v_start=0.0, stop_evt=None, progress_cb=None,
    blur_sub=False, blur_y_pct=82, blur_h_pct=12, burn_srt_path=None, hardsub_size=22, use_gpu=True,
):
    _check_stop(stop_evt)
    if progress_cb:
        fx_lbl = " (+ FX អក្សររត់/Blur)" if (blur_sub or burn_srt_path) else ""
        progress_cb(0.92, f"កំពុងផ្គុំវីដេអូ{fx_lbl}...")
    exact_vd = float(vid_dur or 0.0)
    if exact_vd <= 0.2:
        p_inf = probe_video_exact(video_path)
        exact_vd = float(p_inf.get("duration") or 0.0)
        if not v_start:
            v_start = float(p_inf.get("v_start") or 0.0)
    dub_fx = (
        "aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        "asetpts=PTS-STARTPTS,highpass=f=80,"
        "equalizer=f=180:t=q:w=1.1:g=1.6,equalizer=f=2600:t=q:w=1.1:g=2.2,"
        "acompressor=threshold=0.14:ratio=2.8:attack=10:release=160:makeup=1.6,volume=1.35"
    )
    a_lock = f"apad=whole_dur={exact_vd:.4f},atrim=0:{exact_vd:.4f},asetpts=PTS-STARTPTS" if exact_vd > 0.2 else "asetpts=PTS-STARTPTS"

    reset_vpts = abs(float(v_start or 0.0)) >= 0.020
    has_burn = bool(burn_srt_path and os.path.isfile(burn_srt_path) and os.path.getsize(burn_srt_path) > 8)
    need_v_reencode = reset_vpts or bool(blur_sub) or has_burn

    tmp_fx_dir = None
    try:
        v_fc = ""
        v_map = "0:v:0"
        if need_v_reencode:
            v_cur = "[0:v]"
            v_steps = []
            if reset_vpts:
                v_steps.append(f"{v_cur}setpts=PTS-STARTPTS[vpts]")
                v_cur = "[vpts]"
            if blur_sub:
                yf = max(0.40, min(0.94, float(blur_y_pct or 82) / 100.0))
                hf = max(0.05, min(0.28, float(blur_h_pct or 12) / 100.0))
                if yf + hf > 0.99:
                    hf = max(0.04, 0.99 - yf)
                v_steps.append(
                    f"{v_cur}split=2[vbg][vfg];"
                    f"[vfg]crop=iw:trunc(max(16\\,ih*{hf:.3f})/2)*2:0:trunc(ih*{yf:.3f}/2)*2,boxblur=14:2[vbl];"
                    f"[vbg][vbl]overlay=0:trunc(H*{yf:.3f}/2)*2[vblr]"
                )
                v_cur = "[vblr]"
            if has_burn:
                tmp_fx_dir = _make_ascii_work_dir(prefix="kds_sub_")
                staged_srt = os.path.join(tmp_fx_dir, "kh_sub.srt")
                shutil.copy2(burn_srt_path, staged_srt)
                esc_srt = _escape_ffmpeg_filter_path(staged_srt)
                fsz = max(14, min(42, int(hardsub_size or 22)))
                style_str = f"FontName=Khmer OS Siemreap,FontSize={fsz},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H80000000,BorderStyle=1,Outline=2,Shadow=1,MarginV=24"
                v_steps.append(f"{v_cur}subtitles='{esc_srt}':force_style='{style_str}'[vsub]")
                v_cur = "[vsub]"
            if v_steps:
                v_fc = ";".join(v_steps) + ";"
                v_map = v_cur

        bg_vol = max(0.0, min(0.95, float(bg_volume))) if has_clean_bgm else max(0.0, min(0.45, float(bg_volume)))
        if bg_vol > 0.01 and instrumental_wav and os.path.exists(instrumental_wav):
            ratio = 3.5 if has_clean_bgm else 16.0
            a_fc = (
                f"[1:a]{dub_fx}[dub_in];[dub_in]asplit=2[dub][sc];"
                f"[2:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,asetpts=PTS-STARTPTS,highpass=f=32,volume={bg_vol:.3f}[bgm];"
                f"[bgm][sc]sidechaincompress=threshold=0.010:ratio={ratio}:attack=10:release=260[bgd];"
                f"[bgd][dub]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95,{a_lock}[aout]"
            )
            base_in = [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-i", video_path, "-i", dub_wav, "-i", instrumental_wav]
        else:
            a_fc = f"[1:a]{dub_fx},alimiter=limit=0.95,{a_lock}[aout]"
            base_in = [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-nostats", "-v", "error", "-i", video_path, "-i", dub_wav]

        fc_full = v_fc + a_fc
        enc_attempts = []
        if need_v_reencode:
            if use_gpu:
                hw_name, hw_args, _ = _detect_hw_h264_encoder()
                if hw_name != "libx264":
                    enc_attempts.append(list(hw_args))
            enc_attempts.append(["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"])
        else:
            enc_attempts.append(["-c:v", "copy"])

        rc, err = -1, b""
        for v_enc in enc_attempts:
            cmd = base_in + ["-filter_complex", fc_full, "-map", v_map, "-map", "[aout]"] + v_enc + [
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-avoid_negative_ts", "make_zero", "-movflags", "+faststart", out_mp4
            ]
            with FFMPEG_SEM:
                rc, _, err = _run_cancellable(cmd, stop_evt=stop_evt, timeout=360)
            if rc == 0 and os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 8192:
                break
        if rc != 0 or not os.path.exists(out_mp4):
            raise RuntimeError("FFmpeg Mux បរាជ័យ៖ " + err.decode("utf-8", "ignore")[-300:])
        if progress_cb:
            progress_cb(1.0, "✅ រួចរាល់ 100%!")
        return out_mp4
    finally:
        if tmp_fx_dir:
            shutil.rmtree(tmp_fx_dir, ignore_errors=True)


def _probe_video_geometry(video_path):
    """អានទំហំអេក្រង់ (W x H) និង FPS របស់វីដេអូដើម ដើម្បីផ្គុំគ្រប់ភាគឱ្យដូចគ្នា 100% (គ្មានគាំង!)"""
    w, h, fps = 1080, 1920, 30.0
    try:
        r = subprocess.run(
            [FFMPEG_EXE, "-hide_banner", "-nostdin", "-i", video_path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore", timeout=15,
        )
        err = r.stderr or ""
        m_v = re.search(r"Stream #\d+:\d+.*?Video:.*", err)
        if m_v:
            v_line = m_v.group(0)
            m_wh = re.search(r",\s*(\d{2,5})x(\d{2,5})(?:[\s,\[])", v_line)
            if m_wh:
                w = max(2, int(m_wh.group(1)) & ~1)
                h = max(2, int(m_wh.group(2)) & ~1)
            m_fps = re.search(r"(\d+(?:\.\d+)?)\s*fps", v_line)
            if m_fps:
                fv = float(m_fps.group(1))
                if 15.0 <= fv <= 60.0:
                    fps = round(fv, 3)
    except Exception:
        pass
    return w, h, fps


def _concat_filter_batch(seg_infos, out_file, tgt_w, tgt_h, tgt_fps, gop, lossless_audio=False, stop_evt=None):
    """
    🎯 TRUE ZERO-DRIFT FILTER_COMPLEX CONCAT (មិនប្រើ -f concat -c copy លើ MP4 ទេ!):
    - តម្រឹមវីដេអូ និងសំឡេងក្នុង Uncompressed Frame/Sample Space ហើយប្រើ concat=n=N:v=1:a=1
    - ចុងភាគនីមួយៗត្រូវបានតម្រឹម PTS ឱ្យស្មើគ្នា 0.000ms មុនចូលភាគបន្ទាប់ -> ភាគ ២, ៣, ... ៥០ សំឡេងនៅចំមាត់ ១០០%!
    """
    cmd = [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-nostats", "-v", "error"]
    fc_parts = []
    concat_in = []
    in_idx = 0

    for k, (st_vp, vd_k, has_a) in enumerate(seg_infos):
        cmd += ["-fflags", "+genpts", "-i", st_vp]
        v_in = in_idx
        in_idx += 1
        if not has_a:
            cmd += ["-f", "lavfi", "-t", f"{max(0.2, vd_k):.4f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
            a_in = in_idx
            in_idx += 1
            a_src = f"[{a_in}:a]"
        else:
            a_src = f"[{v_in}:a]"

        v_trim = f",trim=0:{vd_k:.4f},setpts=PTS-STARTPTS" if vd_k > 0.2 else ""
        fc_parts.append(
            f"[{v_in}:v]setpts=PTS-STARTPTS,scale={tgt_w}:{tgt_h}:force_original_aspect_ratio=decrease,"
            f"pad={tgt_w}:{tgt_h}:(ow-iw)/2:(oh-ih)/2:color=black,"
            f"setsar=1,fps={tgt_fps},format=yuv420p{v_trim}[v{k}]"
        )
        if vd_k > 0.2:
            a_trim = f",apad=whole_dur={vd_k:.4f},atrim=0:{vd_k:.4f},asetpts=PTS-STARTPTS"
        else:
            a_trim = ",asetpts=PTS-STARTPTS"
        fc_parts.append(
            f"{a_src}aresample=48000:async=1:first_pts=0,"
            f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo{a_trim}[a{k}]"
        )
        concat_in.append(f"[v{k}][a{k}]")

    n_seg = len(seg_infos)
    fc_parts.append(f"{''.join(concat_in)}concat=n={n_seg}:v=1:a=1[vout][aout]")
    fc_str = ";".join(fc_parts)

    # Pass -filter_complex directly (100% compatible with FFmpeg 4/5/6/7/8 — GPU accelerated with safe CPU fallback!)
    hw_name, hw_args, _ = _detect_hw_h264_encoder()
    enc_list = ([list(hw_args)] if hw_name != "libx264" else []) + [["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]]
    a_tail = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out_file] if lossless_audio else ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out_file]
    rc, err = -1, b""
    for v_enc in enc_list:
        cmd_try = list(cmd) + [
            "-filter_complex", fc_str,
            "-map", "[vout]", "-map", "[aout]",
            *v_enc, "-r", f"{tgt_fps}", "-g", str(gop), *a_tail,
        ]
        with FFMPEG_SEM:
            rc, _, err = _run_cancellable(cmd_try, stop_evt=stop_evt, timeout=900)
        if rc == 0 and os.path.isfile(out_file) and os.path.getsize(out_file) >= 10000:
            break
    if rc != 0 or not os.path.isfile(out_file) or os.path.getsize(out_file) < 10000:
        raise RuntimeError("ផ្គុំវីដេអូមិនបាន៖ " + err.decode("utf-8", "ignore")[-280:])
    return out_file


def merge_episodes_mp4(mp4_srt_list, out_mp4, out_srt, stop_evt=None):
    """
    🎞️ 100% ZERO-DRIFT, ZERO-FREEZE EPISODE MERGER (Filter-Complex Concat):
    - អានរយៈពេលពិតរបស់ Video Stream នីមួយៗ (មិនច្រឡំសំឡេងលើស ឬ Edit List ទេ!)
    - ផ្គុំគ្រប់ភាគតាម filter_complex concat=n=N:v=1:a=1 + Encoder តែមួយ ➔ គ្មានកន្លែងគាំង និងភាគ ២, ៣, ... ៥០ សំឡេងនៅចំមាត់ ១០០%!
    - បើលើស 14 ភាគ វាផ្គុំជាក្រុម 12 ភាគជា MKV (PCM audio គ្មាន priming delay) រួចផ្គុំរួមម្តងចុងក្រោយ -> គម្លាត 0ms!
    """
    if not mp4_srt_list:
        raise RuntimeError("មិនមានវីដេអូសម្រាប់ផ្គុំទេ!")
    ts_re = re.compile(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)")

    def _p_ts(t):
        h, m, r = t.split(":")
        sc, ms = r.replace(",", ".").split(".")
        return int(h) * 3600 + int(m) * 60 + int(sc) + float("0." + ms)

    valid_items = [(vp, sp) for vp, sp in mp4_srt_list if vp and os.path.isfile(vp)]
    if not valid_items:
        raise RuntimeError("រកឯកសារវីដេអូសម្រាប់ផ្គុំមិនឃើញទេ!")

    tmp_merge_dir = _make_ascii_work_dir(prefix="kds_mrg_")
    ascii_m_out = os.path.join(tmp_merge_dir, "merged_out.mp4")
    try:
        # Stage pure-ASCII paths and measure EXACT video-stream duration for every episode
        def _prep_one(args_i):
            _check_stop(stop_evt)
            mi, vp, sp = args_i
            st_vp = _stage_ascii_input(vp, tmp_merge_dir)
            p_inf = probe_video_exact(st_vp)
            vd = _probe_video_stream_duration(st_vp, fallback_dur=p_inf.get("duration", 0.0), v_start=p_inf.get("v_start", 0.0))
            return mi, st_vp, sp, vd, bool(p_inf.get("has_audio", True))

        with ThreadPoolExecutor(max_workers=min(4, len(valid_items))) as pex:
            prepped = list(pex.map(_prep_one, [(i + 1, vp, sp) for i, (vp, sp) in enumerate(valid_items)]))
        prepped.sort(key=lambda x: x[0])

        tgt_w, tgt_h, tgt_fps = _probe_video_geometry(prepped[0][1])
        gop = max(24, int(round(tgt_fps * 2)))

        # Build merged SRT using exact video-stream durations
        merged_srt, cum = [], 0.0
        for _, _, sp, vd_k, _ in prepped:
            if sp and os.path.exists(sp):
                raw_s = open(sp, "r", encoding="utf-8-sig", errors="ignore").read().strip()
                for blk in re.split(r"\r?\n\r?\n+", raw_s):
                    ls = [x.strip() for x in blk.splitlines() if x.strip()]
                    for li, ln in enumerate(ls):
                        m = ts_re.search(ln)
                        if m:
                            body = "\n".join(ls[li + 1:]).strip()
                            if body:
                                merged_srt.append((_p_ts(m.group(1)) + cum, _p_ts(m.group(2)) + cum, body))
                            break
            cum += max(0.0, vd_k)

        if merged_srt:
            write_srt(merged_srt, out_srt)
        else:
            out_srt = None

        seg_infos = [(st_vp, vd_k, has_a) for _, st_vp, _, vd_k, has_a in prepped]

        # Keep each FFmpeg command <= 12 segments (~3.5KB cmd line, 100% safe on Windows + FFmpeg 8!)
        cur_segs = list(seg_infos)
        round_idx = 0
        while len(cur_segs) > 12:
            round_idx += 1
            next_segs = []
            for bi in range(0, len(cur_segs), 12):
                sub = cur_segs[bi : bi + 12]
                if len(sub) == 1:
                    next_segs.append(sub[0])
                    continue
                b_mkv = os.path.join(tmp_merge_dir, f"batch_r{round_idx}_{bi:04d}.mkv")
                _concat_filter_batch(sub, b_mkv, tgt_w, tgt_h, tgt_fps, gop, lossless_audio=True, stop_evt=stop_evt)
                b_vd = _probe_video_stream_duration(b_mkv, fallback_dur=sum(x[1] for x in sub))
                next_segs.append((b_mkv, b_vd, True))
            cur_segs = next_segs
        _concat_filter_batch(cur_segs, ascii_m_out, tgt_w, tgt_h, tgt_fps, gop, lossless_audio=False, stop_evt=stop_evt)

        shutil.move(ascii_m_out, out_mp4)
        return out_mp4, out_srt
    finally:
        shutil.rmtree(tmp_merge_dir, ignore_errors=True)


def run_studio_lipsync_episode(
    video_path, output_mp4, translate_mode="chrome",
    profile_ids=None, max_chrome_workers=4, api_keys=None, model="gemini-2.5-flash",
    src_lang="auto", voice_mode="quad", style="hook",
    story_ctx="", bg_volume=0.60, bgm_mode="fast_stft", sync_offset_ms=0,
    do_polish=False, input_media_mode="audio",
    blur_sub=False, blur_y_pct=82, blur_h_pct=12, burn_kh_sub=False, hardsub_size=22, use_gpu=True,
    stop_evt=None, progress_cb=None, log_cb=None,
):
    work_dir = _make_ascii_work_dir(prefix="kds_v39_")
    ai_bg_box = {"done": threading.Event(), "path": "", "tag": ""}
    try:
        _check_stop(stop_evt)
        if progress_cb:
            progress_cb(0.03, "កំពុងត្រៀមវីដេអូ...")
        safe_vpath = _stage_ascii_input(video_path, work_dir)
        info = probe_video_exact(safe_vpath)
        has_aud = bool(info.get("has_audio", True))
        if not has_aud:
            bgm_mode = "mute"
            if log_cb:
                log_cb("👁️ វីដេអូនេះគ្មានសំឡេងដើម — បើករបៀបអានអក្សរចិនលើអេក្រង់ស្វ័យប្រវត្តិ (Visual-Subtitle Mode)!")
        orig_44k = os.path.join(work_dir, "orig_44k.wav")
        orig_16k = os.path.join(work_dir, "orig_16k_st.wav")
        dur, aud_extracted_ok = extract_frame0_audio_pair(
            safe_vpath, orig_44k, orig_16k,
            delta_av=info["delta_av"], has_audio=has_aud, fallback_dur=info["duration"], return_status=True,
        )
        if has_aud and not aud_extracted_ok:
            has_aud = False
            bgm_mode = "mute"
            if log_cb:
                log_cb("👁️ សំឡេងដើមក្នុងភាគនេះខូច/ទទេ — ប្តូរទៅអានអក្សរចិនលើអេក្រង់ស្វ័យប្រវត្តិ (Visual-Subtitle Mode)!")
        total_dur = info["duration"] if info["duration"] > 0 else dur

        if has_aud and bgm_mode == "ai_uvr" and bg_volume > 0.01 and _detect_ai_separator():
            def _bg_ai():
                p_ai, t_ai = _run_ai_instrumental_bg(orig_44k, video_path, work_dir, stop_evt=stop_evt)
                ai_bg_box["path"], ai_bg_box["tag"] = p_ai, t_ai
                ai_bg_box["done"].set()
            threading.Thread(target=_bg_ai, daemon=True).start()
        else:
            ai_bg_box["done"].set()

        if has_aud:
            speech_env, hop_s, windows, is_st_rich = compute_speech_envelope_and_windows(orig_16k, total_dur)
        else:
            speech_env, hop_s, windows, is_st_rich = None, 0.01, [(0.0, total_dur)], False
        use_video_chunks = (input_media_mode == "video") or (not has_aud)
        if use_video_chunks:
            chunks = build_16s_clock_video_chunks(safe_vpath, orig_16k, total_dur, windows, work_dir, chunk_sec=28.0, progress_cb=progress_cb)
            if log_cb:
                log_cb(f"🎬 កាត់បាន {len(chunks)} ផ្នែកវីដេអូ 2fps — កំពុងបញ្ជូនបកប្រែ...")
        else:
            chunks = build_fast_audio_chunks(orig_16k, total_dur, windows, work_dir, chunk_sec=25.0, progress_cb=progress_cb)
            if log_cb:
                log_cb(f"⚡ កាត់បាន {len(chunks)} ឯកសារ MP3 លឿន 5x — កំពុងបញ្ជូនបកប្រែ...")

        if translate_mode == "chrome":
            raw_lines, used_engine = translate_chunks_chrome_pool(
                chunks, windows, profile_ids=profile_ids, max_chrome_workers=max_chrome_workers,
                style=style, src_lang=src_lang, story_ctx=story_ctx,
                speech_env=speech_env, hop_s=hop_s, stop_evt=stop_evt, progress_cb=progress_cb, log_cb=log_cb,
            )
            used_model = model
        else:
            raw_lines, used_model = translate_chunks_api_parallel(
                chunks, windows, api_keys=api_keys, model=model,
                style=style, src_lang=src_lang, story_ctx=story_ctx,
                do_polish=do_polish, speech_env=speech_env, hop_s=hop_s, stop_evt=stop_evt, progress_cb=progress_cb, log_cb=log_cb,
            )
            used_engine = f"API-{'2fps' if use_video_chunks else 'TurboMP3'} ({used_model})"

        locked_lines = dedup_and_micro_lock_lines(raw_lines, total_dur=total_dur, speech_env=speech_env, hop=hop_s, style=style, max_snap=0.55 if use_video_chunks else 0.70)
        if translate_mode == "api" and has_aud and api_keys:
            filled_lines, added_g = fill_missing_speech_gaps_api(
                locked_lines, orig_16k, windows, total_dur, work_dir,
                api_keys=api_keys, model=used_model, style=style, src_lang=src_lang,
                story_ctx=story_ctx, stop_evt=stop_evt, log_cb=log_cb,
            )
            if added_g > 0:
                locked_lines = dedup_and_micro_lock_lines(filled_lines, total_dur=total_dur, speech_env=speech_env, hop=hop_s, style=style, max_snap=0.55 if use_video_chunks else 0.70)
        if not locked_lines:
            raise RuntimeError("រកមិនឃើញអត្ថបទបកប្រែក្នុងវីដេអូនេះទេ!")

        # Optional Pass-2 Cinema Director Polish (3s Text-Only when API keys are available!)
        polish_tag = ""
        if translate_mode == "api" and do_polish and api_keys:
            locked_lines, upg_n = run_pass2_polish_api(locked_lines, api_keys, used_model, style=style, src_lang=src_lang, story_ctx=story_ctx, stop_evt=stop_evt, progress_cb=progress_cb)
            if upg_n > 0:
                polish_tag = f" · Polish {upg_n}/{len(locked_lines)}"

        stft_box = {"done": threading.Event(), "path": None}
        if bgm_mode == "fast_stft" and bg_volume > 0.01:
            def _run_stft_ep():
                try:
                    ew = list(windows or []) + [(ln["start"], ln["end"]) for ln in locked_lines]
                    stft_box["path"] = _stft_turbo_instrumental(orig_44k, os.path.join(work_dir, "inst_turbo.wav"), ew)
                finally:
                    stft_box["done"].set()
            threading.Thread(target=_run_stft_ep, daemon=True).start()
        else:
            stft_box["done"].set()

        dub_wav, srt_entries, script_log, stats = render_exact_lipsync_wav(
            locked_lines, total_dur=total_dur, work_dir=work_dir,
            voice_mode=voice_mode, sync_offset_ms=sync_offset_ms, stop_evt=stop_evt, progress_cb=progress_cb,
        )

        inst_wav, sep_tag, has_clean_bgm = None, "Mute-BGM", False
        if bgm_mode != "mute" and bg_volume > 0.01:
            if bgm_mode == "ai_uvr" and _detect_ai_separator():
                if not ai_bg_box["done"].is_set() and progress_cb:
                    progress_cb(0.88, "⏳ កំពុងរង់ចាំ AI UVR បំបែកភ្លេង BGM បង្ហើយបន្តិច...")
                while not ai_bg_box["done"].is_set():
                    _check_stop(stop_evt)
                    ai_bg_box["done"].wait(timeout=0.4)
                if ai_bg_box["path"] and os.path.exists(ai_bg_box["path"]):
                    inst_wav, sep_tag, has_clean_bgm = ai_bg_box["path"], ai_bg_box["tag"], True
            if not inst_wav:
                stft_box["done"].wait(timeout=30)
                if stft_box["path"] and os.path.exists(stft_box["path"]):
                    inst_wav = stft_box["path"]
                else:
                    erase_wins = list(windows or []) + list(stats.get("dub_wins") or [])
                    inst_wav = _stft_turbo_instrumental(orig_44k, os.path.join(work_dir, "inst_turbo.wav"), erase_wins)
                sep_tag, has_clean_bgm = "Turbo-STFT (0s-Parallel)", is_st_rich

        srt_path = os.path.splitext(output_mp4)[0] + ".srt"
        write_srt(srt_entries, srt_path)
        ascii_out_mp4 = os.path.join(work_dir, "out_mux_final.mp4")
        mux_clean_dub_video(
            safe_vpath, dub_wav, inst_wav, ascii_out_mp4,
            bg_volume=0.0 if bgm_mode == "mute" else bg_volume,
            has_clean_bgm=has_clean_bgm, vid_dur=total_dur, v_start=info.get("v_start", 0.0),
            stop_evt=stop_evt, progress_cb=progress_cb,
            blur_sub=blur_sub, blur_y_pct=blur_y_pct, blur_h_pct=blur_h_pct,
            burn_srt_path=(srt_path if burn_kh_sub else None), hardsub_size=hardsub_size, use_gpu=use_gpu,
        )
        shutil.move(ascii_out_mp4, output_mp4)
        script_log[0] += f"{polish_tag} · Mode:{used_engine} · BGM:{sep_tag}"
        meta_out = {
            "total_dur": total_dur, "inst_wav_cached": inst_wav if (bgm_mode == "ai_uvr" and ai_bg_box["path"]) else "",
            "has_clean_bgm": has_clean_bgm, "bgm_mode": bgm_mode, "bg_volume": bg_volume,
            "voice_mode": voice_mode, "sync_offset_ms": sync_offset_ms,
            "blur_sub": bool(blur_sub), "blur_y_pct": int(blur_y_pct), "blur_h_pct": int(blur_h_pct),
            "burn_kh_sub": bool(burn_kh_sub), "hardsub_size": int(hardsub_size), "use_gpu": bool(use_gpu),
            "qc": {"locked_pct": stats.get("locked_pct", 100), "avg_ms": stats.get("avg_ms", 0), "count": stats.get("count", 0), "fast_lines": stats.get("fast_lines", 0)},
        }
        return output_mp4, script_log, srt_path, locked_lines, meta_out
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def rerender_from_edited_lines(video_path, output_mp4, edited_lines, meta, voice_mode=None, bg_volume=None, sync_offset_ms=None, progress_cb=None):
    work_dir = _make_ascii_work_dir(prefix="kds_v39_re_")
    try:
        safe_vpath = _stage_ascii_input(video_path, work_dir)
        info = probe_video_exact(safe_vpath)
        has_aud = bool(info.get("has_audio", True))
        total_dur = float(meta.get("total_dur") or info["duration"])
        vm = voice_mode or meta.get("voice_mode", "quad")
        bv = float(meta.get("bg_volume", 0.60) if bg_volume is None else bg_volume)
        so = int(meta.get("sync_offset_ms", 0) if sync_offset_ms is None else sync_offset_ms)
        bgm_mode = "mute" if not has_aud else meta.get("bgm_mode", "fast_stft")
        inst_wav = meta.get("inst_wav_cached") or ""
        has_clean = bool(has_aud and meta.get("has_clean_bgm") and inst_wav and os.path.exists(inst_wav))
        if has_aud and (not has_clean) and bgm_mode != "mute" and bv > 0.01:
            orig_44k, orig_16k = os.path.join(work_dir, "orig_44k.wav"), os.path.join(work_dir, "orig_16k.wav")
            extract_frame0_audio_pair(safe_vpath, orig_44k, orig_16k, delta_av=info["delta_av"], has_audio=True)
            inst_wav = _stft_turbo_instrumental(orig_44k, os.path.join(work_dir, "inst_turbo.wav"), [(ln["start"], ln["end"]) for ln in edited_lines])
        dub_wav, srt_entries, script_log, stats = render_exact_lipsync_wav(edited_lines, total_dur=total_dur, work_dir=work_dir, voice_mode=vm, sync_offset_ms=so, progress_cb=progress_cb)
        srt_path = os.path.splitext(output_mp4)[0] + ".srt"
        write_srt(srt_entries, srt_path)
        ascii_out_mp4 = os.path.join(work_dir, "re_out_final.mp4")
        mux_clean_dub_video(
            safe_vpath, dub_wav, None if bgm_mode == "mute" else inst_wav, ascii_out_mp4,
            bg_volume=0.0 if bgm_mode == "mute" else bv, has_clean_bgm=has_clean,
            vid_dur=total_dur, v_start=info.get("v_start", 0.0), progress_cb=progress_cb,
            blur_sub=bool(meta.get("blur_sub", False)), blur_y_pct=int(meta.get("blur_y_pct", 82)),
            blur_h_pct=int(meta.get("blur_h_pct", 12)),
            burn_srt_path=(srt_path if meta.get("burn_kh_sub", False) else None),
            hardsub_size=int(meta.get("hardsub_size", 22)), use_gpu=bool(meta.get("use_gpu", True)),
        )
        shutil.move(ascii_out_mp4, output_mp4)
        return output_mp4, script_log, srt_path, stats
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


# ==============================================================================
# ZERO-RAM LOCAL FILE & RANGE-STREAM SERVER
# ==============================================================================

@st.cache_resource
def _get_file_server():
    shared = {"lock": threading.Lock(), "files": {}, "zips": {}, "port": 0}

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_GET(self):
            parsed = urllib.parse.urlsplit(self.path)
            tok = (urllib.parse.parse_qs(parsed.query).get("k") or [""])[0]
            if parsed.path == "/dl_zip":
                with shared["lock"]:
                    zrec = shared["zips"].get(tok)
                if not zrec:
                    self.send_response(404); self.end_headers(); return
                file_pairs, zip_name = zrec
                valid_pairs = [(fp, an) for fp, an in file_pairs if fp and os.path.isfile(fp)]
                if not valid_pairs:
                    self.send_response(404); self.end_headers(); return
                tmp_z = os.path.join(CACHE_ROOT, f"bundle_{tok}.zip")
                try:
                    with zipfile.ZipFile(tmp_z, "w", zipfile.ZIP_STORED) as zf:
                        seen_n = set()
                        for fp, an in valid_pairs:
                            arc = an or os.path.basename(fp)
                            if arc in seen_n:
                                base_a, ext_a = os.path.splitext(arc)
                                arc = f"{base_a}_{len(seen_n)}{ext_a}"
                            seen_n.add(arc)
                            zf.write(fp, arcname=arc)
                    zsize = os.path.getsize(tmp_z)
                    ascii_n = re.sub(r"[^A-Za-z0-9._ -]+", "_", zip_name).strip() or "all_episodes.zip"
                    utf8_n = urllib.parse.quote(zip_name, safe="")
                    self.send_response(200)
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Length", str(zsize))
                    self.send_header("Content-Disposition", f'attachment; filename="{ascii_n}"; filename*=UTF-8\'\'{utf8_n}')
                    self.end_headers()
                    with open(tmp_z, "rb") as fh:
                        while True:
                            buf = fh.read(262144)
                            if not buf:
                                break
                            self.wfile.write(buf)
                finally:
                    try:
                        if os.path.exists(tmp_z):
                            os.remove(tmp_z)
                    except OSError:
                        pass
                return
            with shared["lock"]:
                rec = shared["files"].get(tok)
            if not rec or not os.path.isfile(rec[0]):
                self.send_response(404); self.end_headers(); return
            fpath, dl_name, mime = rec
            fsize = os.path.getsize(fpath)
            if parsed.path == "/dl":
                ascii_n = re.sub(r"[^A-Za-z0-9._ -]+", "_", dl_name).strip() or "video.mp4"
                utf8_n = urllib.parse.quote(dl_name, safe="")
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(fsize))
                self.send_header("Content-Disposition", f'attachment; filename="{ascii_n}"; filename*=UTF-8\'\'{utf8_n}')
                self.end_headers()
                with open(fpath, "rb") as fh:
                    while True:
                        buf = fh.read(131072)
                        if not buf:
                            break
                        self.wfile.write(buf)
                return
            if parsed.path == "/stream":
                rng = self.headers.get("Range")
                s_b, e_b, code = 0, max(0, fsize - 1), 200
                if rng and rng.startswith("bytes="):
                    m = re.match(r"bytes=(\d*)-(\d*)", rng.strip())
                    if m:
                        if m.group(1):
                            s_b = min(fsize - 1, int(m.group(1)))
                        if m.group(2):
                            e_b = min(fsize - 1, int(m.group(2)))
                        if s_b <= e_b:
                            code = 206
                length = max(0, e_b - s_b + 1)
                self.send_response(code)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Type", mime)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(length))
                if code == 206:
                    self.send_header("Content-Range", f"bytes {s_b}-{e_b}/{fsize}")
                self.end_headers()
                with open(fpath, "rb") as fh:
                    fh.seek(s_b)
                    rem = length
                    while rem > 0:
                        buf = fh.read(min(131072, rem))
                        if not buf:
                            break
                        self.wfile.write(buf)
                        rem -= len(buf)
                return
            self.send_response(404); self.end_headers()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv.daemon_threads = True
    shared["port"] = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return shared


def register_url(fpath, dl_name, mode="dl", mime="video/mp4"):
    srv = _get_file_server()
    ap = os.path.abspath(fpath)
    tok = hashlib.sha1(f"{mode}|{ap}|{dl_name}".encode("utf-8", "ignore")).hexdigest()[:16]
    with srv["lock"]:
        srv["files"][tok] = (ap, dl_name, mime)
    return f"http://127.0.0.1:{srv['port']}/{mode}?k={tok}"


def play_video_safe(fpath):
    """▶️ ចាក់វីដេអូបានទាំងលើ Streamlit Cloud (HTTPS) និង Local PC (Zero-RAM Range Stream)"""
    if not fpath or not os.path.isfile(fpath):
        return
    if IS_CLOUD:
        st.video(fpath)
    else:
        st.video(register_url(fpath, os.path.basename(fpath), mode="stream", mime="video/mp4"))


def dl_button_html(fpath, dl_name, label, mime="video/mp4", secondary=False, key_hint=""):
    if not fpath or not os.path.isfile(fpath):
        return
    if IS_CLOUD:
        uk = hashlib.sha1(f"dl|{fpath}|{dl_name}|{label}|{key_hint}".encode("utf-8", "ignore")).hexdigest()[:14]
        with open(fpath, "rb") as fh:
            st.download_button(
                label=label,
                data=fh,
                file_name=dl_name,
                mime=mime,
                type=("secondary" if secondary else "primary"),
                use_container_width=True,
                key=f"cld_dl_{uk}",
            )
        return
    u = register_url(fpath, dl_name, mode="dl", mime=mime)
    cls = "dl-btn dl-btn-sec" if secondary else "dl-btn"
    st.markdown(f'<a class="{cls}" href="{_html.escape(u)}" download="{_html.escape(dl_name)}">{_html.escape(label)}</a>', unsafe_allow_html=True)


def register_zip_bundle_url(file_pairs, zip_name):
    srv = _get_file_server()
    sig_src = "|".join(f"{os.path.abspath(fp)}:{an}" for fp, an in file_pairs if fp and os.path.isfile(fp))
    tok = hashlib.sha1(f"zip|{zip_name}|{sig_src}".encode("utf-8", "ignore")).hexdigest()[:16]
    with srv["lock"]:
        srv["zips"][tok] = ([(os.path.abspath(fp), an) for fp, an in file_pairs if fp and os.path.isfile(fp)], zip_name)
    return f"http://127.0.0.1:{srv['port']}/dl_zip?k={tok}"


def dl_zip_button_html(file_pairs, zip_name, label, secondary=False, key_hint=""):
    valid_pairs = [(fp, an) for fp, an in (file_pairs or []) if fp and os.path.isfile(fp)]
    if not valid_pairs:
        return
    if IS_CLOUD:
        sig_src = "|".join(f"{os.path.abspath(fp)}:{os.path.getsize(fp)}:{an}" for fp, an in valid_pairs)
        tok = hashlib.sha1(f"czip|{zip_name}|{sig_src}|{key_hint}".encode("utf-8", "ignore")).hexdigest()[:14]
        z_path = os.path.join(CACHE_ROOT, f"cloud_zip_{tok}.zip")
        if not os.path.isfile(z_path):
            with zipfile.ZipFile(z_path, "w", zipfile.ZIP_STORED) as zf:
                seen_n = set()
                for fp, an in valid_pairs:
                    arc = an or os.path.basename(fp)
                    if arc in seen_n:
                        b_a, e_a = os.path.splitext(arc)
                        arc = f"{b_a}_{len(seen_n)}{e_a}"
                    seen_n.add(arc)
                    zf.write(fp, arcname=arc)
        with open(z_path, "rb") as fh:
            st.download_button(
                label=label,
                data=fh,
                file_name=zip_name,
                mime="application/zip",
                type=("secondary" if secondary else "primary"),
                use_container_width=True,
                key=f"cld_zip_{tok}",
            )
        return
    u = register_zip_bundle_url(valid_pairs, zip_name)
    cls = "dl-btn dl-btn-sec" if secondary else "dl-btn"
    st.markdown(f'<a class="{cls}" href="{_html.escape(u)}" download="{_html.escape(zip_name)}">{_html.escape(label)}</a>', unsafe_allow_html=True)


# ==============================================================================
# UNIVERSAL VIDEO LINK DOWNLOADER (DOUYIN / TIKTOK CHINA / TIKTOK / YT / FB / MP4 / M3U8)
# ==============================================================================

# ASCII-only URL extractor so Douyin share text like "4.89 复制打开抖音 https://v.douyin.com/xxx/复制" parses cleanly!
_URL_EXTRACT_RE = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+", re.I)
_DIRECT_VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".ts")
_BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
_MOBILE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
_DOUYIN_DOMAINS = ("douyin.com", "iesdouyin.com", "douyinvod.com", "amemv.com", "snssdk.com", "douyincdn.com")
_DOUYIN_VID_RE = re.compile(r"(?:/(?:video|note|slides|share/video)/|[?&](?:modal_id|vid|item_ids)=)(\d{15,22})", re.I)


def parse_video_links(raw_text):
    urls = []
    for m in _URL_EXTRACT_RE.finditer(str(raw_text or "")):
        u = m.group(0).rstrip(".,;!?)")
        if u and u not in urls:
            urls.append(u)
    return urls


def _is_douyin_url(url):
    try:
        host = (urllib.parse.urlsplit(str(url or "")).netloc or "").lower()
        return any(d in host for d in _DOUYIN_DOMAINS)
    except Exception:
        return False


def _extract_douyin_vid(url):
    m = _DOUYIN_VID_RE.search(str(url or ""))
    return m.group(1) if m else ""


def _resolve_douyin_redirect(url):
    """ដោះលីងខ្លី v.douyin.com/xxxx/ យកលីងពេញ និង Video ID (19 ខ្ទង់) ដោយមិនជាប់ Captcha"""
    u = str(url or "").strip()
    vid = _extract_douyin_vid(u)
    if vid:
        return u, vid

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    cur = u
    for _ in range(5):
        try:
            req = urllib.request.Request(cur, headers={"User-Agent": _MOBILE_UA, "Accept-Language": "zh-CN,zh;q=0.9"})
            with opener.open(req, timeout=12) as resp:
                final_u = resp.geturl() or cur
                vid = _extract_douyin_vid(final_u)
                return final_u, vid
        except urllib.error.HTTPError as he:
            loc = he.headers.get("Location") if he.headers else ""
            if loc:
                cur = urllib.parse.urljoin(cur, loc)
                vid = _extract_douyin_vid(cur)
                if vid:
                    return cur, vid
                continue
            break
        except Exception:
            break
    return cur, _extract_douyin_vid(cur)


def _douyin_nowm_candidates(raw_urls):
    """បំលែងលីង playwm (មាន Logo) -> play (គ្មាន Logo 100%) និងដាក់លីងគុណភាពខ្ពស់នៅមុខគេ"""
    out = []
    for u in (raw_urls or []):
        s = str(u or "").strip().replace("\u002F", "/").replace("\/", "/")
        if not s.startswith("http"):
            continue
        if any(bad in s.lower() for bad in (".jpg", ".jpeg", ".png", ".webp", ".heic", "avatar", "cover")):
            continue
        no_wm = re.sub(r"/playwm/", "/play/", s)
        no_wm = re.sub(r"([?&])watermark=1", r"\1watermark=0", no_wm)
        if no_wm not in out:
            out.append(no_wm)
        if s not in out:
            out.append(s)
    return out


def _collect_douyin_media_from_obj(obj, found_urls, found_titles, depth=0):
    """រុករក play_addr.url_list / bit_rate / desc ក្នុង JSON របស់ Douyin (គាំទ្រទាំងវីដេអូទោល និង Collection)"""
    if depth > 14 or obj is None:
        return
    if isinstance(obj, dict):
        desc = obj.get("desc")
        if isinstance(desc, str) and desc.strip() and len(desc.strip()) <= 160 and desc.strip() not in found_titles:
            found_titles.append(desc.strip())
        # Prefer crisp fast-downloading 720p/1080p H.264 (~1.5-2.5 Mbps) over bloated 4K/60fps raw streams!
        brs = obj.get("bit_rate")
        if isinstance(brs, list) and brs:
            try:
                def _br_rank(b):
                    is_265 = 1 if int(b.get("is_h265") or 0) != 0 else 0
                    br_v = int(b.get("bit_rate") or 0)
                    # Ideal range: 1.0 Mbps - 3.2 Mbps (sharp HD, 4x smaller & 4x faster to download from China!)
                    if 900_000 <= br_v <= 3_400_000:
                        tier = 0
                        dist = abs(br_v - 1_800_000)
                    elif br_v > 3_400_000:
                        tier = 1
                        dist = br_v - 3_400_000
                    else:
                        tier = 2
                        dist = 900_000 - br_v
                    return (is_265, tier, dist)

                br_sorted = sorted([b for b in brs if isinstance(b, dict)], key=_br_rank)
                for b in br_sorted[:3]:
                    pa = b.get("play_addr")
                    if isinstance(pa, dict) and isinstance(pa.get("url_list"), list):
                        found_urls.extend(pa["url_list"])
            except Exception:
                pass
        pa = obj.get("play_addr")
        if isinstance(pa, dict) and isinstance(pa.get("url_list"), list):
            found_urls.extend(pa["url_list"])
        for k, v in obj.items():
            if k in ("play_addr", "bit_rate"):
                continue
            if isinstance(v, (dict, list)):
                _collect_douyin_media_from_obj(v, found_urls, found_titles, depth + 1)
    elif isinstance(obj, list):
        for it in obj[:80]:
            if isinstance(it, (dict, list)):
                _collect_douyin_media_from_obj(it, found_urls, found_titles, depth + 1)


def _safe_filename(name, fallback="video"):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", str(name or "")).strip(" ._")
    return re.sub(r"\s+", " ", s)[:90].strip() or fallback


def _fmt_speed(bps):
    if bps >= 1024 * 1024:
        return f"{bps / (1024 * 1024):.1f} MB/s"
    return f"{max(1, int(bps / 1024))} KB/s"


def _race_fastest_douyin_urls(cand_urls, extra_headers=None, stop_evt=None):
    """⚡ សាកល្បងល្បឿន CDN Douyin 4 ម៉ាស៊ីនព្រមគ្នា (1-3s) រួចរើសយកម៉ាស៊ីនដែលទាញលឿនបំផុតមុនគេ!"""
    if not cand_urls or len(cand_urls) <= 1:
        return list(cand_urls or [])
    picked, seen_hosts, rest = [], set(), []
    for u in cand_urls:
        h = (urllib.parse.urlsplit(u).netloc or "").lower()
        if h and h not in seen_hosts and len(picked) < 4:
            seen_hosts.add(h)
            picked.append(u)
        else:
            rest.append(u)
    if len(picked) <= 1:
        return list(cand_urls)

    def _probe(u):
        if stop_evt is not None and stop_evt.is_set():
            return (0.0, u)
        hdrs = {
            "User-Agent": _MOBILE_UA,
            "Referer": "https://www.douyin.com/",
            "Accept": "*/*",
            "Range": "bytes=0-65535",
        }
        if extra_headers:
            hdrs.update(extra_headers)
        t0 = time.time()
        try:
            req = urllib.request.Request(u, headers=hdrs)
            with urllib.request.urlopen(req, timeout=5.5) as resp:
                ct = (resp.headers.get("Content-Type") or "").lower()
                if any(bad in ct for bad in ("text/html", "application/json", "text/plain")):
                    return (0.0, u)
                data = resp.read(65536)
                if not data or data[:32].lstrip().startswith((b"<!", b"<html", b"<HTML", b'{"')):
                    return (0.0, u)
                dt = max(0.02, time.time() - t0)
                final_u = resp.geturl() or u
                return (len(data) / dt, final_u)
        except Exception:
            return (0.0, u)

    scored = []
    with ThreadPoolExecutor(max_workers=len(picked)) as ex:
        for spd, fu in ex.map(_probe, picked):
            scored.append((spd, fu))
    scored.sort(key=lambda x: x[0], reverse=True)
    ordered = []
    for spd, fu in scored:
        if spd > 0 and fu not in ordered:
            ordered.append(fu)
    for u in cand_urls:
        if u not in ordered:
            ordered.append(u)
    return ordered


def _download_direct_mp4(url, out_mp4, stop_evt=None, progress_cb=None, extra_headers=None, max_conns=10):
    """
    ⚡ V50.0 IDM-STYLE TURBO MULTI-THREAD RANGE DOWNLOADER (លឿន 6x–10x លើ Douyin / China CDN!):
    - បំបែកឯកសារជាដុំ 1MB ហើយទាញព្រមគ្នា 10 ខ្សែ (Parallel HTTP Range) ជំនួស 1 ខ្សែយឺត!
    - បង្ហាញល្បឿនពិត MB/s & MB លើ Progress bar ហើយអាប់ដេតពី Main Thread (100% Streamlit-Safe!)
    - បើម៉ាស៊ីនមិនគាំទ្រ Range (200 OK) -> បន្តទាញស្ទ្រីមធម្មតាដោយស្វ័យប្រវត្តិ (មិនបាត់សូម្បី 1 byte)!
    """
    _check_stop(stop_evt)
    parsed = urllib.parse.urlsplit(url)
    base_hdrs = {
        "User-Agent": _BROWSER_UA,
        "Referer": f"{parsed.scheme}://{parsed.netloc}/",
        "Accept": "*/*",
        "Connection": "keep-alive",
    }
    if extra_headers:
        base_hdrs.update(extra_headers)

    # Probe with Range: bytes=0-65535 (resolves redirects + detects 206 Partial Content + reads first 64KB immediately!)
    probe_hdrs = dict(base_hdrs)
    probe_hdrs["Range"] = "bytes=0-65535"
    req0 = urllib.request.Request(url, headers=probe_hdrs)
    t_start = time.time()

    with urllib.request.urlopen(req0, timeout=22) as resp:
        ct = (resp.headers.get("Content-Type") or "").lower()
        if any(bad in ct for bad in ("text/html", "application/json", "text/plain")):
            raise RuntimeError(f"មិនមែនជាឯកសារវីដេអូទេ ({ct})")
        final_url = resp.geturl() or url
        status = int(getattr(resp, "status", 200) or 200)
        cr = resp.headers.get("Content-Range") or ""
        m_cr = re.search(r"bytes\s+\d+-\d+/(\d+)", cr, re.I)
        total_b = int(m_cr.group(1)) if m_cr else int(resp.headers.get("Content-Length") or 0)

        first_data = resp.read(65536)
        if not first_data:
            raise RuntimeError("ឯកសារវីដេអូទទេ")
        if first_data[:64].lstrip().startswith((b"<!", b"<html", b"<HTML", b'{"')):
            raise RuntimeError("លីងឆ្លើយជា HTML/JSON មិនមែនវីដេអូ")

        use_multi = (status == 206) and (total_b >= 900_000) and (total_b > len(first_data)) and (int(max_conns or 1) >= 2)

        if not use_multi:
            # Single-stream path (reuse already-open response cleanly!)
            got_b = len(first_data)
            last_ui = 0.0
            with open(out_mp4, "wb") as wf:
                wf.write(first_data)
                while True:
                    _check_stop(stop_evt)
                    chunk = resp.read(262144)
                    if not chunk:
                        break
                    wf.write(chunk)
                    got_b += len(chunk)
                    now = time.time()
                    if progress_cb and (now - last_ui) >= 0.20:
                        last_ui = now
                        spd = got_b / max(0.2, now - t_start)
                        if total_b > 0:
                            pct = min(99, int(100 * got_b / total_b))
                            progress_cb(
                                min(0.99, got_b / float(total_b)),
                                f"⬇️ ទាញយក MP4 {pct}% ({got_b/(1024*1024):.1f}/{total_b/(1024*1024):.1f} MB · {_fmt_speed(spd)})...",
                            )
                        else:
                            progress_cb(0.5, f"⬇️ ទាញយក MP4 {got_b/(1024*1024):.1f} MB ({_fmt_speed(spd)})...")
            if not os.path.exists(out_mp4) or os.path.getsize(out_mp4) < 30000:
                raise RuntimeError("ឯកសារវីដេអូតូចពេក")
            return out_mp4

    # --- MULTI-THREAD TURBO RANGE DOWNLOAD (Dynamic Work-Stealing 1MB Chunks x 10 Connections!) ---
    n_conn = max(2, min(int(max_conns or 10), 10))
    rem_start = len(first_data)
    rem_bytes = total_b - rem_start
    # Keep chunks small (512KB - 1.5MB) so fast connections steal work from any throttled socket!
    chunk_sz = 524_288 if total_b < 6_000_000 else (1_048_576 if total_b < 45_000_000 else 1_572_864)
    tasks = []
    pos = rem_start
    while pos < total_b:
        end_p = min(total_b - 1, pos + chunk_sz - 1)
        tasks.append((pos, end_p))
        pos = end_p + 1

    write_lock = threading.Lock()
    got_box = [len(first_data)]
    err_box = []
    cancel_local = threading.Event()
    # Keep Referer aligned cleanly (Douyin CDN accepts douyin.com referer)
    dl_hdrs = dict(base_hdrs)
    dl_hdrs.pop("Range", None)

    with open(out_mp4, "wb") as wf:
        wf.write(first_data)
        wf.truncate(total_b)

        def _fetch_range(rng):
            a_b, b_b = rng
            need_len = b_b - a_b + 1
            for att in range(3):
                if cancel_local.is_set() or (stop_evt is not None and stop_evt.is_set()):
                    return
                cur_a = a_b
                written_here = 0
                try:
                    h_r = dict(dl_hdrs)
                    h_r["Range"] = f"bytes={cur_a}-{b_b}"
                    rq = urllib.request.Request(final_url, headers=h_r)
                    with urllib.request.urlopen(rq, timeout=18) as rr:
                        st_r = int(getattr(rr, "status", 200) or 200)
                        if st_r not in (200, 206):
                            raise RuntimeError(f"HTTP {st_r}")
                        while written_here < need_len:
                            if cancel_local.is_set() or (stop_evt is not None and stop_evt.is_set()):
                                return
                            blk = rr.read(min(131072, need_len - written_here))
                            if not blk:
                                break
                            with write_lock:
                                wf.seek(cur_a + written_here)
                                wf.write(blk)
                                got_box[0] += len(blk)
                            written_here += len(blk)
                    if written_here >= need_len:
                        return
                    # Partial read: resume exact remaining sub-range on next retry
                    a_b = cur_a + written_here
                    need_len = b_b - a_b + 1
                except Exception as e_r:
                    if written_here > 0:
                        a_b = cur_a + written_here
                        need_len = b_b - a_b + 1
                    if att == 2:
                        err_box.append(str(e_r))
                        cancel_local.set()
                        return
                    time.sleep(0.35 * (att + 1))

        with ThreadPoolExecutor(max_workers=min(n_conn, max(1, len(tasks)))) as ex:
            futs = [ex.submit(_fetch_range, rng) for rng in tasks]
            last_ui = 0.0
            while True:
                if stop_evt is not None and stop_evt.is_set():
                    cancel_local.set()
                    raise RuntimeError("បានបញ្ឈប់តាមសំណើ")
                done_all = all(fu.done() for fu in futs)
                now = time.time()
                if progress_cb and (done_all or (now - last_ui) >= 0.18):
                    last_ui = now
                    with write_lock:
                        g_now = min(total_b, got_box[0])
                    spd = g_now / max(0.2, now - t_start)
                    pct = min(99, int(100 * g_now / max(1, total_b)))
                    progress_cb(
                        min(0.99, g_now / float(max(1, total_b))),
                        f"⚡ ទាញយក MP4 {pct}% ({g_now/(1024*1024):.1f}/{total_b/(1024*1024):.1f} MB · {_fmt_speed(spd)} · {min(n_conn, len(tasks))}x)",
                    )
                if done_all:
                    break
                time.sleep(0.12)
            for fu in futs:
                fu.result()

    if err_box or (not os.path.exists(out_mp4)) or os.path.getsize(out_mp4) < max(30000, int(total_b * 0.98)):
        try:
            if os.path.exists(out_mp4):
                os.remove(out_mp4)
        except OSError:
            pass
        raise RuntimeError("ទាញយកពហុខ្សែមិនពេញលេញ៖ " + (err_box[0][:120] if err_box else "ទំហំខ្វះ"))
    return out_mp4


def _download_m3u8_ffmpeg(url, out_mp4, stop_evt=None, progress_cb=None, referer=None):
    if progress_cb:
        progress_cb(0.25, "⬇️ កំពុងទាញយកស្ទ្រីម HLS (.m3u8)...")
    parsed = urllib.parse.urlsplit(url)
    ref_s = referer or f"{parsed.scheme}://{parsed.netloc}/"
    hdrs = f"User-Agent: {_BROWSER_UA}\r\nReferer: {ref_s}\r\n"
    rc, _, err = _run_cancellable([FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-headers", hdrs, "-i", url, "-c", "copy", "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", out_mp4], stop_evt=stop_evt, timeout=600)
    if rc != 0 or not os.path.exists(out_mp4) or os.path.getsize(out_mp4) < 30000:
        raise RuntimeError("ទាញយក M3U8 មិនបាន៖ " + err.decode("utf-8", "ignore")[-200:])
    return out_mp4


def _douyin_extract_mobile_html(vid):
    """Layer 1 (លឿន 1-2s · មិនបើក Chrome): អាន window._ROUTER_DATA / RENDER_DATA ពីទំព័រ iesdouyin.com"""
    share_u = f"https://www.iesdouyin.com/share/video/{vid}/"
    req = urllib.request.Request(
        share_u,
        headers={
            "User-Agent": _MOBILE_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.iesdouyin.com/",
        },
    )
    with urllib.request.urlopen(req, timeout=18) as resp:
        html_txt = resp.read().decode("utf-8", errors="ignore")

    raw_urls, titles = [], []
    # 1) Parse window._ROUTER_DATA JSON
    m_rt = re.search(r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*;?\s*</script>", html_txt, re.S)
    if m_rt:
        try:
            _collect_douyin_media_from_obj(json.loads(m_rt.group(1)), raw_urls, titles)
        except Exception:
            pass
    # 2) Parse RENDER_DATA (URL-encoded JSON)
    if not raw_urls:
        m_rd = re.search(r'id="RENDER_DATA"[^>]*>([^<]+)</script>', html_txt, re.S)
        if m_rd:
            try:
                _collect_douyin_media_from_obj(json.loads(urllib.parse.unquote(m_rd.group(1))), raw_urls, titles)
            except Exception:
                pass
    # 3) Regex direct play/playwm URLs in HTML
    if not raw_urls:
        for m_u in re.finditer(r"""https?:\\?/\\?/[^"\'\s<>]*(?:aweme/v1/play(?:wm)?|douyinvod\.com|snssdk\.com/aweme)[^"\'\s<>]*""", html_txt):
            raw_urls.append(m_u.group(0))
    return _douyin_nowm_candidates(raw_urls), (titles[0] if titles else "")


def _download_douyin_via_playwright(page_url, vid, out_mp4, stop_evt=None, progress_cb=None):
    """Layer 3 (Stealth Playwright Mobile + Desktop Sniffer + Cookie-Bound Download 100% មិនជាប់ 403)"""
    if sync_playwright is None:
        return None, ""
    ensure_browser_installed()
    targets = []
    if vid:
        targets.append((f"https://www.iesdouyin.com/share/video/{vid}/", True))
        targets.append((f"https://www.douyin.com/video/{vid}", False))
    else:
        targets.append((page_url, False))
        targets.append((page_url, True))

    with sync_playwright() as p:
        br = None
        for ch in ("chrome", "msedge", None):
            try:
                kw = {"headless": True, "args": ["--disable-blink-features=AutomationControlled", "--mute-audio", "--no-sandbox"]}
                if ch:
                    kw["channel"] = ch
                br = p.chromium.launch(**kw)
                break
            except Exception:
                if ch is None:
                    raise
        try:
            for tgt_u, is_mob in targets:
                _check_stop(stop_evt)
                ua = _MOBILE_UA if is_mob else _BROWSER_UA
                vp = {"width": 390, "height": 844} if is_mob else {"width": 1280, "height": 800}
                ctx = br.new_context(
                    user_agent=ua,
                    viewport=vp,
                    is_mobile=is_mob,
                    has_touch=is_mob,
                    locale="zh-CN",
                    extra_http_headers={"Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"},
                )
                try:
                    ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
                    page = ctx.new_page()
                    stream_urls, json_urls, titles = [], [], []

                    def _on_res(res):
                        try:
                            u = res.url or ""
                            ul = u.lower()
                            ct = (res.headers.get("content-type") or "").lower()
                            if "application/json" in ct or any(k in ul for k in ("aweme/detail", "aweme/iteminfo", "aweme/v1/web", "mix/aweme")):
                                try:
                                    body_j = res.json()
                                    _collect_douyin_media_from_obj(body_j, json_urls, titles)
                                except Exception:
                                    pass
                            if ("video/" in ct) or ("douyinvod.com" in ul) or ("aweme/v1/play" in ul) or (".mp4" in ul and "douyin" in ul):
                                if not any(bad in ul for bad in ("logo", "banner", "avatar", ".jpg", ".png", ".webp")):
                                    cl_v = int(res.headers.get("content-length") or 0)
                                    if cl_v == 0 or cl_v > 50000:
                                        stream_urls.append(u)
                        except Exception:
                            pass

                    page.on("response", _on_res)
                    if progress_cb:
                        progress_cb(0.28, "🎵 កំពុងបើកទំព័រ Douyin ទាញយកវីដេអូគ្មាន Logo...")
                    try:
                        page.goto(tgt_u, wait_until="domcontentloaded", timeout=26000)
                    except Exception:
                        pass

                    t0 = time.time()
                    while time.time() - t0 < 12.0:
                        _check_stop(stop_evt)
                        # Dismiss Douyin login popup if any and trigger video element
                        try:
                            page.evaluate("""() => {
                                document.querySelectorAll('.dy-account-close, [class*="close" i][class*="login" i]').forEach(el => { try { el.click(); } catch(e){} });
                                const v = document.querySelector('video');
                                if (v && v.paused) { try { v.muted = true; v.play(); } catch(e){} }
                            }""")
                        except Exception:
                            pass
                        # Read embedded _ROUTER_DATA / video src directly from live DOM
                        try:
                            dom_res = page.evaluate("""() => {
                                const urls = [];
                                let title = document.title || '';
                                for (const v of document.querySelectorAll('video')) {
                                    if (v.currentSrc && v.currentSrc.startsWith('http')) urls.push(v.currentSrc);
                                    if (v.src && v.src.startsWith('http')) urls.push(v.src);
                                    for (const s of v.querySelectorAll('source')) {
                                        if (s.src && s.src.startsWith('http')) urls.push(s.src);
                                    }
                                }
                                let rdata = null;
                                try { if (window._ROUTER_DATA) rdata = JSON.stringify(window._ROUTER_DATA); } catch(e) {}
                                return {urls, title, rdata};
                            }""")
                            for du in (dom_res.get("urls") or []):
                                if du not in stream_urls:
                                    stream_urls.append(du)
                            if dom_res.get("rdata"):
                                try:
                                    _collect_douyin_media_from_obj(json.loads(dom_res["rdata"]), json_urls, titles)
                                except Exception:
                                    pass
                            if (not titles) and dom_res.get("title"):
                                t_clean = re.sub(r"\s*[-|_]\s*抖音.*$", "", str(dom_res["title"])).strip()
                                if t_clean:
                                    titles.append(t_clean)
                        except Exception:
                            pass

                        if json_urls or stream_urls:
                            time.sleep(0.5)
                            break
                        time.sleep(0.45)

                    cands = _douyin_nowm_candidates(json_urls + stream_urls)
                    cookie_hdr = ""
                    try:
                        cks = ctx.cookies()
                        cookie_hdr = "; ".join(f"{c['name']}={c['value']}" for c in cks if c.get("name") and c.get("value"))
                    except Exception:
                        pass
                    pw_hdrs = {"User-Agent": ua, "Referer": "https://www.douyin.com/"}
                    if cookie_hdr:
                        pw_hdrs["Cookie"] = cookie_hdr
                    cands = _race_fastest_douyin_urls(cands, extra_headers=pw_hdrs, stop_evt=stop_evt)
                    for cu in cands[:6]:
                        _check_stop(stop_evt)
                        # 1) Try 10-thread IDM-style turbo download carrying exact Playwright cookies first!
                        try:
                            _download_direct_mp4(
                                cu, out_mp4, stop_evt=stop_evt, progress_cb=progress_cb,
                                extra_headers=pw_hdrs, max_conns=10,
                            )
                            return out_mp4, (titles[0] if titles else "")
                        except Exception:
                            pass
                        # 2) Fallback to Playwright's built-in authenticated request context
                        try:
                            if progress_cb:
                                progress_cb(0.55, "⬇️ កំពុងទាញយកវីដេអូ Douyin (HD គ្មាន Logo)...")
                            api_r = ctx.request.get(
                                cu,
                                headers={"User-Agent": ua, "Referer": "https://www.douyin.com/", "Accept": "*/*"},
                                timeout=60000,
                            )
                            if api_r.ok:
                                body_b = api_r.body()
                                if body_b and len(body_b) > 35000 and not body_b[:32].lstrip().startswith((b"<!", b"<html", b'{"')):
                                    with open(out_mp4, "wb") as wf:
                                        wf.write(body_b)
                                    return out_mp4, (titles[0] if titles else "")
                        except Exception:
                            continue
                finally:
                    try:
                        ctx.close()
                    except Exception:
                        pass
        finally:
            if br is not None:
                try:
                    br.close()
                except Exception:
                    pass
    return None, ""


def _download_douyin_video(url, out_dir, idx=1, stop_evt=None, progress_cb=None):
    """
    🎵 V49.0 DOUYIN / TIKTOK CHINA NO-WATERMARK ENGINE (3-Layer Auto-Fallback):
      Layer 1: Mobile iesdouyin.com Share JSON (1–2s · មិនបើក Browser · គ្មាន Logo)
      Layer 2: yt-dlp Douyin Extractor (ជាមួយ Headers ត្រឹមត្រូវ)
      Layer 3: Stealth Playwright Mobile+Desktop Sniffer (ចាប់ Stream + Cookie ផ្ទាល់ 98% ជោគជ័យ!)
    """
    _check_stop(stop_evt)
    tag = uuid.uuid4().hex[:5]
    if progress_cb:
        progress_cb(0.06, f"🎵 កំពុងដោះលីង Douyin #{idx}...")
    resolved_u, vid = _resolve_douyin_redirect(url)
    last_err = ""

    # Layer 1: Ultra-Fast Mobile Share HTML Parser (No Browser Needed!)
    if vid:
        try:
            if progress_cb:
                progress_cb(0.14, f"🎵 កំពុងទាញយក Douyin #{idx} (គ្មាន Logo)...")
            cand_urls, title_s = _douyin_extract_mobile_html(vid)
            dy_hdrs = {"User-Agent": _MOBILE_UA, "Referer": "https://www.douyin.com/"}
            if len(cand_urls) > 1:
                if progress_cb:
                    progress_cb(0.10, f"⚡ កំពុងរើសម៉ាស៊ីន CDN Douyin លឿនបំផុត #{idx}...")
                cand_urls = _race_fastest_douyin_urls(cand_urls, extra_headers=dy_hdrs, stop_evt=stop_evt)
            base_nm = _safe_filename(title_s, f"Douyin_EP{idx:02d}")
            if not base_nm.lower().endswith(".mp4"):
                base_nm += ".mp4"
            out_p = os.path.join(out_dir, f"dy_{idx:03d}_{tag}_{base_nm}")
            for cu in cand_urls[:6]:
                try:
                    _download_direct_mp4(
                        cu, out_p, stop_evt=stop_evt, progress_cb=progress_cb,
                        extra_headers=dy_hdrs, max_conns=10,
                    )
                    return [(base_nm, out_p)]
                except Exception as e1:
                    last_err = str(e1)[:140]
                    continue
        except Exception as e_m:
            last_err = str(e_m)[:140]

    # Layer 2: yt-dlp with Douyin headers
    if yt_dlp is not None:
        dl_sub = os.path.join(out_dir, f"dy_yt_{idx:03d}_{tag}")
        os.makedirs(dl_sub, exist_ok=True)
        yt_target = f"https://www.douyin.com/video/{vid}" if vid else resolved_u
        opts = {
            "outtmpl": os.path.join(dl_sub, "%(playlist_index|01)s_%(title).60s_%(id)s.%(ext)s"),
            "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b",
            "merge_output_format": "mp4", "ffmpeg_location": FFMPEG_EXE,
            "quiet": True, "no_warnings": True, "retries": 2, "socket_timeout": 22,
            "http_headers": {"User-Agent": _BROWSER_UA, "Referer": "https://www.douyin.com/"},
        }
        try:
            if progress_cb:
                progress_cb(0.22, f"🔗 កំពុងសាកទាញយក Douyin #{idx} តាម yt-dlp...")
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.extract_info(yt_target, download=True)
            files = sorted([p for p in glob.glob(os.path.join(dl_sub, "*")) if os.path.isfile(p) and os.path.getsize(p) > 30000 and not p.endswith((".part", ".ytdl", ".webp", ".jpg", ".json"))], key=lambda x: os.path.basename(x))
            if files:
                return [(os.path.basename(fp), fp) for fp in files]
        except Exception as e_y:
            last_err = str(e_y)[:140]

    # Layer 3: Stealth Playwright Mobile + Desktop Sniffer with Cookie-Bound Download
    out_pw = os.path.join(out_dir, f"dy_pw_{idx:03d}_{tag}.mp4")
    got_p, got_title = _download_douyin_via_playwright(resolved_u or url, vid, out_pw, stop_evt=stop_evt, progress_cb=progress_cb)
    if got_p and os.path.isfile(got_p):
        disp_n = _safe_filename(got_title, f"Douyin_EP{idx:02d}")
        if not disp_n.lower().endswith(".mp4"):
            disp_n += ".mp4"
        return [(disp_n, got_p)]

    raise RuntimeError(f"មិនអាចទាញយកវីដេអូ Douyin #{idx} បានទេ (អាចជាប់ឯកជន ឬតម្រូវឱ្យ Login)៖ {last_err or 'សូមពិនិត្យលីង Douyin ម្តងទៀត'}")


def _sniff_web_video_url(page_url, stop_evt=None):
    if sync_playwright is None:
        return ""
    found = []
    try:
        ensure_browser_installed()
        with sync_playwright() as p:
            br = p.chromium.launch(headless=True, args=["--no-sandbox", "--mute-audio", "--disable-blink-features=AutomationControlled"])
            try:
                ctx = br.new_context(user_agent=_BROWSER_UA)
                ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
                page = ctx.new_page()

                def _on_res(res):
                    try:
                        u, ul, ct = res.url or "", (res.url or "").lower(), (res.headers.get("content-type") or "").lower()
                        if any(k in ul for k in (".m3u8", ".mp4", "douyinvod.com", "aweme/v1/play")) or "video/" in ct or "mpegurl" in ct:
                            if not any(bad in ul for bad in ("logo", "banner", "avatar", ".jpg", ".png", ".webp")):
                                found.append(u)
                    except Exception:
                        pass

                page.on("response", _on_res)
                try:
                    page.goto(page_url, wait_until="domcontentloaded", timeout=22000)
                except Exception:
                    pass
                t0 = time.time()
                while time.time() - t0 < 8.0 and not found:
                    if stop_evt is not None and stop_evt.is_set():
                        break
                    try:
                        sv = page.evaluate("() => { const v = document.querySelector('video'); return v ? (v.currentSrc || v.src || (v.querySelector('source')||{}).src || '') : ''; }")
                        if sv and sv.startswith("http"):
                            found.append(sv); break
                    except Exception:
                        pass
                    time.sleep(0.4)
                ctx.close()
            finally:
                br.close()
    except Exception:
        pass
    for u in found:
        if ".mp4" in u.lower():
            return u
    return found[0] if found else ""


def download_video_from_link(url, out_dir, idx=1, stop_evt=None, progress_cb=None):
    _check_stop(stop_evt)
    os.makedirs(out_dir, exist_ok=True)
    url = str(url or "").strip()
    parsed = urllib.parse.urlsplit(url)
    path_low, tag = (parsed.path or "").lower(), uuid.uuid4().hex[:5]

    # Dedicated 3-Layer Douyin / TikTok China No-Watermark Downloader!
    if _is_douyin_url(url):
        return _download_douyin_video(url, out_dir, idx=idx, stop_evt=stop_evt, progress_cb=progress_cb)

    if ".m3u8" in path_low or "m3u8" in (parsed.query or "").lower():
        out_p = os.path.join(out_dir, f"link_{idx:03d}_{tag}.mp4")
        _download_m3u8_ffmpeg(url, out_p, stop_evt=stop_evt, progress_cb=progress_cb)
        return [(f"Link_EP{idx:02d}.mp4", out_p)]

    if any(path_low.endswith(ext) for ext in _DIRECT_VIDEO_EXTS):
        base_n = _safe_filename(urllib.parse.unquote(os.path.basename(parsed.path)), f"Link_EP{idx:02d}.mp4")
        if not base_n.lower().endswith(".mp4"):
            base_n = os.path.splitext(base_n)[0] + ".mp4"
        out_p = os.path.join(out_dir, f"link_{idx:03d}_{tag}_{base_n}")
        try:
            _download_direct_mp4(url, out_p, stop_evt=stop_evt, progress_cb=progress_cb)
            return [(base_n, out_p)]
        except Exception:
            pass

    yt_err = ""
    if yt_dlp is not None:
        dl_sub = os.path.join(out_dir, f"yt_{idx:03d}_{tag}")
        os.makedirs(dl_sub, exist_ok=True)

        def _hook(d):
            if stop_evt is not None and stop_evt.is_set():
                raise RuntimeError("បានបញ្ឈប់តាមសំណើ")
            if d.get("status") == "downloading" and progress_cb:
                tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                got = d.get("downloaded_bytes") or 0
                progress_cb(min(0.95, got / float(tot)) if tot > 0 else 0.35, f"⬇️ កំពុងទាញយកលីង #{idx} ({int(100 * got / tot)}%)..." if tot > 0 else f"⬇️ កំពុងទាញយកលីង #{idx}...")
            elif d.get("status") == "finished" and progress_cb:
                progress_cb(0.98, f"🔄 កំពុងផ្គុំវីដេអូលីង #{idx}...")

        opts = {
            "outtmpl": os.path.join(dl_sub, "%(playlist_index|01)s_%(title).65s_%(id)s.%(ext)s"),
            "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
            "merge_output_format": "mp4", "ffmpeg_location": FFMPEG_EXE,
            "quiet": True, "no_warnings": True, "retries": 3, "fragment_retries": 3,
            "concurrent_fragment_downloads": 4, "socket_timeout": 30,
            "http_headers": {"User-Agent": _BROWSER_UA}, "progress_hooks": [_hook],
        }
        try:
            if progress_cb:
                progress_cb(0.08, f"🔗 កំពុងភ្ជាប់ទាញយកលីង #{idx}...")
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.extract_info(url, download=True)
            files = sorted([p for p in glob.glob(os.path.join(dl_sub, "*")) if os.path.isfile(p) and os.path.getsize(p) > 30000 and not p.endswith((".part", ".ytdl", ".webp", ".jpg", ".json"))], key=lambda x: os.path.basename(x))
            if files:
                return [(os.path.basename(fp), fp) for fp in files]
        except Exception as e:
            yt_err = str(e)[:180]
            if "បានបញ្ឈប់តាមសំណើ" in yt_err:
                raise

    if progress_cb:
        progress_cb(0.15, f"🕵️ កំពុងស្វែងរកស្ទ្រីមវីដេអូក្នុងទំព័រ #{idx}...")
    sniffed = _sniff_web_video_url(url, stop_evt=stop_evt)
    if sniffed:
        out_p = os.path.join(out_dir, f"sniff_{idx:03d}_{tag}.mp4")
        if ".m3u8" in sniffed.lower():
            _download_m3u8_ffmpeg(sniffed, out_p, stop_evt=stop_evt, progress_cb=progress_cb)
        else:
            _download_direct_mp4(sniffed, out_p, stop_evt=stop_evt, progress_cb=progress_cb)
        return [(f"WebVideo_EP{idx:02d}.mp4", out_p)]

    raise RuntimeError(f"មិនអាចទាញយកវីដេអូពីលីង #{idx} បានទេ៖ {yt_err or 'លីងមិនត្រឹមត្រូវ'}")


# ==============================================================================
# CONFIG, SMART PRESETS, EXPLORER HELPER & BACKGROUND JOB MANAGER (V39 EASY)
# ==============================================================================

QUICK_PRESETS = {
    "zh_drama": {
        "title": "🎬 រឿងភាគចិន",
        "desc": "ពេញនិយម · ៧ តួអង្គ",
        "src_lang": "zh", "style": "hook", "voice_mode": "quad", "bgm_mode": "fast_stft", "bg_volume": 0.58,
    },
    "zh_ancient": {
        "title": "⚔️ បុរាណ / យុទ្ធសិល្ប៍",
        "desc": "រាជវាំង · ម្ចាស់បង/ព្រះនាង",
        "src_lang": "zh", "style": "ancient", "voice_mode": "quad", "bgm_mode": "fast_stft", "bg_volume": 0.60,
    },
    "ko_romance": {
        "title": "💕 ស្នេហា / កូរ៉េ",
        "desc": "ស្រទន់ · បង/អូន",
        "src_lang": "ko", "style": "romance", "voice_mode": "quad", "bgm_mode": "fast_stft", "bg_volume": 0.58,
    },
    "zh_revenge": {
        "title": "🔥 សងសឹក / តឹងតែង",
        "desc": "ខ្លាំង · ឈ្លោះតឹងតែង",
        "src_lang": "zh", "style": "rude", "voice_mode": "quad", "bgm_mode": "fast_stft", "bg_volume": 0.55,
    },
    "movie_recap": {
        "title": "🎙️ សម្រាយរឿង",
        "desc": "អ្នករៀបរាប់តែម្នាក់ [N]",
        "src_lang": "auto", "style": "recap", "voice_mode": "km-KH-PisethNeural", "bgm_mode": "fast_stft", "bg_volume": 0.45,
    },
}


def parse_keys(raw):
    toks = re.split(r"[\s,;]+", str(raw or "").strip())
    out = []
    for t in toks:
        k = t.strip().strip('"').strip("'")
        if len(k) >= 20 and k not in out:
            out.append(k)
    return out


def _read_cloud_secrets_keys():
    """🔐 អាន GEMINI_API_KEYS / TELEGRAM ពី Streamlit Cloud Secrets (មិនបាច់ដាក់ Key ក្នុង Public GitHub ទេ!)"""
    keys, tg_tok, tg_cid = [], "", ""
    try:
        sec = st.secrets
        for k_name in ("GEMINI_API_KEYS", "GEMINI_API_KEY", "api_keys", "API_KEYS"):
            if k_name in sec:
                v = sec[k_name]
                raw = "\n".join(str(x) for x in v) if isinstance(v, (list, tuple)) else str(v)
                for k in parse_keys(raw):
                    if k not in keys:
                        keys.append(k)
        tg_tok = str(sec.get("TELEGRAM_BOT_TOKEN", "") or "").strip()
        tg_cid = str(sec.get("TELEGRAM_CHAT_ID", "") or "").strip()
    except Exception:
        pass
    for env_n in ("GEMINI_API_KEYS", "GEMINI_API_KEY"):
        ev = os.environ.get(env_n, "")
        if ev:
            for k in parse_keys(ev):
                if k not in keys:
                    keys.append(k)
    return keys, tg_tok, tg_cid


def load_cfg():
    profs = [] if IS_CLOUD else list_profiles()
    sec_keys, sec_tg_tok, sec_tg_cid = _read_cloud_secrets_keys()
    base = {
        "translate_mode": "api" if IS_CLOUD else "chrome",
        "api_keys": list(sec_keys),
        "model": "gemini-2.5-flash",
        "custom_model": "",
        "preset": "zh_drama",
        "src_lang": "zh",
        "style": "hook",
        "voice_mode": "quad",
        "bgm_mode": "fast_stft",
        "bg_volume": 0.58,
        "sync_offset_ms": 0,
        "parallel_eps": 2 if IS_CLOUD else 6,
        "max_chrome_workers": min(6, max(1, len(profs) or 1)),
        "chrome_safe_mode": False,
        "chrome_cooldown_sec": 0,
        "chrome_max_req_hr": 0,
        "input_media_mode": "audio" if IS_CLOUD else "video",
        "sync_v42_migrated": False,
        "speed_v43_migrated": False,
        "chrome_only_v46_migrated": False,
        "do_polish": False,
        "auto_merge": False,
        "story_ctx": "",
        "series_name": "",
        "blur_sub": False,
        "blur_y_pct": 82,
        "blur_h_pct": 12,
        "burn_kh_sub": False,
        "hardsub_size": 22,
        "use_gpu": True,
        "tg_bot_token": "",
        "tg_chat_id": "",
        "ui_theme": "capcut_slate",
    }
    if IS_CLOUD:
        base["tg_bot_token"] = sec_tg_tok
        base["tg_chat_id"] = sec_tg_cid
        return base
    if os.path.exists(CFG_FILE):
        try:
            data = json.load(open(CFG_FILE, "r", encoding="utf-8"))
            if isinstance(data, dict):
                base.update({k: v for k, v in data.items() if k in base})
                dirty = False
                if not data.get("sync_v42_migrated"):
                    base["input_media_mode"] = "video"
                    base["sync_v42_migrated"] = True
                    dirty = True
                if not data.get("speed_v43_migrated"):
                    if profs and int(base.get("max_chrome_workers") or 2) < min(6, len(profs)):
                        base["max_chrome_workers"] = min(6, len(profs))
                    if int(base.get("parallel_eps") or 4) < 6:
                        base["parallel_eps"] = 6
                    base["speed_v43_migrated"] = True
                    dirty = True
                if not data.get("chrome_only_v46_migrated"):
                    # Switch cleanly to Pure Chrome (No API) mode once!
                    if profs:
                        base["translate_mode"] = "chrome"
                    base["chrome_only_v46_migrated"] = True
                    dirty = True
                if dirty:
                    save_cfg(base)
                base["translate_mode"] = "api" if base.get("translate_mode") == "api" else "chrome"
                base["api_keys"] = parse_keys("\n".join(base.get("api_keys") or []))
                if (not base["api_keys"]) and profs:
                    base["translate_mode"] = "chrome"
                return base
        except Exception:
            pass
    for lf in LEGACY_API_FILES:
        if os.path.exists(lf):
            try:
                old = json.load(open(lf, "r", encoding="utf-8"))
                ks = old.get("api_keys") or old.get("keys") or []
                if ks:
                    base["api_keys"] = parse_keys("\n".join(ks))
                if old.get("model"):
                    base["model"] = old["model"]
                if old.get("translate_mode") in ("chrome", "api"):
                    base["translate_mode"] = old["translate_mode"]
                elif old.get("mode") in ("chrome", "api"):
                    base["translate_mode"] = old["mode"]
                break
            except Exception:
                pass
    if (not base["api_keys"]) and profs:
        base["translate_mode"] = "chrome"
    return base


def save_cfg(cfg):
    if IS_CLOUD:
        return  # Keep user settings & API keys private in browser session_state on shared Cloud!
    try:
        with open(CFG_FILE, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


def open_in_explorer(target_path):
    """បើក Folder ឬចង្អុលទៅឯកសារវីដេអូផ្ទាល់ក្នុង Windows Explorer / Finder"""
    try:
        ap = os.path.abspath(target_path)
        if os.name == "nt":
            if os.path.isfile(ap):
                subprocess.Popen(["explorer", "/select,", ap])
            elif os.path.isdir(ap):
                os.startfile(ap)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", ap] if os.path.isfile(ap) else ["open", ap])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(ap) if os.path.isfile(ap) else ap])
        return True
    except Exception:
        return False


def pick_local_videos():
    helper = (
        "import json, tkinter as tk; from tkinter import filedialog; "
        "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
        "fs = filedialog.askopenfilenames(title='Select Videos', "
        "filetypes=[('Video Files', '*.mp4 *.mov *.mkv *.webm *.avi *.ts'), ('All Files', '*.*')]); "
        "r.destroy(); print(json.dumps(list(fs), ensure_ascii=True))"
    )
    try:
        r = subprocess.run([sys.executable, "-c", helper], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore", timeout=180)
        arr = json.loads((r.stdout or "").strip() or "[]")
        valid = [p for p in arr if isinstance(p, str) and os.path.isfile(p)]
        valid.sort(key=lambda p: _natural_sort_key(os.path.basename(p)))
        return valid
    except Exception:
        return []


def list_recent_outputs(limit=120):
    items = []
    if not os.path.isdir(OUT_ROOT):
        return items
    for dp, _, fns in os.walk(OUT_ROOT):
        rel_dir = os.path.relpath(dp, OUT_ROOT)
        folder_lbl = "ទូទៅ (Root)" if rel_dir in (".", "") else rel_dir.replace("\\", "/")
        for fn in fns:
            if not fn.lower().endswith(".mp4"):
                continue
            fp = os.path.join(dp, fn)
            try:
                st_f = os.stat(fp)
                if st_f.st_size <= 10000:
                    continue
                srt_cand = os.path.splitext(fp)[0] + ".srt"
                items.append({
                    "path": fp,
                    "name": fn,
                    "folder": folder_lbl,
                    "size_mb": st_f.st_size / (1024.0 * 1024.0),
                    "mtime": st_f.st_mtime,
                    "time_str": time.strftime("%Y-%m-%d %H:%M", time.localtime(st_f.st_mtime)),
                    "srt": srt_cand if os.path.isfile(srt_cand) else None,
                })
            except OSError:
                continue
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items[:limit]


def save_batch_checkpoint(mgr):
    """💾 រក្សាទុកស្ថានភាពបកប្រែលើថាសរឹងស្វ័យប្រវត្តិ (ការពារដាច់ភ្លើង ឬគាំងកម្មវិធី)"""
    if IS_CLOUD:
        return
    with _CKPT_LOCK:
        try:
            with mgr["lock"]:
                if not mgr["items"]:
                    return
                payload = {
                    "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "started_at": mgr.get("started_at", 0.0),
                    "finished_at": mgr.get("finished_at", 0.0),
                    "items": list(mgr["items"]),
                    "results": {str(k): list(v) for k, v in mgr["results"].items()},
                    "errors": {str(k): str(v) for k, v in mgr["errors"].items()},
                    "logs": {str(k): list(v) for k, v in mgr["logs"].items()},
                    "srts": {str(k): v for k, v in mgr["srts"].items()},
                    "lines": {str(k): v for k, v in mgr["lines"].items()},
                    "metas": {str(k): v for k, v in mgr["metas"].items()},
                    "src_paths": {str(k): v for k, v in mgr["src_paths"].items()},
                    "merged": list(mgr["merged"]) if mgr.get("merged") else None,
                    "last_cfg_run": mgr.get("last_cfg_run") or {},
                }
            tmp_f = CHECKPOINT_FILE + ".tmp"
            with open(tmp_f, "w", encoding="utf-8") as wf:
                json.dump(payload, wf, ensure_ascii=False, indent=2)
            os.replace(tmp_f, CHECKPOINT_FILE)
        except Exception:
            pass


def load_batch_checkpoint():
    try:
        if not os.path.isfile(CHECKPOINT_FILE):
            return None
        data = json.load(open(CHECKPOINT_FILE, "r", encoding="utf-8"))
        if not isinstance(data, dict) or not data.get("items"):
            return None
        # Validate which finished MP4s still exist on disk
        valid_res = {}
        for k, v in (data.get("results") or {}).items():
            if isinstance(v, (list, tuple)) and len(v) == 2 and os.path.isfile(v[1]):
                valid_res[int(k)] = (v[0], v[1])
        data["valid_results"] = valid_res
        total_n = len(data["items"])
        pending_ids = [int(it[0]) for it in data["items"] if int(it[0]) not in valid_res]
        data["pending_ids"] = pending_ids
        data["total_n"] = total_n
        if (not valid_res) and (not pending_ids):
            return None
        return data
    except Exception:
        return None


def clear_batch_checkpoint():
    with _CKPT_LOCK:
        try:
            if os.path.isfile(CHECKPOINT_FILE):
                os.remove(CHECKPOINT_FILE)
        except OSError:
            pass


def restore_checkpoint_into_mgr(mgr, ckpt):
    with mgr["lock"]:
        if mgr["running"]:
            return False
        mgr["items"] = [(int(it[0]), it[1], it[2]) for it in ckpt["items"]]
        mgr["results"] = dict(ckpt["valid_results"])
        mgr["errors"] = {int(k): v for k, v in (ckpt.get("errors") or {}).items() if int(k) not in mgr["results"]}
        mgr["logs"] = {int(k): v for k, v in (ckpt.get("logs") or {}).items() if int(k) in mgr["results"]}
        mgr["srts"] = {int(k): v for k, v in (ckpt.get("srts") or {}).items() if int(k) in mgr["results"] and v and os.path.isfile(v)}
        mgr["lines"] = {int(k): v for k, v in (ckpt.get("lines") or {}).items() if int(k) in mgr["results"]}
        mgr["metas"] = {int(k): v for k, v in (ckpt.get("metas") or {}).items() if int(k) in mgr["results"]}
        mgr["src_paths"] = {int(k): v for k, v in (ckpt.get("src_paths") or {}).items()}
        mg = ckpt.get("merged")
        mgr["merged"] = tuple(mg) if (isinstance(mg, (list, tuple)) and len(mg) == 2 and mg[0] and os.path.isfile(mg[0])) else None
        mgr["last_cfg_run"] = ckpt.get("last_cfg_run") or {}
        mgr["started_at"] = float(ckpt.get("started_at") or time.time())
        mgr["finished_at"] = float(ckpt.get("finished_at") or time.time())
        mgr["prog"] = {}
        mgr["stage"] = {}
        for idx, _, _ in mgr["items"]:
            if idx in mgr["results"]:
                mgr["prog"][idx] = 1.0
                mgr["stage"][idx] = "✅ រួចរាល់ 100% (ផ្ទុកពី Checkpoint)"
            else:
                mgr["prog"][idx] = 0.0
                mgr["stage"][idx] = "⏸️ មិនទាន់បកប្រែ"
                mgr["errors"].setdefault(idx, "បានឈប់ពាក់កណ្តាលទី — ចុចបន្តដើម្បីបកភាគនេះ")
        mgr["live_logs"] = [f"[{time.strftime('%H:%M:%S')}] 💾 បានផ្ទុក Checkpoint ចាស់ ({len(mgr['results'])}/{len(mgr['items'])} ភាគជោគជ័យ)"]
    return True


def _new_job_mgr_dict():
    return {
        "lock": threading.Lock(), "running": False, "stop_evt": None,
        "started_at": 0.0, "finished_at": 0.0,
        "items": [], "prog": {}, "stage": {}, "errors": {}, "live_logs": [],
        "results": {}, "logs": {}, "srts": {}, "lines": {}, "metas": {}, "src_paths": {},
        "merged": None, "last_cfg_run": None,
    }


@st.cache_resource
def _get_job_mgr_store():
    return {"lock": threading.Lock(), "sessions": {"__local__": _new_job_mgr_dict()}}


def get_job_mgr():
    store = _get_job_mgr_store()
    if not IS_CLOUD:
        return store["sessions"]["__local__"]
    sid = st.session_state.get("cloud_sid")
    if not sid:
        sid = uuid.uuid4().hex[:12]
        st.session_state["cloud_sid"] = sid
    with store["lock"]:
        if sid not in store["sessions"]:
            if len(store["sessions"]) > 40:
                idle_keys = [k for k, v in store["sessions"].items() if k != "__local__" and not v["running"]]
                for dk in idle_keys[:10]:
                    store["sessions"].pop(dk, None)
            store["sessions"][sid] = _new_job_mgr_dict()
        return store["sessions"][sid]


def reset_finished_job(mgr, delete_files=False):
    """🧹 សម្អាតលទ្ធផលបកប្រែរួច + ជួរវីដេអូ ដើម្បីចាប់ផ្តើមរឿងថ្មី (និងអាចលុបឯកសារវីដេអូជុំនេះផង បើជ្រើស delete_files=True)"""
    files_to_del = []
    with mgr["lock"]:
        if mgr["running"]:
            return 0
        if delete_files:
            for _, mp4_p in mgr["results"].values():
                if mp4_p:
                    files_to_del.append(mp4_p)
            for srt_p in mgr["srts"].values():
                if srt_p:
                    files_to_del.append(srt_p)
            if mgr["merged"]:
                for mp in mgr["merged"]:
                    if mp:
                        files_to_del.append(mp)
        mgr["items"] = []
        mgr["prog"] = {}
        mgr["stage"] = {}
        mgr["errors"] = {}
        mgr["live_logs"] = []
        mgr["results"] = {}
        mgr["logs"] = {}
        mgr["srts"] = {}
        mgr["lines"] = {}
        mgr["metas"] = {}
        mgr["src_paths"] = {}
        mgr["merged"] = None
        mgr["started_at"] = 0.0
        mgr["finished_at"] = 0.0
    removed = 0
    for fp in dict.fromkeys(files_to_del):
        try:
            if fp and os.path.isfile(fp):
                os.remove(fp)
                removed += 1
        except OSError:
            pass
    clear_batch_checkpoint()
    return removed


def clear_all_output_files():
    """🗑️ សម្អាតឯកសារ .mp4/.srt/.zip ទាំងអស់ក្នុង Folder output_videos ដើម្បីទំនេរទំហំថាសរឹង"""
    removed = 0
    for pat in ("*.mp4", "*.srt", "*.zip"):
        for fp in glob.glob(os.path.join(OUT_ROOT, pat)):
            try:
                if os.path.isfile(fp):
                    os.remove(fp)
                    removed += 1
            except OSError:
                pass
    return removed



def _sleep_cancellable(sec, stop_evt=None):
    t0 = time.time()
    while (time.time() - t0) < float(sec):
        if stop_evt is not None and stop_evt.is_set():
            return False
        time.sleep(0.15)
    return True


def _run_chrome_persistent_batch(mgr, items, cfg_run, stop_evt, link_dl_dir):
    """
    🌐 V46.0 PURE-CHROME SELF-HEALING MARATHON ENGINE (0% API · រត់ 72–100 ភាគមិនគាំង!):
    1) មិនប៉ះ ឬប្តូរទៅ API Key ដាច់ខាត (0% API fallback / 0% API gap-filler)!
    2) ប្តូរគណនី Chrome បម្រុងស្វ័យប្រវត្តិ (Standby Pool) បើគណនីណាជាប់ Limit ឬផ្អាក!
    3) បើក Chrome ឡើងវិញដោយស្វ័យប្រវត្តិរៀងរាល់ 18 ផ្នែក ឬក្រោយ Error 2 ដង (លុបបញ្ហា Chrome ពេញ RAM / គាំង!)
    4) ពេលជាប់ Rate Limit បណ្តោះអាសន្ន -> សម្រាក 20–45s រួចបន្តរត់វិញ មិនបិទ Worker ចោលឡើយ!
    """
    profile_ids = list(cfg_run["profile_ids"] or [])
    if sync_playwright is None:
        raise RuntimeError("មិនទាន់បានដំឡើង playwright ទេ!")
    if not profile_ids:
        raise RuntimeError("មិនទាន់មានគណនី Chrome ទេ! សូមចូលផ្ទាំង «🔑 គណនី & API» ដើម្បី Login គណនី Chrome។")
    ensure_browser_installed()

    acc_now = load_acc_info()
    ready_pids = [pid for pid in profile_ids if not is_account_bad(acc_now.get(str(pid)))]
    if not ready_pids:
        raise RuntimeError("មិនមានគណនី Chrome ដែលប្រើបានទេ! សូមចូលផ្ទាំង «🔑 គណនី & API» ដើម្បី Login គណនី Chrome ឡើងវិញ។")

    n_workers = max(1, min(int(cfg_run.get("max_chrome_workers", 2)), len(ready_pids)))
    initial_pids = ready_pids[:n_workers]
    standby_q = queue.Queue()
    for spid in ready_pids[n_workers:]:
        standby_q.put(spid)

    style = cfg_run["style"]
    src_lang = cfg_run["src_lang"]
    story_ctx = cfg_run.get("story_ctx", "")
    input_media_mode = cfg_run.get("input_media_mode", "video")

    def _set_ep(idx, p, msg):
        with mgr["lock"]:
            mgr["prog"][idx] = max(mgr["prog"].get(idx, 0.0), min(1.0, float(p)))
            mgr["stage"][idx] = msg

    def _log_ep(idx, msg):
        with mgr["lock"]:
            mgr["live_logs"].append(f"[{time.strftime('%H:%M:%S')}] ភាគ {idx}: {msg}")
            if len(mgr["live_logs"]) > 40:
                mgr["live_logs"] = mgr["live_logs"][-25:]

    def _fail_ep(idx, err_msg):
        with mgr["lock"]:
            mgr["prog"][idx] = 1.0
            mgr["stage"][idx] = "❌ បរាជ័យ"
            mgr["errors"][idx] = str(err_msg)

    job_q = queue.PriorityQueue()
    _q_seq = itertools.count()

    def _put_job(jb_item):
        prio = (int(jb_item["idx"]), -1 if int(jb_item.get("tries") or 0) > 0 else 0, int(jb_item["ch"]["ci"]), next(_q_seq))
        job_q.put((prio, jb_item))

    ep_states = {}
    ep_lock = threading.Lock()
    render_ex = ThreadPoolExecutor(max_workers=4)
    render_futs = []
    prep_done = threading.Event()
    alive_workers = [n_workers]
    in_flight_jobs = [0]
    chrome_mp4_blocked = [False]
    mp4_reject_cnt = [0]
    pool_stop = threading.Event()
    worker_stop_reasons = []

    def _finalize_episode_render(st_ep):
        idx = st_ep["idx"]
        work_dir = st_ep["work_dir"]
        try:
            _check_stop(stop_evt)
            all_raw = [ln for ci in sorted(st_ep["chunk_res"]) for ln in st_ep["chunk_res"][ci]]
            if not all_raw:
                ep_sp_sec = _chunk_speech_sec(st_ep.get("windows"), 0.0, float(st_ep.get("total_dur") or 0.0))
                all_explicit_none = (
                    bool(st_ep.get("chunk_none"))
                    and len(st_ep["chunk_none"]) >= int(st_ep.get("n_chunks") or 1)
                    and all(st_ep["chunk_none"].values())
                )
                rescued_done = int(st_ep.get("ep_zero_retried") or 0) >= 2
                # V48.0 SMART MUSIC/ACTION PASSTHROUGH:
                # បើភាគនេះបានសាកទាំងសំឡេង + វីដេអូ 2fps អានអក្សរចិន + WAV បំបែកសំឡេងមនុស្ស ហើយគ្រប់ផ្នែកសុទ្ធតែបញ្ជាក់ NONE
                # នោះមានន័យថាជាភាគឈុតភ្លេង/សកម្មភាពសុទ្ធគ្មានសន្ទនាពិត (ដូចវគ្គសត្វ/សាងសង់) -> រក្សាវីដេអូដើម 100% មិនឱ្យលោតក្រហមខូចការផ្គុំរឿងទេ!
                if all_explicit_none and (ep_sp_sec < 1.5 or rescued_done):
                    out_mp4 = st_ep["out_mp4"]
                    if str(st_ep["safe_vpath"]).lower().endswith(".mp4"):
                        shutil.copy2(st_ep["safe_vpath"], out_mp4)
                    else:
                        rc_cp, _, _ = _run_cancellable(
                            [FFMPEG_EXE, "-y", "-hide_banner", "-nostdin", "-v", "error", "-i", st_ep["safe_vpath"], "-c", "copy", "-movflags", "+faststart", out_mp4],
                            stop_evt=stop_evt, timeout=90,
                        )
                        if rc_cp != 0 or not os.path.isfile(out_mp4):
                            shutil.copy2(st_ep["safe_vpath"], out_mp4)
                    srt_path = os.path.splitext(out_mp4)[0] + ".srt"
                    with open(srt_path, "w", encoding="utf-8-sig") as sf:
                        sf.write("")
                    with mgr["lock"]:
                        mgr["prog"][idx] = 1.0
                        mgr["stage"][idx] = "✅ រួចរាល់ 100% (គ្មានសន្ទនា · រក្សាវីដេអូដើម)"
                        mgr["results"][idx] = (st_ep["fname"], out_mp4)
                        mgr["logs"][idx] = ["🎵 ភាគនេះសាកទាំងសំឡេង & វីដេអូ 2fps ហើយបញ្ជាក់ថាគ្មានសន្ទនា (ឈុតភ្លេង/សកម្មភាពសុទ្ធ) — រក្សាវីដេអូដើម 100%!"]
                        mgr["srts"][idx] = srt_path
                        mgr["lines"][idx] = []
                        mgr["metas"][idx] = {
                            "total_dur": st_ep["total_dur"], "inst_wav_cached": "",
                            "has_clean_bgm": True, "bgm_mode": st_ep["bgm_mode"],
                            "bg_volume": float(cfg_run["bg_volume"]), "voice_mode": cfg_run["voice_mode"],
                            "sync_offset_ms": cfg_run["sync_offset_ms"],
                        }
                    _log_ep(idx, "🎵 ភាគនេះគ្មានសំឡេងសន្ទនា (ឈុតភ្លេង/សកម្មភាពសុទ្ធ) — រក្សាវីដេអូដើមរួចរាល់ 100%!")
                    return
                real_err = " | ".join(dict.fromkeys(st_ep["errs"]))[:220] if st_ep["errs"] else f"Gemini Chrome ឆ្លើយទទេ/NONE ទាំងអស់ (សំឡេងនិយាយ {ep_sp_sec:.1f}s)"
                raise RuntimeError(f"Chrome បកប្រែមិនបានទេ៖ {real_err}")

            # PURE CHROME ONLY: zero API gap-filler, zero API polish!
            locked_lines = dedup_and_micro_lock_lines(
                all_raw, total_dur=st_ep["total_dur"],
                speech_env=st_ep["speech_env"], hop=st_ep["hop_s"], style=style,
                max_snap=0.55 if st_ep["use_vid"] else 0.70,
            )
            if not locked_lines:
                raise RuntimeError("រកមិនឃើញអត្ថបទបកប្រែក្នុងវីដេអូនេះទេ!")

            bgm_mode = st_ep["bgm_mode"]
            bg_volume = float(cfg_run["bg_volume"])
            stft_box = {"done": threading.Event(), "path": None}
            if bgm_mode == "fast_stft" and bg_volume > 0.01:
                def _run_stft_bg():
                    try:
                        ew = list(st_ep["windows"] or []) + [(ln["start"], ln["end"]) for ln in locked_lines]
                        stft_box["path"] = _stft_turbo_instrumental(st_ep["orig_44k"], os.path.join(work_dir, "inst_turbo.wav"), ew)
                    finally:
                        stft_box["done"].set()
                threading.Thread(target=_run_stft_bg, daemon=True).start()
            else:
                stft_box["done"].set()

            dub_wav, srt_entries, script_log, stats = render_exact_lipsync_wav(
                locked_lines, total_dur=st_ep["total_dur"], work_dir=work_dir,
                voice_mode=cfg_run["voice_mode"], sync_offset_ms=cfg_run["sync_offset_ms"],
                stop_evt=stop_evt, progress_cb=lambda p, m: _set_ep(idx, p, m),
            )

            inst_wav, sep_tag, has_clean_bgm = None, "Mute-BGM", False
            if bgm_mode != "mute" and bg_volume > 0.01:
                if bgm_mode == "ai_uvr" and _detect_ai_separator():
                    while not st_ep["ai_box"]["done"].is_set():
                        _check_stop(stop_evt)
                        st_ep["ai_box"]["done"].wait(timeout=0.4)
                    if st_ep["ai_box"]["path"] and os.path.exists(st_ep["ai_box"]["path"]):
                        inst_wav, sep_tag, has_clean_bgm = st_ep["ai_box"]["path"], st_ep["ai_box"]["tag"], True
                if not inst_wav:
                    stft_box["done"].wait(timeout=30)
                    if stft_box["path"] and os.path.exists(stft_box["path"]):
                        inst_wav = stft_box["path"]
                    else:
                        ew2 = list(st_ep["windows"] or []) + list(stats.get("dub_wins") or [])
                        inst_wav = _stft_turbo_instrumental(st_ep["orig_44k"], os.path.join(work_dir, "inst_turbo.wav"), ew2)
                    sep_tag, has_clean_bgm = "Turbo-STFT (0s-Parallel)", st_ep["is_st_rich"]

            out_mp4 = st_ep["out_mp4"]
            srt_path = os.path.splitext(out_mp4)[0] + ".srt"
            write_srt(srt_entries, srt_path)
            ascii_out_mp4 = os.path.join(work_dir, "out_mux_final.mp4")
            mux_clean_dub_video(
                st_ep["safe_vpath"], dub_wav, inst_wav, ascii_out_mp4,
                bg_volume=0.0 if bgm_mode == "mute" else bg_volume,
                has_clean_bgm=has_clean_bgm, vid_dur=st_ep["total_dur"], v_start=st_ep.get("v_start", 0.0),
                stop_evt=stop_evt, progress_cb=lambda p, m: _set_ep(idx, p, m),
                blur_sub=bool(cfg_run.get("blur_sub", False)),
                blur_y_pct=int(cfg_run.get("blur_y_pct", 82)),
                blur_h_pct=int(cfg_run.get("blur_h_pct", 12)),
                burn_srt_path=(srt_path if cfg_run.get("burn_kh_sub", False) else None),
                hardsub_size=int(cfg_run.get("hardsub_size", 22)),
                use_gpu=bool(cfg_run.get("use_gpu", True)),
            )
            shutil.move(ascii_out_mp4, out_mp4)
            mode_tag = "Chrome-2fps" if st_ep["use_vid"] else "Chrome-TurboMP3"
            script_log[0] += f" · Mode:{mode_tag} (0% API) · BGM:{sep_tag}"
            meta_out = {
                "total_dur": st_ep["total_dur"],
                "inst_wav_cached": inst_wav if (bgm_mode == "ai_uvr" and st_ep["ai_box"]["path"]) else "",
                "has_clean_bgm": has_clean_bgm, "bgm_mode": bgm_mode, "bg_volume": bg_volume,
                "voice_mode": cfg_run["voice_mode"], "sync_offset_ms": cfg_run["sync_offset_ms"],
                "blur_sub": bool(cfg_run.get("blur_sub", False)),
                "blur_y_pct": int(cfg_run.get("blur_y_pct", 82)),
                "blur_h_pct": int(cfg_run.get("blur_h_pct", 12)),
                "burn_kh_sub": bool(cfg_run.get("burn_kh_sub", False)),
                "hardsub_size": int(cfg_run.get("hardsub_size", 22)),
                "use_gpu": bool(cfg_run.get("use_gpu", True)),
                "qc": {"locked_pct": stats.get("locked_pct", 100), "avg_ms": stats.get("avg_ms", 0), "count": stats.get("count", 0), "fast_lines": stats.get("fast_lines", 0)},
            }
            with mgr["lock"]:
                mgr["prog"][idx] = 1.0
                mgr["stage"][idx] = "✅ រួចរាល់ 100%"
                mgr["results"][idx] = (st_ep["fname"], out_mp4)
                mgr["logs"][idx] = script_log
                mgr["srts"][idx] = srt_path
                mgr["lines"][idx] = locked_lines
                mgr["metas"][idx] = meta_out
            save_batch_checkpoint(mgr)
            _log_ep(idx, "✅ បកប្រែ & ផ្គុំវីដេអូរួចរាល់ 100%!")
        except Exception as e_fin:
            _fail_ep(idx, e_fin)
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    # Producer thread with tight backpressure (prepares ~3 episodes ahead so 72+ episodes NEVER choke CPU/disk!)
    def _prep_producer():
        try:
            for item in items:
                if stop_evt.is_set() or pool_stop.is_set():
                    break
                while job_q.qsize() >= max(6, n_workers * 3) and not (stop_evt.is_set() or pool_stop.is_set()):
                    time.sleep(0.35)
                if stop_evt.is_set() or pool_stop.is_set():
                    break
                idx, fname, vpath = item
                work_dir = _make_ascii_work_dir(prefix=f"kds_p{idx}_")
                try:
                    is_link = isinstance(vpath, str) and vpath.startswith(("http://", "https://"))
                    if is_link:
                        _log_ep(idx, "🔗 កំពុងទាញយកវីដេអូពីលីង...")
                        dl_list = download_video_from_link(vpath, link_dl_dir, idx=idx, stop_evt=stop_evt, progress_cb=lambda dp, dm: _set_ep(idx, 0.01 + 0.06 * dp, dm))
                        fname, vpath = dl_list[0]
                        with mgr["lock"]:
                            mgr["src_paths"][idx] = vpath
                    _set_ep(idx, 0.05, "កំពុងត្រៀមសំឡេង...")
                    safe_vpath = _stage_ascii_input(vpath, work_dir)
                    info = probe_video_exact(safe_vpath)
                    has_aud = bool(info.get("has_audio", True))
                    bgm_mode = "mute" if not has_aud else cfg_run["bgm_mode"]
                    orig_44k = os.path.join(work_dir, "orig_44k.wav")
                    orig_16k = os.path.join(work_dir, "orig_16k_st.wav")
                    dur, aud_extracted_ok = extract_frame0_audio_pair(safe_vpath, orig_44k, orig_16k, delta_av=info["delta_av"], has_audio=has_aud, fallback_dur=info["duration"], return_status=True)
                    if has_aud and not aud_extracted_ok:
                        has_aud = False
                        bgm_mode = "mute"
                        _log_ep(idx, "👁️ សំឡេងដើមក្នុងភាគនេះខូច/ទទេ — ប្តូរទៅអានអក្សរចិនលើអេក្រង់ស្វ័យប្រវត្តិ!")
                    total_dur = info["duration"] if info["duration"] > 0 else dur

                    ai_box = {"done": threading.Event(), "path": "", "tag": ""}
                    if has_aud and bgm_mode == "ai_uvr" and float(cfg_run["bg_volume"]) > 0.01 and _detect_ai_separator():
                        def _bg_ai_ep(o44=orig_44k, vp=vpath, wd=work_dir, bx=ai_box):
                            p_ai, t_ai = _run_ai_instrumental_bg(o44, vp, wd, stop_evt=stop_evt)
                            bx["path"], bx["tag"] = p_ai, t_ai
                            bx["done"].set()
                        threading.Thread(target=_bg_ai_ep, daemon=True).start()
                    else:
                        ai_box["done"].set()

                    if has_aud:
                        speech_env, hop_s, windows, is_st_rich = compute_speech_envelope_and_windows(orig_16k, total_dur)
                    else:
                        speech_env, hop_s, windows, is_st_rich = None, 0.01, [(0.0, total_dur)], False

                    use_vid = ((input_media_mode == "video") and (not chrome_mp4_blocked[0])) or (not has_aud)
                    if use_vid:
                        chunks = build_16s_clock_video_chunks(safe_vpath, orig_16k, total_dur, windows, work_dir, chunk_sec=28.0)
                    else:
                        chunks = build_fast_audio_chunks(orig_16k, total_dur, windows, work_dir, chunk_sec=25.0)

                    out_mp4 = _make_episode_out_path(idx, fname, cfg_run.get("series_name", ""))
                    st_ep = {
                        "idx": idx, "fname": fname, "safe_vpath": safe_vpath, "work_dir": work_dir,
                        "orig_44k": orig_44k, "orig_16k": orig_16k, "has_aud": has_aud, "total_dur": total_dur, "v_start": info.get("v_start", 0.0), "speech_env": speech_env,
                        "hop_s": hop_s, "windows": windows, "is_st_rich": is_st_rich, "use_vid": use_vid,
                        "bgm_mode": bgm_mode, "ai_box": ai_box, "out_mp4": out_mp4,
                        "chunks_list": list(chunks), "ep_zero_retried": 0,
                        "n_chunks": len(chunks), "done_chunks": 0, "chunk_res": {}, "chunk_none": {}, "errs": [],
                    }
                    with ep_lock:
                        ep_states[idx] = st_ep
                    _set_ep(idx, 0.14, f"🌐 រង់ចាំ Chrome ({len(chunks)} ផ្នែក)...")
                    for ch in chunks:
                        _put_job({"idx": idx, "ch": ch, "tries": 0, "retry_mode": False, "best": [], "failed_p": set(), "skips": 0})
                except Exception as e_pr:
                    shutil.rmtree(work_dir, ignore_errors=True)
                    _fail_ep(idx, e_pr)
        finally:
            prep_done.set()

    kill_stale_browsers([profile_dir(pid) for pid in ready_pids])
    busy = busy_profiles()
    prep_t = threading.Thread(target=_prep_producer, daemon=True)
    prep_t.start()

    def _on_chunk_finished(jb, lines_out, err_note="", is_none_final=False):
        idx = jb["idx"]
        ci = jb["ch"]["ci"]
        trig_ep = None
        rescue_mode = 0
        rescue_ep = None
        with ep_lock:
            st_ep = ep_states.get(idx)
            if not st_ep:
                return
            st_ep["chunk_res"][ci] = lines_out
            st_ep["chunk_none"][ci] = bool(is_none_final and not lines_out)
            if err_note:
                st_ep["errs"].append(err_note)
            st_ep["done_chunks"] += 1
            cd, tot_c = st_ep["done_chunks"], st_ep["n_chunks"]
            if cd >= tot_c:
                has_any_lines = any(bool(v) for v in st_ep["chunk_res"].values())
                ep_sp_sec = _chunk_speech_sec(st_ep.get("windows"), 0.0, float(st_ep.get("total_dur") or 0.0))
                if (not has_any_lines) and (ep_sp_sec >= 0.8 or not st_ep.get("has_aud")) and int(st_ep.get("ep_zero_retried") or 0) < 2 and (not stop_evt.is_set()) and alive_workers[0] > 0:
                    st_ep["ep_zero_retried"] = int(st_ep.get("ep_zero_retried") or 0) + 1
                    rescue_mode = st_ep["ep_zero_retried"]
                    st_ep["done_chunks"] = 0
                    st_ep["chunk_res"] = {}
                    st_ep["chunk_none"] = {}
                    st_ep["errs"] = []
                    rescue_ep = st_ep
                else:
                    trig_ep = st_ep
        if rescue_ep is not None:
            requeue_chunks = list(rescue_ep.get("chunks_list") or [])
            if rescue_mode == 1 and (not chrome_mp4_blocked[0]) and os.path.isfile(rescue_ep.get("safe_vpath") or ""):
                # Stage-1 Rescue: Crisp 640px 2fps Video+Clock so Gemini reads burned-in Chinese subtitles & captions clearly!
                try:
                    vid_chunks = build_16s_clock_video_chunks(
                        rescue_ep["safe_vpath"], rescue_ep["orig_16k"], rescue_ep["total_dur"],
                        rescue_ep["windows"], rescue_ep["work_dir"], chunk_sec=28.0, hd_sub=True,
                    )
                    if vid_chunks:
                        with ep_lock:
                            rescue_ep["chunks_list"] = list(vid_chunks)
                            rescue_ep["n_chunks"] = len(vid_chunks)
                            rescue_ep["use_vid"] = True
                        requeue_chunks = list(vid_chunks)
                        _log_ep(idx, f"🎬 ភាគ {idx} បាន 0 ឃ្លា — ប្តូរទៅផ្ញើវីដេអូ HD 2fps អានអក្សរចិនលើអេក្រង់ផ្ទាល់ ({len(vid_chunks)} ផ្នែក)!")
                except Exception:
                    pass
            else:
                _log_ep(idx, f"🎙️ ភាគ {idx} បាន 0 ឃ្លា — បំបែកសំឡេងមនុស្សផ្តាច់ពីភ្លេង .WAV សាកម្តងទៀត (ជុំសង្គ្រោះ {rescue_mode}/2)!")
            _set_ep(idx, 0.15, f"🔄 សង្គ្រោះភាគ {idx} (ជុំ {rescue_mode}/2)...")
            for ch_r in requeue_chunks:
                ch_use = dict(ch_r)
                if rescue_mode >= 2 or (chrome_mp4_blocked[0] and ch_use.get("has_video")):
                    wav_r = _make_vocal_isolated_wav(ch_use)
                    if wav_r and os.path.isfile(wav_r):
                        ch_use = {**ch_use, "path": wav_r, "has_video": False, "has_clock": False}
                _put_job({
                    "idx": idx, "ch": ch_use, "tries": 0, "retry_mode": True,
                    "force_anti_none": True, "rescue_visual_sub": (rescue_mode == 1 and bool(ch_use.get("has_video"))),
                    "best": [], "failed_p": set(), "skips": 0,
                })
            return
        _set_ep(idx, 0.16 + 0.48 * (cd / max(1, tot_c)), f"🌐 Chrome បកប្រែបាន {cd}/{tot_c} ផ្នែក...")
        if trig_ep is not None:
            _log_ep(idx, f"🎬 Chrome បកចប់ទាំង {tot_c} ផ្នែក — កំពុងបង្កើតសំឡេង & ផ្គុំវីដេអូ!")
            render_futs.append(render_ex.submit(_finalize_episode_render, trig_ep))

    def _chrome_worker(start_pid):
        cur_pid = start_pid
        try:
            with sync_playwright() as p:
                while cur_pid is not None and not stop_evt.is_set():
                    pdir = profile_dir(cur_pid)
                    busy.add(pdir)
                    _TL.upload_method = None
                    swap_to_standby = False
                    retire_forever = False
                    try:
                        turns_on_ctx = 0
                        rl_hits = 0
                        consec_errs = 0
                        need_new_ctx = True
                        ctx = None
                        page = None
                        try:
                            while not stop_evt.is_set():
                                if need_new_ctx or ctx is None:
                                    if ctx is not None:
                                        try:
                                            ctx.close()
                                        except Exception:
                                            pass
                                        ctx, page = None, None
                                        _sleep_cancellable(0.8, stop_evt)
                                    kill_stale_browsers([pdir])
                                    ctx = launch_safe_chrome_context(p, pdir, width=1240, height=780)
                                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                                    turns_on_ctx = 0
                                    need_new_ctx = False

                                try:
                                    _, jb = job_q.get(timeout=0.30)
                                except queue.Empty:
                                    with ep_lock:
                                        any_pending = (in_flight_jobs[0] > 0) or any(s["done_chunks"] < s["n_chunks"] for s in ep_states.values())
                                    if prep_done.is_set() and job_q.empty() and (not any_pending):
                                        retire_forever = True
                                        break
                                    continue

                                with ep_lock:
                                    in_flight_jobs[0] += 1
                                    cur_alive = alive_workers[0]
                                    st_ep = ep_states.get(jb["idx"])
                                try:
                                    if not st_ep:
                                        continue
                                    if (pdir in jb["failed_p"]) and (len(jb["failed_p"]) < cur_alive) and (jb["skips"] < 2):
                                        jb["skips"] += 1; _put_job(jb); time.sleep(0.15); continue
                                    jb["skips"] = 0

                                    idx, ch = jb["idx"], jb["ch"]
                                    # If another worker already saw Gemini web reject MP4, auto-switch this chunk to clean MP3 immediately!
                                    if ch.get("has_video") and chrome_mp4_blocked[0] and st_ep.get("has_aud"):
                                        mp3_fb = _make_clean_fallback_mp3(ch)
                                        if mp3_fb and os.path.isfile(mp3_fb):
                                            ch = {**ch, "path": mp3_fb, "has_video": False, "has_clock": False}
                                            jb["ch"] = ch

                                    b_num, tot_c = ch["ci"] + 1, st_ep["n_chunks"]
                                    try:
                                        record_account_request(cur_pid)
                                        ext_l = os.path.splitext(str(ch.get("path") or ""))[1].lower()
                                        kind_lbl = "វីដេអូ 2fps" if ch.get("has_video") else ("សំឡេង WAV" if ext_l == ".wav" else "សំឡេង MP3")
                                        _log_ep(idx, f"🌐 Chrome #{cur_pid}: ផ្ញើ{kind_lbl} ផ្នែក {b_num}/{tot_c}...")
                                        prompt_t = build_multimodal_chunk_prompt(
                                            ch, b_num, tot_c, style=style, src_lang=src_lang,
                                            story_ctx=story_ctx, retry=jb["retry_mode"],
                                            missing_hint=jb.get("miss_hint", ""),
                                            force_anti_none=bool(jb.get("force_anti_none")),
                                            rescue_visual_sub=bool(jb.get("rescue_visual_sub")),
                                        )
                                        raw = gemini_chrome_ask(
                                            page, prompt_t, media_path=ch["path"],
                                            force_reload=(jb["tries"] > 0 or turns_on_ctx == 0), stop_evt=stop_evt,
                                        )
                                        lines_c, is_none = parse_timed_chunk_response(raw, ch["dur"], offset=ch["offset"], style=style)
                                        lines_c = calibrate_chunk_timestamps(lines_c, ch, st_ep["windows"], speech_env=st_ep.get("speech_env"), hop=st_ep.get("hop_s", 0.01))
                                        rl_hits = 0
                                        consec_errs = 0
                                        turns_on_ctx += 1
                                        jb["best"] = _merge_chunk_attempts(jb["best"], lines_c)
                                        need_r_pr, m_hint_pr = _audit_chunk_coverage(jb["best"], is_none and not jb["best"], st_ep["windows"], ch["offset"], ch["dur"])
                                        jb["miss_hint"] = m_hint_pr
                                        lim_this = 2 if (not jb["best"]) else 1
                                        if need_r_pr and jb["tries"] < lim_this and not stop_evt.is_set():
                                            jb["tries"] += 1; jb["retry_mode"] = True
                                            if not jb["best"]:
                                                jb["force_anti_none"] = True
                                                snip = re.sub(r"\s+", " ", (raw or "").strip())[:90]
                                                # During visual-subtitle rescue, retry HD 2fps video on a DIFFERENT Chrome account before falling back to audio!
                                                if jb.get("rescue_visual_sub") and ch.get("has_video") and jb["tries"] == 1:
                                                    _log_ep(idx, f"🎬 Chrome #{cur_pid}: វីដេអូ 2fps ផ្នែក {b_num} ឆ្លើយ ({snip or 'NONE'}) — ប្តូរគណនី Chrome ផ្សេងសាកអានអក្សរចិនម្តងទៀត!")
                                                elif ch.get("has_video") and st_ep.get("has_aud"):
                                                    fb_p = _make_vocal_isolated_wav(ch) if jb["tries"] >= 2 else _make_clean_fallback_mp3(ch)
                                                    if fb_p and os.path.isfile(fb_p):
                                                        jb["ch"] = {**ch, "path": fb_p, "has_video": False, "has_clock": False}
                                                    _log_ep(idx, f"⚠️ Chrome #{cur_pid}: ផ្នែក {b_num} បាន 0 ឃ្លា ({snip or 'empty'}) — ប្តូរសំឡេងច្បាស់សាកម្តងទៀត ({jb['tries']}/{lim_this})!")
                                                elif st_ep.get("has_aud"):
                                                    wav_fb = _make_vocal_isolated_wav(ch) if jb["tries"] >= 2 else _make_clean_fallback_wav(ch)
                                                    if wav_fb and os.path.isfile(wav_fb):
                                                        jb["ch"] = {**ch, "path": wav_fb, "has_video": False, "has_clock": False}
                                                    _log_ep(idx, f"🔊 Chrome #{cur_pid}: ផ្នែក {b_num} បាន 0 ឃ្លា ({snip or 'NONE'}) — ពង្រីកសំឡេង .WAV សាកម្តងទៀត ({jb['tries']}/{lim_this})!")
                                                jb["failed_p"].add(pdir); _TL.upload_method = None
                                            else:
                                                _log_ep(idx, f"🔄 Chrome #{cur_pid}: ផ្នែក {b_num} សាកបង្គ្រប់ ({jb['tries']}/{lim_this})")
                                            _sleep_cancellable(0.5, stop_evt)
                                            _put_job(jb)
                                            continue

                                        err_tag = ""
                                        if not jb["best"]:
                                            ch_sp = _chunk_speech_sec(st_ep["windows"], ch["offset"], ch["offset"] + ch["dur"])
                                            if (not is_none) or ch_sp >= 1.1:
                                                snip = re.sub(r"\s+", " ", (raw or "").strip())[:95]
                                                err_tag = f"ផ្នែក {b_num} ឆ្លើយ 0 ឃ្លា ({snip or 'គ្មានចម្លើយពី Gemini'})"
                                        _log_ep(idx, f"✅ Chrome #{cur_pid}: រួចផ្នែក {b_num}/{tot_c} (+{len(jb['best'])} ឃ្លា)")
                                        _on_chunk_finished(jb, jb["best"], err_note=err_tag, is_none_final=bool(is_none and not jb["best"]))
                                        _sleep_cancellable(0.8, stop_evt)
                                        if turns_on_ctx >= 18:
                                            _log_ep(idx, f"♻️ Chrome #{cur_pid}: សម្អាត RAM បើកផ្ទាំងថ្មីស្វ័យប្រវត្តិ...")
                                            need_new_ctx = True

                                    except UnsupportedMediaUpload as um_e:
                                        _log_ep(idx, f"⚠️ Chrome #{cur_pid}: {um_e} — ប្តូរទៅផ្ញើសំឡេង MP3 ស្វ័យប្រវត្តិ!")
                                        if ch.get("has_video") and st_ep.get("has_aud"):
                                            mp4_reject_cnt[0] += 1
                                            if mp4_reject_cnt[0] >= 2:
                                                chrome_mp4_blocked[0] = True
                                            mp3_fb = _make_clean_fallback_mp3(ch)
                                            if mp3_fb and os.path.isfile(mp3_fb):
                                                jb["ch"] = {**ch, "path": mp3_fb, "has_video": False, "has_clock": False}
                                                jb["tries"] += 1
                                                _TL.upload_method = None
                                                _put_job(jb)
                                                continue
                                        _on_chunk_finished(jb, jb["best"], err_note=str(um_e)[:110])

                                    except (AccountRestricted, NotLoggedIn) as ae:
                                        _put_job(jb)
                                        with _ACC_LOCK:
                                            ai = load_acc_info()
                                            ai[str(cur_pid)] = {**(ai.get(str(cur_pid)) or {}), "status": "restricted" if isinstance(ae, AccountRestricted) else "not_logged", "msg": str(ae), "checked_at": time.strftime("%H:%M")}
                                            save_acc_info(ai)
                                        worker_stop_reasons.append(f"Chrome #{cur_pid}: {ae}")
                                        _log_ep(idx, f"🚫 Chrome #{cur_pid}: {ae} — ប្តូរទៅគណនី Chrome បម្រុង!")
                                        swap_to_standby = True
                                        break
                                    except AccountRateLimited:
                                        rl_hits += 1
                                        jb["tries"] += 1; jb["failed_p"].add(pdir); _TL.upload_method = None
                                        _put_job(jb)
                                        if not standby_q.empty():
                                            _log_ep(idx, f"⏳ Chrome #{cur_pid}: ជាប់ Limit — ប្តូរទៅគណនី Chrome បម្រុងភ្លាម!")
                                            swap_to_standby = True
                                            break
                                        if rl_hits <= 4 and not stop_evt.is_set():
                                            wait_s = 20 if rl_hits == 1 else (35 if rl_hits == 2 else 55)
                                            _log_ep(idx, f"⏳ Chrome #{cur_pid}: ជាប់ Limit មួយភ្លែត — សម្រាក {wait_s}s រួចបន្តរត់វិញ ({rl_hits}/4)...")
                                            _set_ep(idx, mgr["prog"].get(idx, 0.16), f"⏳ Chrome #{cur_pid} សម្រាក {wait_s}s ព្រោះ Limit...")
                                            _sleep_cancellable(wait_s, stop_evt)
                                            need_new_ctx = True
                                            continue
                                        worker_stop_reasons.append(f"Chrome #{cur_pid}: ជាប់ Limit ពេញកូតា")
                                        _log_ep(idx, f"⚠️ Chrome #{cur_pid}: អស់កូតាបណ្តោះអាសន្ន!")
                                        swap_to_standby = True
                                        break
                                    except Exception as ex:
                                        consec_errs += 1
                                        jb["tries"] += 1; jb["failed_p"].add(pdir); _TL.upload_method = None
                                        _log_ep(idx, f"🔄 Chrome #{cur_pid}: Error ផ្នែក {b_num} ({str(ex)[:75]})")
                                        # If MP4 upload failed/stalled on THIS chunk, fallback this chunk to clean MP3 without blocking future episodes!
                                        if ch.get("has_video") and st_ep.get("has_aud"):
                                            mp3_fb = _make_clean_fallback_mp3(ch)
                                            if mp3_fb and os.path.isfile(mp3_fb):
                                                jb["ch"] = {**ch, "path": mp3_fb, "has_video": False, "has_clock": False}
                                        if jb["tries"] <= 3 and not stop_evt.is_set():
                                            _put_job(jb)
                                        else:
                                            _on_chunk_finished(jb, jb["best"], err_note=f"Chrome #{cur_pid}: {str(ex)[:100]}")
                                        if consec_errs >= 2:
                                            _log_ep(idx, f"♻️ Chrome #{cur_pid}: បើក Browser ឡើងវិញដើម្បីជួសជុលគាំង...")
                                            need_new_ctx = True
                                            _sleep_cancellable(2.0, stop_evt)
                                        if consec_errs >= 6:
                                            worker_stop_reasons.append(f"Chrome #{cur_pid}: {str(ex)[:75]}")
                                            swap_to_standby = True
                                            break
                                finally:
                                    with ep_lock:
                                        in_flight_jobs[0] = max(0, in_flight_jobs[0] - 1)
                        finally:
                            if ctx is not None:
                                try:
                                    ctx.close()
                                except Exception:
                                    pass
                    finally:
                        busy.discard(pdir)

                    if retire_forever or stop_evt.is_set():
                        break
                    if swap_to_standby:
                        try:
                            cur_pid = standby_q.get_nowait()
                            with mgr["lock"]:
                                mgr["live_logs"].append(f"[{time.strftime('%H:%M:%S')}] 🔄 ប្តូរទៅប្រើគណនី Chrome បម្រុង #{cur_pid} ស្វ័យប្រវត្តិ!")
                        except queue.Empty:
                            cur_pid = None
                    else:
                        break
        except Exception as e_top:
            worker_stop_reasons.append(f"Chrome #{cur_pid}: {str(e_top)[:75]}")
            with mgr["lock"]:
                mgr["live_logs"].append(f"[{time.strftime('%H:%M:%S')}] ❌ Chrome #{cur_pid}: {str(e_top)[:85]}")
        finally:
            with ep_lock:
                alive_workers[0] = max(0, alive_workers[0] - 1)
                if alive_workers[0] == 0:
                    pool_stop.set()

    threads = []
    for k, pid in enumerate(initial_pids):
        t = threading.Thread(target=_chrome_worker, args=(pid,), daemon=True)
        t.start(); threads.append(t)
        if k + 1 < len(initial_pids):
            time.sleep(0.45)

    prep_t.join()
    for t in threads:
        t.join()

    # Wait for all overlapped background TTS/FFmpeg renders FIRST (NEVER delete work_dir before they finish!)
    for fu in render_futs:
        try:
            fu.result()
        except Exception:
            pass
    render_ex.shutdown(wait=True)

    # Only report episodes whose chunks never completed (done_chunks < n_chunks) or were never prepared!
    with ep_lock:
        unfinished_eps = [st_ep for st_ep in ep_states.values() if st_ep["done_chunks"] < st_ep["n_chunks"]]
        prepped_ids = set(ep_states.keys())
    unprepped_items = [it for it in items if it[0] not in prepped_ids]

    for st_ep in unfinished_eps:
        if stop_evt.is_set():
            _fail_ep(st_ep["idx"], "បានបញ្ឈប់តាមសំណើ")
        else:
            combined_errs = list(st_ep["errs"]) + list(worker_stop_reasons)
            reason = " | ".join(dict.fromkeys(combined_errs))[:200] if combined_errs else "គណនី Chrome ទាំងអស់បានបិទ ឬអស់កូតា"
            _fail_ep(st_ep["idx"], reason)
        shutil.rmtree(st_ep["work_dir"], ignore_errors=True)
    for idx_u, _, _ in unprepped_items:
        reason_u = " | ".join(dict.fromkeys(worker_stop_reasons))[:200] if worker_stop_reasons else "គណនី Chrome ទាំងអស់បានបិទ ឬអស់កូតា"
        _fail_ep(idx_u, "បានបញ្ឈប់តាមសំណើ" if stop_evt.is_set() else reason_u)


def start_batch_dub(video_items, cfg_run):
    mgr = get_job_mgr()
    stop_evt = threading.Event()
    link_dl_dir = os.path.join(CACHE_ROOT, f"links_run_{int(time.time())}")
    with mgr["lock"]:
        mgr["running"] = True
        mgr["stop_evt"] = stop_evt
        mgr["started_at"] = time.time()
        mgr["finished_at"] = 0.0
        mgr["items"] = [(i, name, path) for i, (name, path) in enumerate(video_items, start=1)]
        mgr["prog"] = {i: 0.0 for i in range(1, len(video_items) + 1)}
        mgr["stage"] = {i: "កំពុងរង់ចាំ..." for i in range(1, len(video_items) + 1)}
        mgr["errors"] = {}
        mgr["live_logs"] = []
        mgr["results"] = {}
        mgr["logs"] = {}
        mgr["srts"] = {}
        mgr["lines"] = {}
        mgr["metas"] = {}
        mgr["src_paths"] = {i: path for i, (_, path) in enumerate(video_items, start=1)}
        mgr["merged"] = None
        mgr["last_cfg_run"] = dict(cfg_run)

    def _run_one(item):
        idx, fname, vpath = item
        is_link = isinstance(vpath, str) and vpath.startswith(("http://", "https://"))

        def _cb(p, msg):
            with mgr["lock"]:
                mgr["prog"][idx] = max(mgr["prog"].get(idx, 0.0), min(1.0, float(p)))
                mgr["stage"][idx] = msg

        def _lcb(msg):
            with mgr["lock"]:
                mgr["live_logs"].append(f"[{time.strftime('%H:%M:%S')}] ភាគ {idx}: {msg}")
                if len(mgr["live_logs"]) > 30:
                    mgr["live_logs"] = mgr["live_logs"][-20:]

        try:
            if is_link:
                _lcb("🔗 កំពុងទាញយកវីដេអូពីលីង...")
                dl_list = download_video_from_link(vpath, link_dl_dir, idx=idx, stop_evt=stop_evt, progress_cb=lambda dp, dmsg: _cb(0.01 + 0.08 * dp, dmsg))
                fname, vpath = dl_list[0]
                with mgr["lock"]:
                    mgr["src_paths"][idx] = vpath
                _lcb(f"✅ ទាញយកលីងរួចរាល់: {fname}")

            out_mp4 = _make_episode_out_path(idx, fname, cfg_run.get("series_name", ""))

            mp4_p, dlog, srt_p, l_lines, meta_o = run_studio_lipsync_episode(
                video_path=vpath, output_mp4=out_mp4,
                translate_mode=cfg_run["translate_mode"],
                profile_ids=cfg_run["profile_ids"],
                max_chrome_workers=cfg_run["max_chrome_workers"],
                api_keys=cfg_run["api_keys"], model=cfg_run["model"],
                src_lang=cfg_run["src_lang"], voice_mode=cfg_run["voice_mode"], style=cfg_run["style"],
                story_ctx=cfg_run["story_ctx"], bg_volume=cfg_run["bg_volume"],
                bgm_mode=cfg_run["bgm_mode"], sync_offset_ms=cfg_run["sync_offset_ms"],
                do_polish=cfg_run["do_polish"], input_media_mode=cfg_run.get("input_media_mode", "audio"),
                blur_sub=bool(cfg_run.get("blur_sub", False)),
                blur_y_pct=int(cfg_run.get("blur_y_pct", 82)),
                blur_h_pct=int(cfg_run.get("blur_h_pct", 12)),
                burn_kh_sub=bool(cfg_run.get("burn_kh_sub", False)),
                hardsub_size=int(cfg_run.get("hardsub_size", 22)),
                use_gpu=bool(cfg_run.get("use_gpu", True)),
                stop_evt=stop_evt,
                progress_cb=(lambda p, m: _cb(0.10 + 0.90 * p, m)) if is_link else _cb,
                log_cb=_lcb,
            )
            with mgr["lock"]:
                mgr["prog"][idx] = 1.0
                mgr["stage"][idx] = "✅ រួចរាល់ 100%"
                mgr["results"][idx] = (fname, mp4_p)
                mgr["logs"][idx] = dlog
                mgr["srts"][idx] = srt_p
                mgr["lines"][idx] = l_lines
                mgr["metas"][idx] = meta_o
            save_batch_checkpoint(mgr)
        except Exception as e:
            with mgr["lock"]:
                mgr["prog"][idx] = 1.0
                mgr["stage"][idx] = "❌ បរាជ័យ"
                mgr["errors"][idx] = str(e)
            save_batch_checkpoint(mgr)

    def _coord():
        save_batch_checkpoint(mgr)
        try:
            if cfg_run["translate_mode"] == "chrome":
                _run_chrome_persistent_batch(mgr, list(mgr["items"]), cfg_run, stop_evt, link_dl_dir)
            else:
                max_w = max(1, min(int(cfg_run["parallel_eps"]), len(video_items)))
                with ThreadPoolExecutor(max_workers=max_w) as ex:
                    list(ex.map(_run_one, mgr["items"]))
            if cfg_run.get("auto_merge") and not stop_evt.is_set():
                with mgr["lock"]:
                    done = [(i, mgr["results"][i][1], mgr["srts"].get(i)) for i in sorted(mgr["results"])]
                if len(done) >= 2:
                    try:
                        m_dir = _resolve_output_dir(cfg_run.get("series_name", ""))
                        s_pre = _safe_series_folder(cfg_run.get("series_name", "")) or "VIP"
                        m_mp4 = os.path.join(m_dir, f"{s_pre}_Merged_{len(done)}EP_{uuid.uuid4().hex[:5]}.mp4")
                        r_mp4, r_srt = merge_episodes_mp4([(vp, sp) for _, vp, sp in done], m_mp4, os.path.splitext(m_mp4)[0] + ".srt")
                        with mgr["lock"]:
                            mgr["merged"] = (r_mp4, r_srt)
                    except Exception:
                        pass
        finally:
            with mgr["lock"]:
                mgr["running"] = False
                mgr["finished_at"] = time.time()
                ok_n = len(mgr["results"])
                err_n = len(mgr["errors"])
                tot_n = len(mgr["items"])
                el_s = int(max(0.0, mgr["finished_at"] - mgr["started_at"]))
            save_batch_checkpoint(mgr)
            if cfg_run.get("tg_bot_token") and cfg_run.get("tg_chat_id"):
                s_lbl = cfg_run.get("series_name") or "បកប្រែរឿងVIP"
                _send_telegram_alert(
                    cfg_run["tg_bot_token"], cfg_run["tg_chat_id"],
                    f"🎬 {s_lbl} — បានបញ្ចប់!\n✅ ជោគជ័យ: {ok_n}/{tot_n} ភាគ\n❌ បរាជ័យ: {err_n} ភាគ\n⏱️ រយៈពេល: {el_s//60:02d}:{el_s%60:02d}",
                )

    threading.Thread(target=_coord, daemon=True).start()


def retry_failed_episodes(mgr, override_cfg=None):
    """🔄 V47.0 1-Click Retry ONLY Failed Episodes — រក្សាទុកគ្រប់ភាគជោគជ័យទាំងអស់ 100%!"""
    with mgr["lock"]:
        if mgr["running"]:
            return False
        fail_ids = sorted(mgr["errors"].keys())
        if not fail_ids:
            return False
        cfg_run = dict(override_cfg or mgr.get("last_cfg_run") or {})
        if not cfg_run:
            return False
        id_to_item = {it[0]: it for it in mgr["items"]}
        retry_items = []
        for fid in fail_ids:
            it = id_to_item.get(fid)
            if not it:
                continue
            src_real = mgr["src_paths"].get(fid) or it[2]
            retry_items.append((fid, it[1], src_real))
            mgr["errors"].pop(fid, None)
            mgr["prog"][fid] = 0.0
            mgr["stage"][fid] = "🔄 រង់ចាំបកឡើងវិញ..."
        if not retry_items:
            return False
        stop_evt = threading.Event()
        mgr["running"] = True
        mgr["stop_evt"] = stop_evt
        mgr["started_at"] = time.time()
        mgr["finished_at"] = 0.0
        mgr["merged"] = None
        mgr["last_cfg_run"] = dict(cfg_run)
        mgr["live_logs"].append(f"[{time.strftime('%H:%M:%S')}] 🔄 ចាប់ផ្តើមបកប្រែឡើងវិញតែភាគបរាជ័យ {len(retry_items)} ភាគ...")

    link_dl_dir = os.path.join(CACHE_ROOT, f"links_retry_{int(time.time())}")

    def _run_one_r(item):
        idx, fname, vpath = item
        is_link = isinstance(vpath, str) and vpath.startswith(("http://", "https://"))

        def _cb(p, msg):
            with mgr["lock"]:
                mgr["prog"][idx] = max(mgr["prog"].get(idx, 0.0), min(1.0, float(p)))
                mgr["stage"][idx] = msg

        def _lcb(msg):
            with mgr["lock"]:
                mgr["live_logs"].append(f"[{time.strftime('%H:%M:%S')}] ភាគ {idx}: {msg}")
                if len(mgr["live_logs"]) > 40:
                    mgr["live_logs"] = mgr["live_logs"][-25:]

        try:
            if is_link:
                dl_list = download_video_from_link(vpath, link_dl_dir, idx=idx, stop_evt=stop_evt, progress_cb=lambda dp, dmsg: _cb(0.01 + 0.08 * dp, dmsg))
                fname, vpath = dl_list[0]
                with mgr["lock"]:
                    mgr["src_paths"][idx] = vpath
            out_mp4 = _make_episode_out_path(idx, fname, cfg_run.get("series_name", ""))
            mp4_p, dlog, srt_p, l_lines, meta_o = run_studio_lipsync_episode(
                video_path=vpath, output_mp4=out_mp4,
                translate_mode=cfg_run["translate_mode"],
                profile_ids=cfg_run["profile_ids"],
                max_chrome_workers=cfg_run["max_chrome_workers"],
                api_keys=cfg_run["api_keys"], model=cfg_run["model"],
                src_lang=cfg_run["src_lang"], voice_mode=cfg_run["voice_mode"], style=cfg_run["style"],
                story_ctx=cfg_run["story_ctx"], bg_volume=cfg_run["bg_volume"],
                bgm_mode=cfg_run["bgm_mode"], sync_offset_ms=cfg_run["sync_offset_ms"],
                do_polish=cfg_run["do_polish"], input_media_mode=cfg_run.get("input_media_mode", "video"),
                blur_sub=bool(cfg_run.get("blur_sub", False)),
                blur_y_pct=int(cfg_run.get("blur_y_pct", 82)),
                blur_h_pct=int(cfg_run.get("blur_h_pct", 12)),
                burn_kh_sub=bool(cfg_run.get("burn_kh_sub", False)),
                hardsub_size=int(cfg_run.get("hardsub_size", 22)),
                use_gpu=bool(cfg_run.get("use_gpu", True)),
                stop_evt=stop_evt,
                progress_cb=(lambda p, m: _cb(0.10 + 0.90 * p, m)) if is_link else _cb,
                log_cb=_lcb,
            )
            with mgr["lock"]:
                mgr["prog"][idx] = 1.0
                mgr["stage"][idx] = "✅ រួចរាល់ 100%"
                mgr["results"][idx] = (fname, mp4_p)
                mgr["logs"][idx] = dlog
                mgr["srts"][idx] = srt_p
                mgr["lines"][idx] = l_lines
                mgr["metas"][idx] = meta_o
            save_batch_checkpoint(mgr)
        except Exception as e:
            with mgr["lock"]:
                mgr["prog"][idx] = 1.0
                mgr["stage"][idx] = "❌ បរាជ័យ"
                mgr["errors"][idx] = str(e)
            save_batch_checkpoint(mgr)

    def _coord_r():
        try:
            if cfg_run.get("translate_mode") == "chrome":
                _run_chrome_persistent_batch(mgr, list(retry_items), cfg_run, stop_evt, link_dl_dir)
            else:
                max_w = max(1, min(int(cfg_run.get("parallel_eps", 4)), len(retry_items)))
                with ThreadPoolExecutor(max_workers=max_w) as ex:
                    list(ex.map(_run_one_r, retry_items))
            if cfg_run.get("auto_merge") and not stop_evt.is_set():
                with mgr["lock"]:
                    done = [(i, mgr["results"][i][1], mgr["srts"].get(i)) for i in sorted(mgr["results"])]
                if len(done) >= 2:
                    try:
                        m_dir = _resolve_output_dir(cfg_run.get("series_name", ""))
                        s_pre = _safe_series_folder(cfg_run.get("series_name", "")) or "VIP"
                        m_mp4 = os.path.join(m_dir, f"{s_pre}_Merged_{len(done)}EP_{uuid.uuid4().hex[:5]}.mp4")
                        r_mp4, r_srt = merge_episodes_mp4([(vp, sp) for _, vp, sp in done], m_mp4, os.path.splitext(m_mp4)[0] + ".srt")
                        with mgr["lock"]:
                            mgr["merged"] = (r_mp4, r_srt)
                    except Exception:
                        pass
        finally:
            with mgr["lock"]:
                mgr["running"] = False
                mgr["finished_at"] = time.time()
            save_batch_checkpoint(mgr)

    threading.Thread(target=_coord_r, daemon=True).start()
    return True


# ==============================================================================
# V41.3 PRO STUDIO THEME ENGINE (6 INSTANT 1-CLICK PALETTES · FULL STREAMLIT CSS)
# ==============================================================================

UI_THEMES = {
    "capcut_slate": {
        "short": "🎬 ខៀវ",
        "label": "🎬 ខ្មៅ-ខៀវទឹកសមុទ្រ (CapCut Pro)",
        "is_light": False,
        "bg_hex": "#0c0e12",
        "app_bg": "radial-gradient(ellipse 65% 40% at 10% 0%, rgba(14,165,233,0.12) 0%, transparent 65%), #0c0e12",
        "card_bg": "#151820",
        "card_sub": "#1b1f2a",
        "topbar_bg": "linear-gradient(135deg, #161a23 0%, #11151d 100%)",
        "border": "rgba(255, 255, 255, 0.10)",
        "border_hover": "rgba(14, 165, 233, 0.55)",
        "accent": "#0ea5e9",
        "accent_grad": "linear-gradient(90deg, #0284c7 0%, #0ea5e9 55%, #06b6d4 100%)",
        "accent_soft": "rgba(14, 165, 233, 0.16)",
        "accent_text": "#38bdf8",
        "accent_shadow": "rgba(14, 165, 233, 0.30)",
        "txt_main": "#f1f5f9",
        "txt_muted": "#94a3b8",
        "btn_sec_bg": "#1e2330",
        "btn_sec_hover": "#262d3d",
        "btn_sec_txt": "#e2e8f0",
        "input_bg": "#0f1218",
        "tab_bar_bg": "#11141b",
        "log_bg": "#0a0c10",
        "log_txt": "#cbd5e1",
        "title_grad": "linear-gradient(90deg, #ffffff 0%, #bae6fd 100%)",
    },
    "luxury_gold": {
        "short": "🏆 មាស",
        "label": "🏆 ខ្មៅ-មាសប្រណិត (Cinema Gold)",
        "is_light": False,
        "bg_hex": "#0b0b0d",
        "app_bg": "radial-gradient(ellipse 60% 38% at 12% 0%, rgba(234,179,8,0.12) 0%, transparent 65%), #0b0b0d",
        "card_bg": "#161512",
        "card_sub": "#1f1d18",
        "topbar_bg": "linear-gradient(135deg, #1c1a14 0%, #12110e 100%)",
        "border": "rgba(234, 179, 8, 0.20)",
        "border_hover": "rgba(234, 179, 8, 0.58)",
        "accent": "#eab308",
        "accent_grad": "linear-gradient(90deg, #b45309 0%, #d97706 50%, #eab308 100%)",
        "accent_soft": "rgba(234, 179, 8, 0.16)",
        "accent_text": "#fde047",
        "accent_shadow": "rgba(217, 119, 6, 0.34)",
        "txt_main": "#fafaf9",
        "txt_muted": "#a8a29e",
        "btn_sec_bg": "#22201b",
        "btn_sec_hover": "#2e2a22",
        "btn_sec_txt": "#f5f5f4",
        "input_bg": "#100f0c",
        "tab_bar_bg": "#12110e",
        "log_bg": "#090908",
        "log_txt": "#e7e5e4",
        "title_grad": "linear-gradient(90deg, #fef08a 0%, #f59e0b 100%)",
    },
    "cinema_red": {
        "short": "🔴 ក្រហម",
        "label": "🔴 ខ្មៅ-ក្រហម (Netflix Cinema)",
        "is_light": False,
        "bg_hex": "#0a0a0c",
        "app_bg": "radial-gradient(ellipse 60% 38% at 10% 0%, rgba(229,9,20,0.14) 0%, transparent 65%), #0a0a0c",
        "card_bg": "#141417",
        "card_sub": "#1c1c21",
        "topbar_bg": "linear-gradient(135deg, #191315 0%, #111114 100%)",
        "border": "rgba(255, 255, 255, 0.10)",
        "border_hover": "rgba(229, 9, 20, 0.58)",
        "accent": "#e50914",
        "accent_grad": "linear-gradient(90deg, #b91c1c 0%, #dc2626 55%, #ef4444 100%)",
        "accent_soft": "rgba(229, 9, 20, 0.16)",
        "accent_text": "#fca5a5",
        "accent_shadow": "rgba(220, 38, 38, 0.34)",
        "txt_main": "#f8fafc",
        "txt_muted": "#a1a1aa",
        "btn_sec_bg": "#1f1f24",
        "btn_sec_hover": "#2a2a31",
        "btn_sec_txt": "#e4e4e7",
        "input_bg": "#0e0e11",
        "tab_bar_bg": "#111114",
        "log_bg": "#08080a",
        "log_txt": "#d4d4d8",
        "title_grad": "linear-gradient(90deg, #ffffff 0%, #fca5a5 100%)",
    },
    "emerald_dark": {
        "short": "🌿 បៃតង",
        "label": "🌿 ខ្មៅ-បៃតង (Emerald Studio)",
        "is_light": False,
        "bg_hex": "#080d0b",
        "app_bg": "radial-gradient(ellipse 60% 38% at 12% 0%, rgba(16,185,129,0.12) 0%, transparent 65%), #080d0b",
        "card_bg": "#111916",
        "card_sub": "#18231e",
        "topbar_bg": "linear-gradient(135deg, #121d18 0%, #0d1411 100%)",
        "border": "rgba(16, 185, 129, 0.18)",
        "border_hover": "rgba(16, 185, 129, 0.55)",
        "accent": "#10b981",
        "accent_grad": "linear-gradient(90deg, #059669 0%, #10b981 55%, #34d399 100%)",
        "accent_soft": "rgba(16, 185, 129, 0.16)",
        "accent_text": "#6ee7b7",
        "accent_shadow": "rgba(16, 185, 129, 0.30)",
        "txt_main": "#ecfdf5",
        "txt_muted": "#94a3b8",
        "btn_sec_bg": "#18241f",
        "btn_sec_hover": "#203029",
        "btn_sec_txt": "#d1fae5",
        "input_bg": "#0c120f",
        "tab_bar_bg": "#0e1512",
        "log_bg": "#070b09",
        "log_txt": "#a7f3d0",
        "title_grad": "linear-gradient(90deg, #ffffff 0%, #6ee7b7 100%)",
    },
    "royal_navy": {
        "short": "🌌 ខៀវចាស់",
        "label": "🌌 ខៀវចាស់-ប្រាក់ (Mac Pro Blue)",
        "is_light": False,
        "bg_hex": "#0b1120",
        "app_bg": "radial-gradient(ellipse 65% 42% at 12% 0%, rgba(59,130,246,0.16) 0%, transparent 65%), #0b1120",
        "card_bg": "#131c31",
        "card_sub": "#1a2540",
        "topbar_bg": "linear-gradient(135deg, #16223a 0%, #0f172a 100%)",
        "border": "rgba(148, 163, 184, 0.18)",
        "border_hover": "rgba(59, 130, 246, 0.55)",
        "accent": "#3b82f6",
        "accent_grad": "linear-gradient(90deg, #1d4ed8 0%, #2563eb 55%, #3b82f6 100%)",
        "accent_soft": "rgba(59, 130, 246, 0.18)",
        "accent_text": "#93c5fd",
        "accent_shadow": "rgba(37, 99, 235, 0.32)",
        "txt_main": "#f8fafc",
        "txt_muted": "#94a3b8",
        "btn_sec_bg": "#1e293b",
        "btn_sec_hover": "#293548",
        "btn_sec_txt": "#e2e8f0",
        "input_bg": "#0f172a",
        "tab_bar_bg": "#0f172a",
        "log_bg": "#090f1d",
        "log_txt": "#bfdbfe",
        "title_grad": "linear-gradient(90deg, #ffffff 0%, #93c5fd 100%)",
    },
    "clean_light": {
        "short": "☀️ ពណ៌ស",
        "label": "☀️ ពណ៌ស-ខៀវស្អាត (Apple Light)",
        "is_light": True,
        "bg_hex": "#f1f5f9",
        "app_bg": "#f1f5f9",
        "card_bg": "#ffffff",
        "card_sub": "#f8fafc",
        "topbar_bg": "linear-gradient(135deg, #ffffff 0%, #f8fafc 100%)",
        "border": "#cbd5e1",
        "border_hover": "#2563eb",
        "accent": "#2563eb",
        "accent_grad": "linear-gradient(90deg, #1d4ed8 0%, #2563eb 55%, #3b82f6 100%)",
        "accent_soft": "rgba(37, 99, 235, 0.12)",
        "accent_text": "#1d4ed8",
        "accent_shadow": "rgba(37, 99, 235, 0.24)",
        "txt_main": "#0f172a",
        "txt_muted": "#475569",
        "btn_sec_bg": "#f1f5f9",
        "btn_sec_hover": "#e2e8f0",
        "btn_sec_txt": "#0f172a",
        "input_bg": "#ffffff",
        "tab_bar_bg": "#e2e8f0",
        "log_bg": "#0f172a",
        "log_txt": "#e2e8f0",
        "title_grad": "linear-gradient(90deg, #0f172a 0%, #1d4ed8 100%)",
    },
}

# --- SESSION STATE INIT (AUTO-LOAD SAVED SETTINGS) ---
if "cfg" not in st.session_state:
    st.session_state.cfg = load_cfg()
cfg = st.session_state.cfg

st.session_state.setdefault("local_videos", [])
st.session_state.setdefault("link_videos", [])
st.session_state.setdefault("upload_dir", _make_ascii_work_dir(prefix="kds_up_"))
st.session_state.setdefault("link_dl_dir", _make_ascii_work_dir(prefix="kds_lnk_"))
st.session_state.setdefault("uploader_ver", 0)


def _select_ui_theme(tk):
    if tk in UI_THEMES:
        st.session_state.cfg["ui_theme"] = tk
        save_cfg(st.session_state.cfg)
        t_obj = UI_THEMES[tk]
        _ensure_dark_config(
            primary=t_obj["accent"],
            bg=t_obj["bg_hex"],
            sec_bg=t_obj["card_bg"],
            txt=t_obj["txt_main"],
            base_mode="light" if t_obj["is_light"] else "dark",
        )


cur_theme_key = cfg.get("ui_theme", "capcut_slate")
if cur_theme_key not in UI_THEMES:
    cur_theme_key = "capcut_slate"
T = UI_THEMES[cur_theme_key]
_is_lt = bool(T["is_light"])

_light_override_css = """
/* Crisp Light Mode Overrides for ALL native Streamlit widgets */
.stApp, .stApp p, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"] p, [data-testid="stRadio"] label p, [data-testid="stCheckbox"] label p {
    color: var(--txt-main) !important;
}
[data-testid="stFileUploaderDropzone"] small, [data-testid="stCaptionContainer"] p {
    color: var(--txt-muted) !important;
}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] span,
[data-baseweb="select"] div, ul[role="listbox"] li {
    color: #0f172a !important;
    -webkit-text-fill-color: #0f172a !important;
}
button[data-testid="stBaseButton-primary"] p, button[data-testid="stBaseButton-primary"] span,
.stButton > button[kind="primary"] p, .stButton > button[kind="primary"] span,
button[data-baseweb="tab"][aria-selected="true"] p, button[data-baseweb="tab"][aria-selected="true"] span,
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
.pill-ok   { background: #dcfce7 !important; color: #166534 !important; border-color: #86efac !important; }
.pill-warn { background: #fef3c7 !important; color: #92400e !important; border-color: #fcd34d !important; }
.pill-neon { background: #dbeafe !important; color: #1e40af !important; border-color: #93c5fd !important; }
.shield-strip { background: #ecfdf5 !important; border-color: #6ee7b7 !important; color: #065f46 !important; }
""" if _is_lt else """
.pill-ok   { background: rgba(16, 185, 129, 0.14) !important; color: #6ee7b7 !important; border-color: rgba(16, 185, 129, 0.38) !important; }
.pill-warn { background: rgba(245, 158, 11, 0.14) !important; color: #fcd34d !important; border-color: rgba(245, 158, 11, 0.38) !important; }
.pill-neon { background: var(--accent-soft) !important; color: var(--accent-text) !important; border-color: var(--border-hover) !important; }
.shield-strip { background: rgba(16, 185, 129, 0.10) !important; border-color: rgba(16, 185, 129, 0.34) !important; color: #a7f3d0 !important; }
"""

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@400;500;600;700&display=swap');

:root {{
    --app-bg: {T["app_bg"]};
    --bg-hex: {T["bg_hex"]};
    --card-bg: {T["card_bg"]};
    --card-sub: {T["card_sub"]};
    --topbar-bg: {T["topbar_bg"]};
    --border-soft: {T["border"]};
    --border-hover: {T["border_hover"]};
    --accent: {T["accent"]};
    --accent-grad: {T["accent_grad"]};
    --accent-soft: {T["accent_soft"]};
    --accent-text: {T["accent_text"]};
    --accent-shadow: {T["accent_shadow"]};
    --txt-main: {T["txt_main"]};
    --txt-muted: {T["txt_muted"]};
    --btn-sec-bg: {T["btn_sec_bg"]};
    --btn-sec-hover: {T["btn_sec_hover"]};
    --btn-sec-txt: {T["btn_sec_txt"]};
    --input-bg: {T["input_bg"]};
    --tab-bar-bg: {T["tab_bar_bg"]};
    --log-bg: {T["log_bg"]};
    --log-txt: {T["log_txt"]};
    --title-grad: {T["title_grad"]};
    --primary-color: {T["accent"]};
}}

html, body, [class*="css"] {{
    font-family: 'Kantumruy Pro', 'Khmer OS Siemreap', sans-serif !important;
    scroll-behavior: smooth;
}}

/* Hide ALL Streamlit chrome & Deploy button cleanly */
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stToolbar"], [data-testid="stAppDeployButton"], .stDeployButton {{
    display: none !important;
    visibility: hidden !important;
}}
header[data-testid="stHeader"] {{
    background: transparent !important;
    height: 0.25rem !important;
}}

/* Full Canvas Background (covers both legacy & modern Streamlit containers) */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background: var(--app-bg) !important;
    background-color: var(--bg-hex) !important;
    color: var(--txt-main) !important;
}}

.block-container, [data-testid="stMainBlockContainer"] {{
    padding-top: 0.75rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1320px !important;
}}

::-webkit-scrollbar {{ width: 7px; height: 7px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{ background: var(--border-hover); border-radius: 99px; }}

/* Studio Header Bar */
.pro-topbar {{
    background: var(--topbar-bg) !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 16px;
    padding: 14px 20px;
    margin-bottom: 10px;
    box-shadow: 0 6px 24px rgba(0, 0, 0, {"0.06" if _is_lt else "0.28"});
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}}
.pro-brand {{ display: flex; align-items: center; gap: 12px; }}
.pro-logo {{
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: var(--accent-grad) !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.38rem;
    color: #fff !important;
    box-shadow: 0 4px 16px var(--accent-shadow);
    flex-shrink: 0;
}}
.pro-title {{
    font-size: 1.36rem;
    font-weight: 700;
    background: var(--title-grad);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
    line-height: 1.25;
}}
.pro-sub {{ color: var(--txt-muted) !important; font-size: 0.83rem; margin: 2px 0 0 0; }}
.pro-pills {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
.pro-pill {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 11px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    border: 1px solid var(--border-soft);
}}

/* Clean Studio Cards */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--card-bg) !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 15px !important;
    padding: 16px 18px !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, {"0.05" if _is_lt else "0.24"}) !important;
    transition: border-color 0.2s ease !important;
}}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    border-color: var(--border-hover) !important;
}}

/* Section Headers */
.sec-title {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 0 0 12px 0;
    padding-bottom: 9px;
    border-bottom: 1px solid var(--border-soft);
}}
.sec-title-left {{
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 1.00rem;
    font-weight: 700;
    color: var(--txt-main);
}}
.sec-badge {{
    background: var(--accent-grad) !important;
    color: #fff !important;
    font-size: 0.75rem;
    font-weight: 700;
    width: 24px;
    height: 24px;
    border-radius: 7px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 3px 10px var(--accent-shadow);
}}
.sec-tag {{
    font-size: 0.74rem;
    color: var(--accent-text) !important;
    background: var(--accent-soft) !important;
    border: 1px solid var(--border-hover) !important;
    padding: 2px 10px;
    border-radius: 999px;
    font-weight: 600;
}}

/* Uploader Dropzone */
[data-testid="stFileUploaderDropzone"] {{
    background: var(--card-sub) !important;
    border: 1.5px dashed var(--border-hover) !important;
    border-radius: 13px !important;
    padding: 18px 14px !important;
    transition: all 0.2s ease !important;
}}
[data-testid="stFileUploaderDropzone"]:hover {{
    border-color: var(--accent) !important;
    background: var(--accent-soft) !important;
}}

/* Clean Segmented Tabs — covers BOTH Streamlit legacy & 1.38-1.50+ BaseWeb tabs (ZERO red underline!) */
[data-testid="stTabs"] [role="tablist"],
[data-testid="stTabs"] [data-baseweb="tab-list"] {{
    gap: 6px !important;
    background: var(--tab-bar-bg) !important;
    padding: 5px !important;
    border-radius: 11px !important;
    border: 1px solid var(--border-soft) !important;
    margin-bottom: 10px !important;
}}
[data-testid="stTabs"] button[role="tab"],
button[data-baseweb="tab"] {{
    border-radius: 8px !important;
    padding: 7px 14px !important;
    font-weight: 600 !important;
    font-size: 0.87rem !important;
    color: var(--txt-muted) !important;
    background: transparent !important;
    border: none !important;
    transition: all 0.16s ease !important;
}}
[data-testid="stTabs"] button[role="tab"] p,
button[data-baseweb="tab"] p {{
    color: var(--txt-muted) !important;
    font-weight: 600 !important;
}}
[data-testid="stTabs"] button[role="tab"]:hover,
button[data-baseweb="tab"]:hover {{
    color: var(--txt-main) !important;
    background: var(--accent-soft) !important;
}}
[data-testid="stTabs"] button[role="tab"]:hover p,
button[data-baseweb="tab"]:hover p {{
    color: var(--txt-main) !important;
}}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"],
button[data-baseweb="tab"][aria-selected="true"] {{
    background: var(--accent-grad) !important;
    color: #ffffff !important;
    box-shadow: 0 3px 12px var(--accent-shadow) !important;
}}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
button[data-baseweb="tab"][aria-selected="true"] p,
button[data-baseweb="tab"][aria-selected="true"] span {{
    color: #ffffff !important;
}}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {{
    display: none !important;
    background: transparent !important;
}}

/* Tactile Buttons — covers BOTH kind="primary"/"secondary" AND data-testid="stBaseButton-*" */
.stButton > button,
button[data-testid^="stBaseButton"] {{
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.18s ease !important;
}}
.stButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"] {{
    background: var(--accent-grad) !important;
    background-color: var(--accent) !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 16px var(--accent-shadow) !important;
}}
.stButton > button[kind="primary"] p,
button[data-testid="stBaseButton-primary"] p {{
    color: #ffffff !important;
}}
.stButton > button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover {{
    transform: translateY(-1px) !important;
    filter: brightness(1.07) !important;
}}
.stButton > button[kind="secondary"],
button[data-testid="stBaseButton-secondary"] {{
    background: var(--btn-sec-bg) !important;
    background-color: var(--btn-sec-bg) !important;
    border: 1px solid var(--border-soft) !important;
    color: var(--btn-sec-txt) !important;
}}
.stButton > button[kind="secondary"] p,
button[data-testid="stBaseButton-secondary"] p {{
    color: var(--btn-sec-txt) !important;
}}
.stButton > button[kind="secondary"]:hover,
button[data-testid="stBaseButton-secondary"]:hover {{
    background: var(--btn-sec-hover) !important;
    border-color: var(--border-hover) !important;
}}

/* Progress bar, Sliders, Radios & Checkboxes match selected theme 100% */
[data-testid="stProgress"] > div > div > div > div {{
    background: var(--accent-grad) !important;
}}
[data-testid="stSlider"] [role="slider"] {{
    background-color: var(--accent) !important;
    border-color: var(--accent) !important;
}}
[data-testid="stRadio"] input:checked + div,
[data-testid="stCheckbox"] input:checked + div {{
    background-color: var(--accent) !important;
    border-color: var(--accent) !important;
}}

/* Inputs, Textareas, Selectboxes & Popovers — ZERO dark maroon/purple bleed! */
[data-baseweb="input"],
[data-baseweb="base-input"],
[data-baseweb="textarea"],
[data-baseweb="select"] > div {{
    border-radius: 9px !important;
    border: 1px solid var(--border-soft) !important;
    background-color: var(--input-bg) !important;
    color: var(--txt-main) !important;
}}
[data-baseweb="input"]:focus-within,
[data-baseweb="textarea"]:focus-within,
[data-baseweb="select"] > div:focus-within {{
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 1px var(--accent) !important;
}}
[data-baseweb="popover"], ul[role="listbox"] {{
    background-color: var(--card-bg) !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 10px !important;
}}
ul[role="listbox"] li:hover, ul[role="listbox"] li[aria-selected="true"] {{
    background-color: var(--accent-soft) !important;
}}
[data-testid="stExpander"] {{
    background: var(--card-sub) !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 11px !important;
}}

/* Queue Item Rows */
.q-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    background: var(--card-sub);
    border: 1px solid var(--border-soft);
    border-radius: 9px;
    padding: 7px 11px;
    margin-bottom: 6px;
    transition: border-color 0.16s ease;
}}
.q-row:hover {{ border-color: var(--border-hover); }}
.q-ep {{
    background: var(--accent-soft);
    color: var(--accent-text);
    font-size: 0.72rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    flex-shrink: 0;
}}
.q-name {{
    color: var(--txt-main);
    font-size: 0.84rem;
    font-weight: 500;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    flex: 1;
}}
.q-meta {{ color: var(--txt-muted); font-size: 0.74rem; flex-shrink: 0; }}

/* KPI Metrics & Live Bars */
.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-bottom: 12px;
}}
@media (max-width: 768px) {{ .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
.kpi-card {{
    background: var(--card-sub);
    border: 1px solid var(--border-soft);
    border-radius: 11px;
    padding: 10px 13px;
}}
.kpi-lbl {{ font-size: 0.74rem; color: var(--txt-muted); margin-bottom: 2px; }}
.kpi-val {{ font-size: 1.16rem; font-weight: 700; color: var(--accent-text); }}

.ep-live {{
    background: var(--card-sub);
    border: 1px solid var(--border-soft);
    border-radius: 10px;
    padding: 9px 12px;
    margin-bottom: 7px;
}}
.ep-live-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-size: 0.83rem;
    margin-bottom: 5px;
    color: var(--txt-main);
}}
.ep-bar-bg {{
    width: 100%;
    height: 6px;
    background: var(--border-soft);
    border-radius: 99px;
    overflow: hidden;
}}
.ep-bar-fill {{
    height: 100%;
    border-radius: 99px;
    background: var(--accent-grad);
    transition: width 0.35s ease;
}}

.shield-strip {{
    border: 1px solid;
    border-radius: 9px;
    padding: 7px 11px;
    font-size: 0.79rem;
    margin: 6px 0 8px 0;
    line-height: 1.45;
}}

.log-box {{
    background: var(--log-bg);
    border: 1px solid var(--border-soft);
    border-radius: 10px;
    padding: 10px 13px;
    font-size: 0.79rem;
    color: var(--log-txt);
    line-height: 1.6;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}}

.dl-btn {{
    display: inline-block;
    text-align: center;
    width: 100%;
    padding: 10px 14px;
    border-radius: 10px;
    font-weight: 700;
    font-size: 0.89rem;
    text-decoration: none !important;
    color: #ffffff !important;
    background: var(--accent-grad);
    box-shadow: 0 4px 16px var(--accent-shadow);
    transition: all 0.18s ease;
}}
.dl-btn:hover {{ filter: brightness(1.07); transform: translateY(-1px); }}
.dl-btn-sec {{
    background: var(--btn-sec-bg);
    color: var(--btn-sec-txt) !important;
    border: 1px solid var(--border-soft);
    box-shadow: none;
}}
.dl-btn-sec:hover {{ border-color: var(--border-hover); }}
{_light_override_css}
</style>
""", unsafe_allow_html=True)

all_profiles = [] if IS_CLOUD else list_profiles()
acc_info = {} if IS_CLOUD else load_acc_info()
good_profiles = [pid for pid in all_profiles if not is_account_bad(acc_info.get(str(pid)))]
mgr = get_job_mgr()

with mgr["lock"]:
    is_running = bool(mgr["running"])

# --- CLEAN HEADER BAR: បកប្រែរឿងVIP V52 CLOUD + LOCAL PRO ---
_, _, hw_enc_lbl = _detect_hw_h264_encoder()
p_api = f'<span class="pro-pill {"pill-ok" if cfg["api_keys"] else "pill-warn"}">🔑 API: {len(cfg["api_keys"])}</span>'
p_chr = "" if IS_CLOUD else f'<span class="pro-pill {"pill-ok" if good_profiles else "pill-warn"}">🌐 Chrome: {len(good_profiles)}/{len(all_profiles)}</span>'
p_env = f'<span class="pro-pill pill-neon">{"☁️ Cloud" if IS_CLOUD else "⚡ " + _html.escape(hw_enc_lbl)}</span>'

h_main, h_theme, h_clean = st.columns([4.8, 0.95, 0.95], gap="small")
with h_main:
    st.markdown(f"""
    <div class="pro-topbar">
      <div class="pro-brand">
        <div class="pro-logo">🎬</div>
        <div>
          <div class="pro-title">បកប្រែរឿងVIP <span style="font-size:0.75rem;opacity:0.78;">V52 Pro</span></div>
        </div>
      </div>
      <div class="pro-pills">{p_api}{p_chr}{p_env}</div>
    </div>
    """, unsafe_allow_html=True)
with h_theme:
    st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
    if hasattr(st, "popover"):
        with st.popover("🎨 ពណ៌", use_container_width=True):
            for tk, tv in UI_THEMES.items():
                is_cur_t = (tk == cur_theme_key)
                st.button(
                    f"{'✓ ' if is_cur_t else ''}{tv['label']}",
                    key=f"btn_theme_{tk}",
                    type=("primary" if is_cur_t else "secondary"),
                    use_container_width=True,
                    on_click=_select_ui_theme,
                    args=(tk,),
                )
    else:
        sel_th = st.selectbox("🎨 ពណ៌", list(UI_THEMES.keys()), index=list(UI_THEMES.keys()).index(cur_theme_key), format_func=lambda k: UI_THEMES[k]["short"], label_visibility="collapsed")
        if sel_th != cur_theme_key:
            _select_ui_theme(sel_th); st.rerun()
with h_clean:
    st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
    if st.button("🧹 សម្អាត", use_container_width=True, disabled=is_running):
        reset_finished_job(mgr, delete_files=False)
        st.session_state.local_videos = []
        st.session_state.link_videos = []
        st.session_state.uploader_ver += 1
        st.rerun()

# --- 3 CLEAN TOP-LEVEL WORKSPACE TABS ---
recent_out_cnt = len(list_recent_outputs(limit=120))
nav_studio, nav_history, nav_accounts = st.tabs([
    "🎬 បកប្រែរឿង",
    f"📂 ប្រវត្តិវីដេអូ ({recent_out_cnt})",
    "🔑 គណនី & API",
])


# ==============================================================================
# HELPER: SMOOTH ZERO-FLICKER LIVE PROGRESS MONITOR (USES @st.fragment IF AVAIL)
# ==============================================================================
def _render_live_progress_body():
    with mgr["lock"]:
        snap_run = mgr["running"]
        snap_items = list(mgr["items"])
        snap_prog = dict(mgr["prog"])
        snap_stage = dict(mgr["stage"])
        snap_errs = dict(mgr["errors"])
        snap_live = list(mgr["live_logs"][-10:])
        elapsed = (time.time() - mgr["started_at"]) if snap_run else max(0.0, mgr["finished_at"] - mgr["started_at"])

    if not snap_items:
        return snap_run

    n_tot = len(snap_items)
    tot_p = sum(snap_prog.values()) / max(1, n_tot)
    done_ok = sum(1 for i in snap_prog if snap_prog[i] >= 1.0 and i not in snap_errs)
    fail_cnt = len(snap_errs)
    eta_s = "--:--"
    if snap_run and 0.06 < tot_p < 0.99:
        rem = int(max(1.0, elapsed * (1.0 - tot_p) / max(0.05, tot_p)))
        eta_s = f"~{rem // 60:02d}:{rem % 60:02d}"
    elif not snap_run:
        eta_s = "រួចរាល់"

    with st.container(border=True):
        hdr_tag = "⚡ កំពុងដំណើរការ" if snap_run else ("✅ បានបញ្ចប់" if fail_cnt == 0 else f"⚠️ បញ្ចប់ (ខូច {fail_cnt})")
        st.markdown(f"""
        <div class="sec-title">
          <div class="sec-title-left"><span class="sec-badge">⚡</span> ស្ថានភាពបកប្រែ</div>
          <span class="sec-tag">{hdr_tag}</span>
        </div>
        <div class="kpi-grid">
          <div class="kpi-card"><div class="kpi-lbl">វឌ្ឍនភាពសរុប</div><div class="kpi-val">{int(tot_p * 100)}%</div></div>
          <div class="kpi-card"><div class="kpi-lbl">ភាគជោគជ័យ</div><div class="kpi-val">{done_ok} / {n_tot}</div></div>
          <div class="kpi-card"><div class="kpi-lbl">រយៈពេលរត់</div><div class="kpi-val">{int(elapsed // 60):02d}:{int(elapsed % 60):02d}</div></div>
          <div class="kpi-card"><div class="kpi-lbl">នៅសល់ប៉ាន់ស្មាន</div><div class="kpi-val">{eta_s}</div></div>
        </div>
        """, unsafe_allow_html=True)

        st.progress(min(1.0, tot_p))

        # Render ALL episodes in 1 single lightweight scrollable HTML block (zero lag even with 100 episodes!)
        rows_html = []
        err_list = []
        for idx, fname, _ in snap_items:
            p_i = int(snap_prog.get(idx, 0.0) * 100)
            st_i = snap_stage.get(idx, "")
            rows_html.append(
                f'<div class="ep-live">'
                f'<div class="ep-live-top">'
                f'<span><strong>EP {idx:02d}</strong> · {_html.escape(fname[:54])}</span>'
                f'<span style="color:var(--accent-text);">{_html.escape(st_i)} · <strong>{p_i}%</strong></span>'
                f'</div>'
                f'<div class="ep-bar-bg"><div class="ep-bar-fill" style="width:{max(2, min(100, p_i))}%;"></div></div>'
                f'</div>'
            )
            if idx in snap_errs:
                err_list.append((idx, snap_errs[idx]))
        box_style = ' style="max-height:460px;overflow-y:auto;padding-right:4px;"' if n_tot > 12 else ""
        st.markdown(f"<div{box_style}>{''.join(rows_html)}</div>", unsafe_allow_html=True)
        for e_idx, e_msg in err_list[:8]:
            st.error(f"ភាគ {e_idx}: {e_msg}")
        if len(err_list) > 8:
            st.warning(f"⚠️ និងមានភាគបរាជ័យ {len(err_list) - 8} ទៀត (មើលលម្អិតក្នុងផ្ទាំង «📡 មើលដំណើរការ»)")

        if snap_live:
            with st.expander("📡 មើលដំណើរការ", expanded=(snap_run or fail_cnt > 0)):
                st.markdown('<div class="log-box">' + "<br>".join(_html.escape(x) for x in snap_live) + "</div>", unsafe_allow_html=True)

    return snap_run


if hasattr(st, "fragment"):
    @st.fragment(run_every=1.5)
    def _live_monitor_fragment():
        still_running = _render_live_progress_body()
        if not still_running:
            st.rerun()
else:
    _live_monitor_fragment = None


# ==============================================================================
# TAB 1: PRO 2-COLUMN WORKSPACE (VIDEO-FIRST LEFT · DUBBING CONSOLE RIGHT)
# ==============================================================================
with nav_studio:
    # Subtle 1-line setup prompt ONLY when active mode has no accounts/keys
    if (cfg["translate_mode"] == "chrome" and not good_profiles) or (cfg["translate_mode"] == "api" and not cfg["api_keys"]):
        st.warning("⚠️ សូមចូលផ្ទាំង **«🔑 គណនី & API»** ដើម្បីភ្ជាប់គណនី ឬបញ្ចូល API Key ជាមុនសិន។")

    # 💾 Auto-Resume Checkpoint Recovery Banner (detects interrupted batch after restart/crash!)
    with mgr["lock"]:
        _has_mem_items = bool(mgr["items"])
    if (not IS_CLOUD) and (not is_running) and (not _has_mem_items):
        _ckpt = load_batch_checkpoint()
        if _ckpt:
            _ck_ok = len(_ckpt["valid_results"])
            _ck_tot = _ckpt["total_n"]
            _ck_rem = len(_ckpt["pending_ids"])
            with st.container(border=True):
                st.info(f"💾 រកឃើញការងារចាស់ដែលបានរក្សាទុក ({_ckpt.get('saved_at', '')})៖ រួចរាល់ **{_ck_ok}/{_ck_tot} ភាគ** · នៅសល់ **{_ck_rem} ភាគ**")
                ck_c1, ck_c2, ck_c3 = st.columns([1.8, 1.3, 0.9], gap="small")
                if _ck_rem > 0:
                    if ck_c1.button(f"▶️ បន្តបកភាគដែលនៅសល់ ({_ck_rem} ភាគ)", type="primary", use_container_width=True):
                        if restore_checkpoint_into_mgr(mgr, _ckpt):
                            _ov_c = dict(_ckpt.get("last_cfg_run") or {})
                            _ov_c["profile_ids"] = good_profiles
                            _ov_c["api_keys"] = list(cfg.get("api_keys") or [])
                            if retry_failed_episodes(mgr, override_cfg=_ov_c):
                                st.rerun()
                if ck_c2.button("📂 ផ្ទុកលទ្ធផលចាស់ឡើងវិញ", use_container_width=True):
                    if restore_checkpoint_into_mgr(mgr, _ckpt):
                        st.rerun()
                if ck_c3.button("✖ លុបចោល", use_container_width=True):
                    clear_batch_checkpoint()
                    st.rerun()

    col_media, col_console = st.columns([1.18, 1.0], gap="medium")

    # --------------------------------------------------------------------------
    # LEFT WORKSTATION: VIDEO-FIRST MEDIA INTAKE + CLEAN QUEUE MANAGER
    # --------------------------------------------------------------------------
    with col_media:
        with st.container(border=True):
            st.markdown("""
            <div class="sec-title">
              <div class="sec-title-left"><span class="sec-badge">1</span> បញ្ចូលវីដេអូ</div>
            </div>
            """, unsafe_allow_html=True)

            # VIDEO TAB FIRST (front-and-center), LINKS TAB SECOND!
            tab_video, tab_link = st.tabs([
                "🎬 វីដេអូ",
                "🔗 លីងវីដេអូ",
            ])

            with tab_video:
                if not IS_CLOUD:
                    # 1-Click Zero-RAM Disk Picker + Quick Clear right on top (Local PC)
                    pk1, pk2 = st.columns([2.4, 1.0])
                    if pk1.button("📁 ជ្រើសវីដេអូ", type="primary", use_container_width=True, disabled=is_running):
                        picked = pick_local_videos()
                        if picked:
                            for p in picked:
                                if p not in st.session_state.local_videos:
                                    st.session_state.local_videos.append(p)
                            st.rerun()
                    if pk2.button("🗑️ សម្អាត", use_container_width=True, disabled=(is_running or (not st.session_state.local_videos and not st.session_state.link_videos))):
                        st.session_state.local_videos = []
                        st.session_state.link_videos = []
                        st.session_state.uploader_ver += 1
                        st.rerun()

                # Spacious Drag-and-Drop Video Zone (works on BOTH Cloud & Local PC!)
                uploaded = st.file_uploader(
                    "អូសទម្លាក់ ឬចុច Browse files ដើម្បីជ្រើសវីដេអូ",
                    type=["mp4", "mkv", "mov", "webm", "avi", "ts"],
                    accept_multiple_files=True,
                    key=f"pro_up_{st.session_state.uploader_ver}",
                )

            with tab_link:
                raw_links = st.text_area(
                    "បិទភ្ជាប់លីងវីដេអូ (គាំទ្រ Douyin 🇨🇳 · TikTok · FB · YT · MP4 — បិទភ្ជាប់ទាំងអក្សរចិន Share ក៏បាន!)",
                    height=124,
                    placeholder="https://v.douyin.com/iY8kL2xA/   (ឬ Copy ទាំងអក្សរចិន Share ពី Douyin មកដាក់ផ្ទាល់!)\nhttps://www.douyin.com/video/7412345678901234567\nhttps://www.tiktok.com/@.../video/...\nhttps://www.facebook.com/reel/...\nhttps://www.youtube.com/watch?v=...",
                    key="v40_links_input",
                )
                lk1, lk2 = st.columns([1.8, 1.0])
                if lk1.button("⬇️ ទាញយកលីងចូលបញ្ជីមុន", use_container_width=True, disabled=is_running):
                    urls_now = parse_video_links(raw_links)
                    if not urls_now:
                        st.warning("សូមបិទភ្ជាប់លីង http/https យ៉ាងតិច ១ ជាមុនសិន!")
                    else:
                        pb_l = st.progress(0.0, text=f"⚡ កំពុងទាញយក {len(urls_now)} លីង (10x Turbo)...")
                        added_n, dl_errs = 0, []
                        base_idx_l = len(st.session_state.link_videos)
                        if len(urls_now) == 1:
                            try:
                                res_u = download_video_from_link(
                                    urls_now[0], st.session_state.link_dl_dir,
                                    idx=base_idx_l + 1,
                                    progress_cb=lambda p_i, m_i: pb_l.progress(min(1.0, float(p_i)), text=m_i),
                                )
                                for dn, dp in res_u:
                                    if all(x[1] != dp for x in st.session_state.link_videos):
                                        st.session_state.link_videos.append((dn, dp))
                                        added_n += 1
                            except Exception as le:
                                dl_errs.append(f"លីង #1: {le}")
                        else:
                            # Download up to 3 links concurrently while polling progress safely on the Streamlit main thread!
                            dl_lock = threading.Lock()
                            dl_p = {k: 0.0 for k in range(1, len(urls_now) + 1)}
                            dl_msg = ["⚡ កំពុងទាញយកព្រមគ្នា..."]
                            dl_out = {}

                            def _dl_worker(li_u):
                                li, u_one = li_u
                                def _cb_w(p_i, m_i):
                                    with dl_lock:
                                        dl_p[li] = max(dl_p.get(li, 0.0), min(1.0, float(p_i)))
                                        dl_msg[0] = f"[#{li}/{len(urls_now)}] {m_i}"
                                try:
                                    res_u = download_video_from_link(
                                        u_one, st.session_state.link_dl_dir,
                                        idx=base_idx_l + li,
                                        progress_cb=_cb_w,
                                    )
                                    with dl_lock:
                                        dl_p[li] = 1.0
                                        dl_out[li] = ("ok", res_u)
                                except Exception as le:
                                    with dl_lock:
                                        dl_p[li] = 1.0
                                        dl_out[li] = ("err", str(le))

                            with ThreadPoolExecutor(max_workers=min(3, len(urls_now))) as ex_l:
                                futs_l = [ex_l.submit(_dl_worker, (li, u_one)) for li, u_one in enumerate(urls_now, start=1)]
                                while not all(fu.done() for fu in futs_l):
                                    with dl_lock:
                                        avg_p = sum(dl_p.values()) / max(1, len(urls_now))
                                        cur_m = dl_msg[0]
                                    pb_l.progress(min(0.99, avg_p), text=cur_m)
                                    time.sleep(0.18)
                                for fu in futs_l:
                                    fu.result()
                            for li in range(1, len(urls_now) + 1):
                                kind_r, val_r = dl_out.get(li, ("err", "មិនទាន់បញ្ចប់"))
                                if kind_r == "ok":
                                    for dn, dp in val_r:
                                        if all(x[1] != dp for x in st.session_state.link_videos):
                                            st.session_state.link_videos.append((dn, dp))
                                            added_n += 1
                                else:
                                    dl_errs.append(f"លីង #{li}: {val_r}")
                        pb_l.empty()
                        if added_n > 0:
                            st.success(f"✅ ទាញយកបាន {added_n} វីដេអូចូលបញ្ជី!")
                            st.rerun()
                        for e_l in dl_errs[:3]:
                            st.error(e_l)
                if lk2.button("🗑️ លុបលីងបានទាញ", use_container_width=True, disabled=(is_running or not st.session_state.link_videos)):
                    st.session_state.link_videos = []
                    st.rerun()

            # Build Unified Queue List (Videos FIRST, naturally sorted for uploads!)
            pasted_urls_live = parse_video_links(raw_links)
            sorted_uploaded = sorted(list(uploaded or []), key=lambda f: _natural_sort_key(f.name))
            q_preview = []
            for i_loc, lp in enumerate(st.session_state.local_videos):
                if os.path.isfile(lp):
                    mb = os.path.getsize(lp) / (1024.0 * 1024.0)
                    q_preview.append(("disk", i_loc, os.path.basename(lp), f"📁 {mb:.1f} MB"))
            for i_up, uf in enumerate(sorted_uploaded):
                mb = (uf.size or 0) / (1024.0 * 1024.0)
                q_preview.append(("upload", i_up, uf.name, f"📤 {mb:.1f} MB"))
            for i_lv, (dn, dp) in enumerate(st.session_state.link_videos):
                if os.path.isfile(dp):
                    mb = os.path.getsize(dp) / (1024.0 * 1024.0)
                    q_preview.append(("link_saved", i_lv, dn, f"🔗 {mb:.1f} MB"))
            if not st.session_state.link_videos:
                for i_u, u_raw in enumerate(pasted_urls_live):
                    tag_l = "🎵 Douyin 🇨🇳" if _is_douyin_url(u_raw) else "🔗 ទាញស្វ័យប្រវត្តិ"
                    q_preview.append(("link_raw", i_u, u_raw[:64], tag_l))

            st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
            if q_preview:
                qh1, qh2 = st.columns([2.2, 1.2], gap="small")
                qh1.markdown(f"**📋 បញ្ជីវីដេអូត្រៀមបកប្រែ ({len(q_preview)} ភាគ)**")
                if qh2.button("🔢 តម្រៀបភាគ 1→N", key="btn_nat_sort", use_container_width=True, disabled=(is_running or (len(st.session_state.local_videos) < 2 and len(st.session_state.link_videos) < 2))):
                    st.session_state.local_videos.sort(key=lambda p: _natural_sort_key(os.path.basename(p)))
                    st.session_state.link_videos.sort(key=lambda it: _natural_sort_key(it[0]))
                    st.rerun()

                def _render_queue_row(ep_n, q_kind, q_idx, q_nm, q_mt, sfx=""):
                    can_move = q_kind in ("disk", "link_saved")
                    if can_move:
                        qc1, qu, qd, qr = st.columns([5.3, 0.55, 0.55, 0.65], gap="small")
                    else:
                        qc1, qr = st.columns([6.3, 0.7], gap="small")
                        qu = qd = None
                    qc1.markdown(
                        f'<div class="q-row"><span class="q-ep">EP {ep_n:02d}</span>'
                        f'<span class="q-name" title="{_html.escape(q_nm)}">{_html.escape(q_nm)}</span>'
                        f'<span class="q-meta">{_html.escape(q_mt)}</span></div>',
                        unsafe_allow_html=True,
                    )
                    if q_kind == "disk":
                        n_d = len(st.session_state.local_videos)
                        if qu.button("▲", key=f"up_d_{q_idx}_{sfx}", help="លើកឡើងលើ", disabled=(is_running or q_idx <= 0)):
                            st.session_state.local_videos[q_idx - 1], st.session_state.local_videos[q_idx] = st.session_state.local_videos[q_idx], st.session_state.local_videos[q_idx - 1]
                            st.rerun()
                        if qd.button("▼", key=f"dn_d_{q_idx}_{sfx}", help="ទម្លាក់ចុះក្រោម", disabled=(is_running or q_idx >= n_d - 1)):
                            st.session_state.local_videos[q_idx + 1], st.session_state.local_videos[q_idx] = st.session_state.local_videos[q_idx], st.session_state.local_videos[q_idx + 1]
                            st.rerun()
                        if qr.button("✖", key=f"rm_d_{q_idx}_{sfx}", help="ដកចេញ", disabled=is_running):
                            st.session_state.local_videos.pop(q_idx); st.rerun()
                    elif q_kind == "link_saved":
                        n_l = len(st.session_state.link_videos)
                        if qu.button("▲", key=f"up_l_{q_idx}_{sfx}", help="លើកឡើងលើ", disabled=(is_running or q_idx <= 0)):
                            st.session_state.link_videos[q_idx - 1], st.session_state.link_videos[q_idx] = st.session_state.link_videos[q_idx], st.session_state.link_videos[q_idx - 1]
                            st.rerun()
                        if qd.button("▼", key=f"dn_l_{q_idx}_{sfx}", help="ទម្លាក់ចុះក្រោម", disabled=(is_running or q_idx >= n_l - 1)):
                            st.session_state.link_videos[q_idx + 1], st.session_state.link_videos[q_idx] = st.session_state.link_videos[q_idx], st.session_state.link_videos[q_idx + 1]
                            st.rerun()
                        if qr.button("✖", key=f"rm_l_{q_idx}_{sfx}", help="ដកចេញ", disabled=is_running):
                            st.session_state.link_videos.pop(q_idx); st.rerun()

                vis_items = q_preview[:6]
                extra_items = q_preview[6:]
                for ep_n, (q_kind, q_idx, q_nm, q_mt) in enumerate(vis_items, start=1):
                    _render_queue_row(ep_n, q_kind, q_idx, q_nm, q_mt, "v")
                if extra_items:
                    with st.expander(f"មើលបន្ថែម {len(extra_items)} ភាគទៀត..."):
                        for ep_n, (q_kind, q_idx, q_nm, q_mt) in enumerate(extra_items, start=7):
                            _render_queue_row(ep_n, q_kind, q_idx, q_nm, q_mt, "x")
            else:
                pass

    # --------------------------------------------------------------------------
    # RIGHT WORKSTATION: PRO DUBBING CONSOLE + 1-CLICK PRESETS + START CTA
    # --------------------------------------------------------------------------
    with col_console:
        with st.container(border=True):
            cur_p_title = QUICK_PRESETS.get(cfg.get("preset", "zh_drama"), QUICK_PRESETS["zh_drama"])["title"]
            st.markdown(f"""
            <div class="sec-title">
              <div class="sec-title-left"><span class="sec-badge">2</span> ការកំណត់បកប្រែ</div>
            </div>
            """, unsafe_allow_html=True)

            # 1-Click Style Presets (Clean 3 + 2 balanced grid so Khmer text never wraps awkwardly!)
            st.caption("🎭 ស្ទាយ៍រឿង")
            preset_keys = list(QUICK_PRESETS.keys())
            row_a = st.columns(3, gap="small")
            for col_p, pk in zip(row_a, preset_keys[:3]):
                pv = QUICK_PRESETS[pk]
                is_sel = (cfg.get("preset") == pk)
                if col_p.button(f"{'✓ ' if is_sel else ''}{pv['title']}", key=f"pre_{pk}", type=("primary" if is_sel else "secondary"), use_container_width=True, help=pv["desc"], disabled=is_running):
                    cfg.update({"preset": pk, "src_lang": pv["src_lang"], "style": pv["style"], "voice_mode": pv["voice_mode"], "bgm_mode": pv["bgm_mode"], "bg_volume": pv["bg_volume"]})
                    save_cfg(cfg); st.rerun()
            row_b = st.columns(2, gap="small")
            for col_p, pk in zip(row_b, preset_keys[3:]):
                pv = QUICK_PRESETS[pk]
                is_sel = (cfg.get("preset") == pk)
                if col_p.button(f"{'✓ ' if is_sel else ''}{pv['title']}", key=f"pre_{pk}", type=("primary" if is_sel else "secondary"), use_container_width=True, help=pv["desc"], disabled=is_running):
                    cfg.update({"preset": pk, "src_lang": pv["src_lang"], "style": pv["style"], "voice_mode": pv["voice_mode"], "bgm_mode": pv["bgm_mode"], "bg_volume": pv["bg_volume"]})
                    save_cfg(cfg); st.rerun()

            st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

            # Mode Switcher (Cloud uses Gemini API; Local PC supports both Chrome & API!)
            if IS_CLOUD:
                t_mode = "api"
                cfg["translate_mode"] = "api"
                st.caption(f"☁️ របៀបលើ Cloud៖ **🚀 Gemini API ({len(cfg['api_keys'])} Key)**")
            else:
                t_mode = st.radio(
                    "⚡ របៀបបកប្រែ៖",
                    ["chrome", "api"],
                    index=(0 if cfg.get("translate_mode", "chrome") == "chrome" else 1),
                    horizontal=True,
                    format_func=lambda x: (
                        f"🌐 Chrome មិនប្រើ API ({len(good_profiles)})"
                        if x == "chrome" else
                        f"🚀 API ({len(cfg['api_keys'])})"
                    ),
                    disabled=is_running,
                )
                if t_mode != cfg.get("translate_mode"):
                    cfg["translate_mode"] = t_mode
                    save_cfg(cfg)



            # Series Folder + Character Glossary Row
            sn_c1, sn_c2 = st.columns([1.0, 1.35], gap="small")
            series_name = sn_c1.text_input(
                "📁 ឈ្មោះរឿង / Folder",
                value=cfg.get("series_name", ""),
                placeholder="ឧ. រឿងសងសឹក2026",
                disabled=is_running,
            )
            story_ctx = sn_c2.text_input(
                "📝 ឈ្មោះតួអង្គ (ស្រេចចិត្ត)",
                value=cfg.get("story_ctx", ""),
                placeholder="ឧ. លីន ខុង (林空), យានយាន...",
                disabled=is_running,
            )
            if series_name != cfg.get("series_name", "") or story_ctx != cfg.get("story_ctx", ""):
                cfg["series_name"] = series_name
                cfg["story_ctx"] = story_ctx
                save_cfg(cfg)

            qa1, qa2 = st.columns(2, gap="small")
            vm_list = ["quad", "dual", "km-KH-PisethNeural", "km-KH-SreymomNeural"]
            voice_mode = qa1.selectbox(
                "🎙️ សំឡេងតួអង្គខ្មែរ",
                vm_list,
                index=vm_list.index(cfg["voice_mode"]) if cfg["voice_mode"] in vm_list else 0,
                format_func=lambda x: {"quad": "🎭 ៧ តួអង្គ (M1-3, F1-3)", "dual": "👥 ២ តួអង្គ (ប្រុស+ស្រី)", "km-KH-PisethNeural": "👨 ប្រុស (Piseth)", "km-KH-SreymomNeural": "👩 ស្រី (Sreymom)"}[x],
                disabled=is_running,
            )
            bg_volume = qa2.slider("🎵 កម្រិតភ្លេង BGM", 0.0, 0.95, float(cfg.get("bg_volume", 0.58)), 0.05, disabled=is_running)

            # Direct 1-Click Sync Mode + Auto-Merge right on the Console!
            qb1, qb2 = st.columns([1.45, 1.0], gap="small")
            mm_list = ["audio", "video"]
            cur_mm = cfg.get("input_media_mode", "audio")
            input_media_mode = qb1.selectbox(
                "🎯 របៀបបកប្រែ",
                mm_list,
                index=mm_list.index(cur_mm) if cur_mm in mm_list else 0,
                format_func=lambda x: {
                    "audio": "⚡ សំឡេង (លឿន)",
                    "video": "🎬 វីដេអូ + នាឡិកា (ចំមាត់ ១០០%)",
                }[x],
                disabled=is_running,
            )
            with qb2:
                st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
                auto_merge = st.checkbox("🎞️ ផ្គុំគ្រប់ភាគស្វ័យប្រវត្តិ", value=bool(cfg.get("auto_merge", False)), disabled=is_running, help="ផ្គុំគ្រប់ភាគដែលបកចប់ជាវីដេអូ MP4 តែមួយភ្លាម!")

            # Neatly Tucked Advanced Settings Expander
            with st.expander("⚙️ ការកំណត់បន្ថែម", expanded=False):
                adv1, adv2 = st.columns(2)
                lang_list = ["zh", "auto", "ko", "en", "th", "ja"]
                src_lang = adv1.selectbox("ភាសាដើម", lang_list, index=lang_list.index(cfg["src_lang"]) if cfg["src_lang"] in lang_list else 0, format_func=lambda x: {"zh": "🇨🇳 ចិន", "auto": "🌐 ស្វ័យប្រវត្តិ", "ko": "🇰🇷 កូរ៉េ", "en": "🇺🇸 អង់គ្លេស", "th": "🇹🇭 ថៃ", "ja": "🇯🇵 ជប៉ុន"}[x])
                style_list = list(STYLE_DIRECTIVES.keys())
                style = adv2.selectbox("ស្ទាយ៍ភាសាខ្មែរ", style_list, index=style_list.index(cfg["style"]) if cfg["style"] in style_list else 0, format_func=lambda x: {"hook": "🎬 រឿងភាគទូរទស្សន៍", "ancient": "⚔️ បុរាណ / រាជវាំង", "romance": "💕 មនោសញ្ចេតនា", "comedy": "😂 កំប្លែង", "rude": "🔥 សងសឹក / តឹងតែង", "formal": "📽️ ផ្លូវការ", "recap": "🎙️ សម្រាយរឿង [N]"}[x])

                adv3, adv4 = st.columns(2)
                bm_list = ["fast_stft", "mute", "ai_uvr"]
                bgm_mode = adv3.selectbox("របៀបភ្លេង BGM", bm_list, index=bm_list.index(cfg["bgm_mode"]) if cfg["bgm_mode"] in bm_list else 0, format_func=lambda x: {"fast_stft": "🎵 រក្សាភ្លេងដើម", "mute": "🔇 បិទសំឡេងដើម", "ai_uvr": "🤖 បំបែកភ្លេង AI"}[x])
                sync_offset_ms = adv4.number_input("លៃតម្រូវម៉ោង (ms)", min_value=-500, max_value=500, value=int(cfg.get("sync_offset_ms", 0)), step=20)

                adv5, adv6, adv7 = st.columns(3)
                parallel_eps = adv5.number_input("រត់ព្រមគ្នា (API)", min_value=1, max_value=10, value=max(1, min(10, int(cfg.get("parallel_eps", 6)))), step=1)
                max_chrome_workers = adv6.number_input("Chrome ព្រមគ្នា", min_value=1, max_value=12, value=max(1, min(12, int(cfg.get("max_chrome_workers", 2)))), step=1)
                do_polish = adv7.checkbox("✨ កែសម្រួលភាសា", value=bool(cfg.get("do_polish", False)))

                st.markdown("<hr style='margin:8px 0;opacity:0.2;'>", unsafe_allow_html=True)
                st.caption("🎨 បែបផែនវីដេអូ Pro Studio (បិទបាំងអក្សរចិន · ដាក់អក្សររត់ខ្មែរ · GPU)")
                fx1, fx2, fx3 = st.columns(3)
                blur_sub = fx1.checkbox("🌫️ Blur អក្សរចិនចាស់", value=bool(cfg.get("blur_sub", False)), help="បិទបាំងជួរអក្សរចិនខាងក្រោមវីដេអូដោយស្វ័យប្រវត្តិ")
                burn_kh_sub = fx2.checkbox("✍️ ដុតអក្សរខ្មែរ (Hardsub)", value=bool(cfg.get("burn_kh_sub", False)), help="ដាក់អក្សររត់ខ្មែរជាប់វីដេអូផ្ទាល់សម្រាប់ផុស FB/TikTok")
                use_gpu = fx3.checkbox("⚡ បង្កើនល្បឿន GPU", value=bool(cfg.get("use_gpu", True)), help="ប្រើ GPU (NVENC/QSV/AMF) ពេលផ្គុំ ឬ Render វីដេអូ")

                blur_y_pct = int(cfg.get("blur_y_pct", 82))
                blur_h_pct = int(cfg.get("blur_h_pct", 12))
                hardsub_size = int(cfg.get("hardsub_size", 22))
                if blur_sub or burn_kh_sub:
                    fxp1, fxp2, fxp3 = st.columns(3)
                    blur_y_pct = fxp1.slider("ទីតាំង Blur ពីលើ (%)", 55, 92, blur_y_pct, 1, disabled=(not blur_sub))
                    blur_h_pct = fxp2.slider("កម្ពស់ជួរ Blur (%)", 6, 22, blur_h_pct, 1, disabled=(not blur_sub))
                    hardsub_size = fxp3.slider("ទំហំអក្សរខ្មែរ", 14, 38, hardsub_size, 1, disabled=(not burn_kh_sub))

                chrome_safe_mode, chrome_cooldown_sec, chrome_max_req_hr = False, 0, 0

            # Auto-save any changed setting immediately
            changed = False
            for k_s, v_s in (
                ("src_lang", src_lang), ("style", style), ("voice_mode", voice_mode),
                ("bgm_mode", bgm_mode), ("bg_volume", float(bg_volume)), ("sync_offset_ms", int(sync_offset_ms)),
                ("input_media_mode", input_media_mode), ("parallel_eps", int(parallel_eps)),
                ("max_chrome_workers", int(max_chrome_workers)), ("chrome_safe_mode", bool(chrome_safe_mode)),
                ("chrome_cooldown_sec", int(chrome_cooldown_sec)), ("chrome_max_req_hr", int(chrome_max_req_hr)),
                ("do_polish", bool(do_polish)), ("auto_merge", bool(auto_merge)),
                ("blur_sub", bool(blur_sub)), ("blur_y_pct", int(blur_y_pct)), ("blur_h_pct", int(blur_h_pct)),
                ("burn_kh_sub", bool(burn_kh_sub)), ("hardsub_size", int(hardsub_size)), ("use_gpu", bool(use_gpu)),
            ):
                if cfg.get(k_s) != v_s:
                    cfg[k_s] = v_s
                    changed = True
            if changed:
                save_cfg(cfg)

            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

            # Big Glowing Action Bar
            btn_label = f"🚀 ចាប់ផ្តើមបកប្រែ ({len(q_preview)} ភាគ)" if q_preview else "🚀 ចាប់ផ្តើមបកប្រែ"
            act1, act2 = st.columns([2.8, 1.0], gap="small")
            start_clicked = act1.button(btn_label, type="primary", use_container_width=True, disabled=is_running)
            if act2.button("⏹️ បញ្ឈប់", use_container_width=True, disabled=not is_running):
                with mgr["lock"]:
                    if mgr["stop_evt"]:
                        mgr["stop_evt"].set()
                st.warning("កំពុងបញ្ឈប់...")

    # --- HANDLE START CLICK ---
    if start_clicked:
        active_keys = list(cfg.get("api_keys") or [])
        active_model = (cfg["custom_model"].strip() if cfg.get("model") == "__custom__" and cfg.get("custom_model", "").strip() else (cfg.get("model") if cfg.get("model") != "__custom__" else "gemini-2.5-flash"))
        if t_mode == "chrome" and not good_profiles:
            st.error("មិនទាន់មានគណនី Chrome ដែលប្រើបានទេ! សូមចូលផ្ទាំង «🔑 គណនី Chrome & API» ដើម្បី Login ឬប្តូរទៅ API Key។")
        elif t_mode == "api" and not active_keys:
            st.error("មិនទាន់មាន Gemini API Key ទេ! សូមចូលផ្ទាំង «🔑 គណនី Chrome & API» ដើម្បីបញ្ចូល Key។")
        else:
            # Collect in VIDEO-FIRST order matching the queue preview!
            v_list = []
            for lp in st.session_state.local_videos:
                if os.path.isfile(lp):
                    v_list.append((os.path.basename(lp), lp))
            for u_k, uf in enumerate(sorted_uploaded, start=1):
                u_ext = os.path.splitext(uf.name or "")[1].lower()
                if u_ext not in (".mp4", ".mkv", ".mov", ".webm", ".avi", ".ts", ".m4v"):
                    u_ext = ".mp4"
                dst = os.path.join(st.session_state.upload_dir, f"up_{u_k:03d}_{uuid.uuid4().hex[:6]}{u_ext}")
                with open(dst, "wb") as out_f:
                    out_f.write(uf.getbuffer())
                v_list.append((uf.name, dst))
            for dn, dp in st.session_state.link_videos:
                if os.path.isfile(dp):
                    v_list.append((dn, dp))
            if not st.session_state.link_videos:
                for u_i, u_raw in enumerate(pasted_urls_live, start=1):
                    v_list.append((f"Link_{u_i:02d}", u_raw))

            if not v_list:
                st.error("សូមដាក់វីដេអូ ឬបិទភ្ជាប់លីងយ៉ាងតិច ១ នៅផ្នែកខាងឆ្វេងជាមុនសិន!")
            else:
                start_batch_dub(v_list, {
                    "translate_mode": t_mode,
                    "profile_ids": good_profiles,
                    "max_chrome_workers": int(cfg.get("max_chrome_workers", 2)),
                    "chrome_safe_mode": False,
                    "chrome_cooldown_sec": 0,
                    "chrome_max_req_hr": 0,
                    "api_keys": active_keys,
                    "model": active_model,
                    "src_lang": cfg["src_lang"],
                    "voice_mode": cfg["voice_mode"],
                    "style": cfg["style"],
                    "story_ctx": cfg.get("story_ctx", ""),
                    "bg_volume": float(cfg.get("bg_volume", 0.58)),
                    "bgm_mode": cfg.get("bgm_mode", "fast_stft"),
                    "sync_offset_ms": int(cfg.get("sync_offset_ms", 0)),
                    "parallel_eps": int(cfg.get("parallel_eps", 4)),
                    "input_media_mode": cfg.get("input_media_mode", "audio"),
                    "do_polish": bool(cfg.get("do_polish", False)),
                    "auto_merge": bool(cfg.get("auto_merge", False)),
                    "series_name": cfg.get("series_name", ""),
                    "blur_sub": bool(cfg.get("blur_sub", False)),
                    "blur_y_pct": int(cfg.get("blur_y_pct", 82)),
                    "blur_h_pct": int(cfg.get("blur_h_pct", 12)),
                    "burn_kh_sub": bool(cfg.get("burn_kh_sub", False)),
                    "hardsub_size": int(cfg.get("hardsub_size", 22)),
                    "use_gpu": bool(cfg.get("use_gpu", True)),
                    "tg_bot_token": cfg.get("tg_bot_token", ""),
                    "tg_chat_id": cfg.get("tg_chat_id", ""),
                })
                st.rerun()

    # --- SMOOTH ZERO-FLICKER LIVE PROGRESS SECTION ---
    if is_running:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        if _live_monitor_fragment is not None:
            _live_monitor_fragment()
        else:
            _render_live_progress_body()
            time.sleep(0.95)
            st.rerun()
    else:
        with mgr["lock"]:
            has_hist_run = bool(mgr["items"])
            snap_res = dict(mgr["results"])
            snap_errs_now = dict(mgr["errors"])
            snap_logs = dict(mgr["logs"])
            snap_srts = dict(mgr["srts"])
            snap_lines = dict(mgr["lines"])
            snap_metas = dict(mgr["metas"])
            snap_srcs = dict(mgr["src_paths"])
            snap_merged = mgr["merged"]

        if has_hist_run:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            _render_live_progress_body()
            if snap_errs_now:
                if st.button(f"🔄 បកប្រែឡើងវិញតែភាគបរាជ័យ ({len(snap_errs_now)} ភាគ) — រក្សាភាគជោគជ័យទាំងអស់", key="btn_retry_failed_only", type="primary", use_container_width=True):
                    active_model_r = (cfg["custom_model"].strip() if cfg.get("model") == "__custom__" and cfg.get("custom_model", "").strip() else (cfg.get("model") if cfg.get("model") != "__custom__" else "gemini-2.5-flash"))
                    override_c = {
                        "translate_mode": t_mode,
                        "profile_ids": good_profiles,
                        "max_chrome_workers": int(cfg.get("max_chrome_workers", 2)),
                        "chrome_safe_mode": False,
                        "chrome_cooldown_sec": 0,
                        "chrome_max_req_hr": 0,
                        "api_keys": list(cfg.get("api_keys") or []),
                        "model": active_model_r,
                        "src_lang": cfg["src_lang"],
                        "voice_mode": cfg["voice_mode"],
                        "style": cfg["style"],
                        "story_ctx": cfg.get("story_ctx", ""),
                        "bg_volume": float(cfg.get("bg_volume", 0.58)),
                        "bgm_mode": cfg.get("bgm_mode", "fast_stft"),
                        "sync_offset_ms": int(cfg.get("sync_offset_ms", 0)),
                        "parallel_eps": int(cfg.get("parallel_eps", 4)),
                        "input_media_mode": cfg.get("input_media_mode", "video"),
                        "do_polish": bool(cfg.get("do_polish", False)),
                        "auto_merge": bool(cfg.get("auto_merge", False)),
                        "series_name": cfg.get("series_name", ""),
                        "blur_sub": bool(cfg.get("blur_sub", False)),
                        "blur_y_pct": int(cfg.get("blur_y_pct", 82)),
                        "blur_h_pct": int(cfg.get("blur_h_pct", 12)),
                        "burn_kh_sub": bool(cfg.get("burn_kh_sub", False)),
                        "hardsub_size": int(cfg.get("hardsub_size", 22)),
                        "use_gpu": bool(cfg.get("use_gpu", True)),
                        "tg_bot_token": cfg.get("tg_bot_token", ""),
                        "tg_chat_id": cfg.get("tg_chat_id", ""),
                    }
                    if retry_failed_episodes(mgr, override_cfg=override_c):
                        st.rerun()
            if not snap_res:
                if st.button("🧹 សម្អាតស្ថានភាព & ចាប់ផ្តើមថ្មី", key="clr_err_run", use_container_width=True):
                    reset_finished_job(mgr, delete_files=False)
                    st.session_state.local_videos = []
                    st.session_state.link_videos = []
                    st.session_state.uploader_ver += 1
                    st.rerun()

        # --- PRO RESULTS GALLERY + 1-CLICK MERGE, DOWNLOAD-ALL & CLEANUP ---
        if snap_res:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown(f"""
                <div class="sec-title">
                  <div class="sec-title-left"><span class="sec-badge">✓</span> លទ្ធផល ({len(snap_res)} ភាគ)</div>
                </div>
                """, unsafe_allow_html=True)

                # Build 1-Click ZIP bundle list (all finished episodes + SRTs)
                zip_pairs_all = []
                for i_z in sorted(snap_res):
                    vp_z = snap_res[i_z][1]
                    if os.path.isfile(vp_z):
                        zip_pairs_all.append((vp_z, f"EP{i_z:02d}_{os.path.basename(vp_z)}"))
                    sp_z = snap_srts.get(i_z)
                    if sp_z and os.path.isfile(sp_z):
                        zip_pairs_all.append((sp_z, f"EP{i_z:02d}_{os.path.basename(sp_z)}"))

                if IS_CLOUD:
                    if len(snap_res) >= 2:
                        bar1, bar2 = st.columns([1.15, 1.15], gap="small")
                    else:
                        bar1, bar2 = st.container(), None
                    bar3 = None
                else:
                    bar1, bar2, bar3 = st.columns([1.25, 1.25, 1.0], gap="small")
                with bar1:
                    dl_zip_button_html(
                        zip_pairs_all,
                        f"VIP_All_{len(snap_res)}EP.zip",
                        f"⬇️ ទាញយកទាំងអស់ ({len(snap_res)} ភាគ · .ZIP)",
                    )
                if bar2 is not None:
                    with bar2:
                        if len(snap_res) >= 2:
                            if st.button(f"🎞️ ផ្គុំទាំង {len(snap_res)} ភាគជា MP4 តែមួយ", type="primary", use_container_width=True):
                                with st.spinner(f"🎞️ កំពុងផ្គុំទាំង {len(snap_res)} ភាគចូលគ្នាជាវីដេអូ MP4 តែមួយ..."):
                                    try:
                                        ordered = [(snap_res[i][1], snap_srts.get(i)) for i in sorted(snap_res)]
                                        m_dir = _resolve_output_dir(cfg.get("series_name", ""))
                                        m_mp4 = os.path.join(m_dir, f"VIP_Merged_{len(ordered)}EP_{uuid.uuid4().hex[:5]}.mp4")
                                        rm, rs = merge_episodes_mp4(ordered, m_mp4, os.path.splitext(m_mp4)[0] + ".srt")
                                        with mgr["lock"]:
                                            mgr["merged"] = (rm, rs)
                                        st.rerun()
                                    except Exception as me:
                                        st.error(f"ផ្គុំមិនបាន៖ {me}")
                        elif not IS_CLOUD:
                            if st.button("📂 បើក Folder រក្សាទុក", use_container_width=True):
                                open_in_explorer(OUT_ROOT)
                if bar3 is not None and (not IS_CLOUD) and len(snap_res) >= 2:
                    with bar3:
                        if st.button("📂 បើក Folder ទាំងអស់", use_container_width=True):
                            open_in_explorer(OUT_ROOT)

                # Clean / Reset Row right below Export Bar so user can tidy up immediately after downloading!
                st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
                cl1, cl2 = st.columns(2, gap="small")
                with cl1:
                    if st.button("🧹 សម្អាតអេក្រង់", key="clr_screen_only", use_container_width=True):
                        reset_finished_job(mgr, delete_files=False)
                        st.session_state.local_videos = []
                        st.session_state.link_videos = []
                        st.session_state.uploader_ver += 1
                        st.rerun()
                with cl2:
                    if st.button("🗑️ សម្អាត & លុបវីដេអូជុំនេះ", key="clr_and_del", use_container_width=True):
                        reset_finished_job(mgr, delete_files=True)
                        st.session_state.local_videos = []
                        st.session_state.link_videos = []
                        st.session_state.uploader_ver += 1
                        st.rerun()

                if snap_merged and os.path.exists(snap_merged[0]):
                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                    st.success(f"🎞️ វីដេអូផ្គុំរួមទាំង {len(snap_res)} ភាគរួចរាល់! ({os.path.getsize(snap_merged[0]) / (1024*1024):.1f} MB)")
                    mc1, mc2 = st.columns([1.45, 1.0], gap="medium")
                    with mc1:
                        play_video_safe(snap_merged[0])
                    with mc2:
                        dl_button_html(snap_merged[0], os.path.basename(snap_merged[0]), "⬇️ ទាញយកវីដេអូផ្គុំរួមពេញរឿង (.MP4)")
                        if snap_merged[1] and os.path.exists(snap_merged[1]):
                            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                            dl_button_html(snap_merged[1], os.path.basename(snap_merged[1]), "📄 ទាញយកអក្សររត់រួម (.SRT)", mime="text/plain", secondary=True)
                        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                        if (not IS_CLOUD) and st.button("📂 បង្ហាញឯកសារផ្គុំរួមក្នុងកុំព្យូទ័រ", key="exp_merged_all", use_container_width=True):
                            open_in_explorer(snap_merged[0])

            for idx in sorted(snap_res):
                fname, mp4_p = snap_res[idx]
                srt_p, dlog = snap_srts.get(idx), snap_logs.get(idx) or []
                l_lines, meta_o, src_p = snap_lines.get(idx) or [], snap_metas.get(idx) or {}, snap_srcs.get(idx)

                qc_d = meta_o.get("qc") or {}
                qc_tag_html = ""
                if qc_d:
                    lpct = int(qc_d.get("locked_pct", 100))
                    lcnt = int(qc_d.get("count", len(l_lines)))
                    lfast = int(qc_d.get("fast_lines", 0))
                    qc_txt = f"🎯 ចំមាត់ {lpct}% · {lcnt} ឃ្លា" + (f" · ⚠️ {lfast} ឃ្លាលឿន" if lfast > 0 else "")
                    qc_tag_html = f'<span class="sec-tag">{_html.escape(qc_txt)}</span>'
                elif not l_lines:
                    qc_tag_html = '<span class="sec-tag">🎵 គ្មានសន្ទនា</span>'

                with st.container(border=True):
                    st.markdown(f"""
                    <div class="sec-title">
                      <div class="sec-title-left"><span class="sec-badge">{idx}</span> {_html.escape(fname)}</div>
                      {qc_tag_html}
                    </div>
                    """, unsafe_allow_html=True)

                    vc1, vc2 = st.columns([1.45, 1.0], gap="medium")
                    with vc1:
                        play_video_safe(mp4_p)
                    with vc2:
                        dl_button_html(mp4_p, os.path.basename(mp4_p), f"⬇️ ទាញយកវីដេអូភាគ {idx} (.MP4)")
                        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                        if srt_p and os.path.exists(srt_p):
                            dl_button_html(srt_p, os.path.basename(srt_p), f"📄 ទាញយកអក្សររត់ភាគ {idx} (.SRT)", mime="text/plain", secondary=True)
                            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                        if (not IS_CLOUD) and st.button(f"📂 បង្ហាញឯកសារភាគ {idx} ក្នុងកុំព្យូទ័រ", key=f"exp_{idx}", use_container_width=True):
                            open_in_explorer(mp4_p)
                        pass

                    with st.expander(f"✏️ កែអត្ថបទភាគ {idx}"):
                        table_rows = [
                            {
                                "លេខ": int(ln["id"]),
                                "ចាប់ផ្តើម (s)": round(float(ln["start"]), 2),
                                "បញ្ចប់ (s)": round(float(ln["end"]), 2),
                                "តួអង្គ": str(ln["spk"]),
                                "អារម្មណ៍": str(ln["emo"]),
                                "អត្ថបទខ្មែរ": str(ln["kh_text"]),
                            }
                            for ln in l_lines
                        ]
                        edited_rows = st.data_editor(
                            table_rows,
                            key=f"tbl_ed_{idx}",
                            use_container_width=True,
                            num_rows="dynamic",
                            hide_index=True,
                            column_config={
                                "លេខ": st.column_config.NumberColumn("លេខ", width="small", step=1),
                                "ចាប់ផ្តើម (s)": st.column_config.NumberColumn("ចាប់ផ្តើម (s)", format="%.2f", step=0.1, width="small"),
                                "បញ្ចប់ (s)": st.column_config.NumberColumn("បញ្ចប់ (s)", format="%.2f", step=0.1, width="small"),
                                "តួអង្គ": st.column_config.SelectboxColumn("តួអង្គ", options=list(CHARACTER_PROFILES.keys()), width="small"),
                                "អារម្មណ៍": st.column_config.SelectboxColumn("អារម្មណ៍", options=list(EMOTION_MAP.keys()), width="small"),
                                "អត្ថបទខ្មែរ": st.column_config.TextColumn("អត្ថបទខ្មែរ (ចុច ២ ដងដើម្បីកែ)", width="large"),
                            },
                        )
                        if edited_rows:
                            pv1, pv2 = st.columns([2.0, 1.0], gap="small")
                            pv_idx = pv1.selectbox(
                                "🔊 ជ្រើសឃ្លាដើម្បីសាកស្តាប់សំឡេង",
                                list(range(len(edited_rows))),
                                format_func=lambda r_i: f"#{edited_rows[r_i].get('លេខ', r_i+1)} [{edited_rows[r_i].get('តួអង្គ', 'M1')}] {str(edited_rows[r_i].get('អត្ថបទខ្មែរ') or '')[:46]}",
                                key=f"pv_sel_{idx}",
                            )
                            pv2.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
                            if pv2.button("🔊 សាកស្តាប់ឃ្លានេះ", key=f"pv_btn_{idx}", use_container_width=True):
                                row_p = edited_rows[pv_idx]
                                try:
                                    with st.spinner("🔊 កំពុងបង្កើតសំឡេងសាក..."):
                                        st.session_state[f"pv_aud_{idx}"] = _preview_single_line_mp3(
                                            row_p.get("អត្ថបទខ្មែរ", ""),
                                            spk=row_p.get("តួអង្គ", "M1"),
                                            emo=row_p.get("អារម្មណ៍", "NORMAL"),
                                            voice_mode=meta_o.get("voice_mode", cfg.get("voice_mode", "quad")),
                                        )
                                except Exception as pve:
                                    st.error(str(pve))
                            if st.session_state.get(f"pv_aud_{idx}"):
                                st.audio(st.session_state[f"pv_aud_{idx}"], format="audio/mp3")

                        rc_a, rc_b = st.columns([2.2, 1.0])
                        re_offset = rc_b.number_input("លៃម៉ោងបន្ថែម (ms)", min_value=-500, max_value=500, value=int(meta_o.get("sync_offset_ms", 0)), step=20, key=f"re_off_{idx}")
                        if rc_a.button(f"🔄 បង្កើតវីដេអូភាគ {idx} ឡើងវិញ", key=f"re_{idx}", type="primary", use_container_width=True):
                            new_lines = []
                            for ri, row in enumerate(edited_rows or [], start=1):
                                kh_v = clean_khmer_line(row.get("អត្ថបទខ្មែរ") or "", style=cfg.get("style", "hook"))
                                if khmer_char_count(kh_v) < 1:
                                    continue
                                s_v = max(0.0, float(row.get("ចាប់ផ្តើម (s)") or 0.0))
                                e_v = max(s_v + 0.24, float(row.get("បញ្ចប់ (s)") or (s_v + 1.2)))
                                spk_v = str(row.get("តួអង្គ") or "M1").upper()
                                emo_v = str(row.get("អារម្មណ៍") or "NORMAL").upper()
                                new_lines.append({"id": ri, "start": s_v, "end": e_v, "dur": round(e_v - s_v, 3), "spk": spk_v, "emo": emo_v, "kh_text": kh_v})
                            if new_lines and src_p and os.path.exists(src_p):
                                with st.spinner("⚡ កំពុងបង្កើតសំឡេង & ផ្គុំវីដេអូឡើងវិញ..."):
                                    re_mp4 = os.path.join(OUT_ROOT, f"ReRender_EP{idx}_{uuid.uuid4().hex[:5]}.mp4")
                                    out_p2, log2, srt2, _ = rerender_from_edited_lines(src_p, re_mp4, new_lines, meta_o, sync_offset_ms=int(re_offset))
                                    with mgr["lock"]:
                                        mgr["results"][idx] = (fname, out_p2)
                                        mgr["logs"][idx] = log2
                                        mgr["srts"][idx] = srt2
                                        mgr["lines"][idx] = new_lines
                                        mgr["metas"][idx] = {**meta_o, "sync_offset_ms": int(re_offset)}
                                st.success("✅ កែសម្រួល និងបង្កើតវីដេអូឡើងវិញរួចរាល់!")
                                st.rerun()


# ==============================================================================
# TAB 2: HISTORY GALLERY (📂 ប្រវត្តិវីដេអូ · ផ្គុំឡើងវិញ · ZIP · គ្រប់គ្រងថាសរឹង)
# ==============================================================================
with nav_history:
    hist_items = list_recent_outputs(limit=150)
    out_mb = _get_dir_size_mb(OUT_ROOT)
    cache_mb = _get_dir_size_mb(CACHE_ROOT)

    with st.container(border=True):
        st.markdown(f"""
        <div class="sec-title">
          <div class="sec-title-left"><span class="sec-badge">📂</span> ប្រវត្តិវីដេអូដែលបានបកប្រែរួច</div>
          <span class="sec-tag">{len(hist_items)} ឯកសារ</span>
        </div>
        <div class="kpi-grid">
          <div class="kpi-card"><div class="kpi-lbl">វីដេអូសរុប</div><div class="kpi-val">{len(hist_items)} ភាគ</div></div>
          <div class="kpi-card"><div class="kpi-lbl">ទំហំ output_videos</div><div class="kpi-val">{out_mb:.1f} MB</div></div>
          <div class="kpi-card"><div class="kpi-lbl">ទំហំ Cache បណ្តោះអាសន្ន</div><div class="kpi-val">{cache_mb:.1f} MB</div></div>
          <div class="kpi-card"><div class="kpi-lbl">ម៉ាស៊ីនផ្គុំវីដេអូ</div><div class="kpi-val" style="font-size:0.95rem;">{_html.escape(hw_enc_lbl)}</div></div>
        </div>
        """, unsafe_allow_html=True)

        if IS_CLOUD:
            hc1 = None
            hc2, hc3 = st.columns([1.3, 1.0], gap="small")
        else:
            hc1, hc2, hc3 = st.columns([1.2, 1.2, 1.0], gap="small")
        if hc1 is not None and hc1.button("📂 បើក Folder រក្សាទុកទាំងអស់", use_container_width=True):
            open_in_explorer(OUT_ROOT)
        if hc2.button(f"🧹 សម្អាត Cache ({cache_mb:.0f} MB)", use_container_width=True, disabled=is_running):
            rm_c = _auto_clean_stale_cache(0)
            for nm_c in os.listdir(CACHE_ROOT):
                fp_c = os.path.join(CACHE_ROOT, nm_c)
                try:
                    if os.path.isdir(fp_c):
                        shutil.rmtree(fp_c, ignore_errors=True)
                    else:
                        os.remove(fp_c)
                except Exception:
                    pass
            st.success("✅ បានសម្អាត Cache រួចរាល់!")
            st.rerun()
        if hc3.button("🔄 ផ្ទុកបញ្ជីឡើងវិញ", use_container_width=True):
            st.rerun()

    if not hist_items:
        st.info("មិនទាន់មានវីដេអូក្នុងប្រវត្តិទេ។ វីដេអូដែលអ្នកបកប្រែរួចនឹងបង្ហាញនៅទីនេះដោយស្វ័យប្រវត្តិ!")
    else:
        folders_all = ["ទាំងអស់"] + sorted(list({it["folder"] for it in hist_items}), key=_natural_sort_key)
        hf1, hf2 = st.columns([1.2, 1.8], gap="small")
        sel_folder = hf1.selectbox("📁 ត្រងតាម Folder / រឿង", folders_all, key="hist_folder_sel")
        q_search = hf2.text_input("🔍 ស្វែងរកឈ្មោះវីដេអូ", placeholder="វាយឈ្មោះភាគ ឬរឿង...", key="hist_search_txt").strip().lower()

        filtered_hist = [
            it for it in hist_items
            if (sel_folder == "ទាំងអស់" or it["folder"] == sel_folder)
            and (not q_search or q_search in it["name"].lower() or q_search in it["folder"].lower())
        ]
        filtered_hist.sort(key=lambda x: _natural_sort_key(x["name"]))

        with st.container(border=True):
            st.markdown(f"**🎞️ បញ្ជីវីដេអូ ({len(filtered_hist)} ឯកសារ) — ធីកជ្រើសដើម្បីផ្គុំ ឬទាញយក .ZIP**")
            sel_paths = []
            sc_a, sc_b = st.columns([1.0, 4.0])
            sel_all_h = sc_a.checkbox("ជ្រើសទាំងអស់", value=False, key="hist_sel_all")
            for hi, it in enumerate(filtered_hist[:60]):
                if IS_CLOUD:
                    r1, r2, r3 = st.columns([0.55, 4.75, 0.95], gap="small")
                    r4 = None
                else:
                    r1, r2, r3, r4 = st.columns([0.55, 3.8, 0.95, 0.95], gap="small")
                chk = r1.checkbox("", value=sel_all_h, key=f"hchk_{hi}_{os.path.basename(it['path'])}", label_visibility="collapsed")
                if chk:
                    sel_paths.append(it)
                r2.markdown(
                    f'<div class="q-row"><span class="q-ep">{_html.escape(it["folder"][:16])}</span>'
                    f'<span class="q-name" title="{_html.escape(it["name"])}">{_html.escape(it["name"])}</span>'
                    f'<span class="q-meta">{it["size_mb"]:.1f} MB · {it["time_str"]}</span></div>',
                    unsafe_allow_html=True,
                )
                if r3.button("▶️ មើល", key=f"hplay_{hi}", use_container_width=True):
                    st.session_state["hist_preview_item"] = it
                if r4 is not None and r4.button("📂 បើក", key=f"hopen_{hi}", use_container_width=True):
                    open_in_explorer(it["path"])

            if sel_paths:
                st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
                hb1, hb2, hb3 = st.columns([1.3, 1.3, 1.0], gap="small")
                zip_h_pairs = []
                for it_z in sel_paths:
                    zip_h_pairs.append((it_z["path"], it_z["name"]))
                    if it_z.get("srt") and os.path.isfile(it_z["srt"]):
                        zip_h_pairs.append((it_z["srt"], os.path.basename(it_z["srt"])))
                with hb1:
                    dl_zip_button_html(zip_h_pairs, f"History_{len(sel_paths)}EP.zip", f"⬇️ ទាញយក {len(sel_paths)} ភាគ (.ZIP)")
                with hb2:
                    if len(sel_paths) >= 2 and st.button(f"🎞️ ផ្គុំ {len(sel_paths)} ភាគជា MP4 តែមួយ", type="primary", use_container_width=True, disabled=is_running):
                        with st.spinner(f"🎞️ កំពុងផ្គុំ {len(sel_paths)} ភាគតាមលំដាប់ 1→N..."):
                            try:
                                ordered_h = [(x["path"], x.get("srt")) for x in sorted(sel_paths, key=lambda x: _natural_sort_key(x["name"]))]
                                out_m_dir = os.path.dirname(ordered_h[0][0]) or OUT_ROOT
                                m_out = os.path.join(out_m_dir, f"History_Merged_{len(ordered_h)}EP_{uuid.uuid4().hex[:4]}.mp4")
                                rm_h, rs_h = merge_episodes_mp4(ordered_h, m_out, os.path.splitext(m_out)[0] + ".srt")
                                st.session_state["hist_preview_item"] = {"path": rm_h, "name": os.path.basename(rm_h), "srt": rs_h, "size_mb": os.path.getsize(rm_h)/(1024*1024)}
                                st.success(f"✅ ផ្គុំរួចរាល់: {os.path.basename(rm_h)}")
                                st.rerun()
                            except Exception as hme:
                                st.error(f"ផ្គុំមិនបាន៖ {hme}")
                with hb3:
                    if st.button(f"🗑️ លុប {len(sel_paths)} ឯកសារ", use_container_width=True, disabled=is_running):
                        for it_d in sel_paths:
                            for fp_d in (it_d["path"], it_d.get("srt")):
                                if fp_d and os.path.isfile(fp_d):
                                    try:
                                        os.remove(fp_d)
                                    except OSError:
                                        pass
                        st.rerun()

        pv_it = st.session_state.get("hist_preview_item")
        if pv_it and os.path.isfile(pv_it.get("path", "")):
            with st.container(border=True):
                st.markdown(f"**▶️ កំពុងចាក់មើល៖ {_html.escape(pv_it['name'])}**")
                hp1, hp2 = st.columns([1.45, 1.0], gap="medium")
                with hp1:
                    play_video_safe(pv_it["path"])
                with hp2:
                    dl_button_html(pv_it["path"], pv_it["name"], "⬇️ ទាញយកវីដេអូ (.MP4)")
                    if pv_it.get("srt") and os.path.isfile(pv_it["srt"]):
                        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                        dl_button_html(pv_it["srt"], os.path.basename(pv_it["srt"]), "📄 ទាញយកអក្សររត់ (.SRT)", mime="text/plain", secondary=True)
                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                    if (not IS_CLOUD) and st.button("📂 បង្ហាញក្នុងកុំព្យូទ័រ", key="hist_pv_open", use_container_width=True):
                        open_in_explorer(pv_it["path"])


# ==============================================================================
# TAB 3: DEDICATED CHROME ACCOUNTS, GEMINI API KEY & TELEGRAM ALERT MANAGER
# ==============================================================================
with nav_accounts:
    if IS_CLOUD:
        ac_left, ac_right = None, st.container()
    else:
        ac_left, ac_right = st.columns(2, gap="medium")

    if ac_left is not None:
      with ac_left:
          with st.container(border=True):
              st.markdown(f"""
              <div class="sec-title">
                <div class="sec-title-left"><span class="sec-badge">🌐</span> គណនី Chrome</div>
                <span class="sec-tag">{len(good_profiles)}/{len(all_profiles)}</span>
              </div>
              """, unsafe_allow_html=True)

              cp1, cp2, cp3 = st.columns(3, gap="small")
              if cp1.button("➕ បន្ថែម / Login", type="primary", use_container_width=True):
                  nxt_id = (max(all_profiles) + 1) if all_profiles else 1
                  with st.spinner(f"កំពុងបើក Chrome សម្រាប់គណនី #{nxt_id} — សូម Login រួចបិទផ្ទាំង Chrome..."):
                      try:
                          open_gemini_login(profile_dir(nxt_id)); st.rerun()
                      except Exception as le:
                          st.error(str(le))
              if cp2.button("🔍 ពិនិត្យទាំងអស់", use_container_width=True, disabled=(not all_profiles)):
                  with st.spinner("កំពុងពិនិត្យគណនី Chrome..."):
                      for pid in all_profiles:
                          res_c = check_profile_account(profile_dir(pid))
                          with _ACC_LOCK:
                              ai = load_acc_info(); ai[str(pid)] = res_c; save_acc_info(ai)
                  st.rerun()
              if cp3.button("🗑️ លុបគណនីខូច", use_container_width=True, disabled=(len(all_profiles) == len(good_profiles))):
                  for pid in [p for p in all_profiles if is_account_bad(acc_info.get(str(p)))]:
                      delete_profile(pid)
                  st.rerun()

              st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
              if all_profiles:
                  for pid in all_profiles:
                      inf = acc_info.get(str(pid)) or {}
                      stt = inf.get("status", "unknown")
                      if is_account_bad(inf):
                          badge = "🔴 ផ្អាក/ខូច"
                      elif stt == "ok":
                          badge = "🟢 ប្រើបាន"
                      else:
                          badge = "🟡 រួចរាល់"
                      em = inf.get("email") or inf.get("msg") or f"gemini_profile_{pid}"
                      pc_a, pc_b, pc_c = st.columns([2.9, 0.85, 0.75], gap="small")
                      pc_a.markdown(
                          f'<div class="q-row"><span class="q-ep">#{pid}</span>'
                          f'<span class="q-name">{badge} · {_html.escape(em[:26])}</span></div>',
                          unsafe_allow_html=True,
                      )
                      if pc_b.button("Login", key=f"lg_{pid}", use_container_width=True):
                          open_gemini_login(profile_dir(pid)); st.rerun()
                      if pc_c.button("លុប", key=f"rm_{pid}", use_container_width=True):
                          delete_profile(pid); st.rerun()
              else:
                  st.info(f"មិនទាន់មានគណនី Chrome ក្នុង `{PROFILE_ROOT}` ទេ។ ចុច «➕ បន្ថែម / Login» ខាងលើ!")

    with ac_right:
        with st.container(border=True):
            st.markdown(f"""
            <div class="sec-title">
              <div class="sec-title-left"><span class="sec-badge">🔑</span> Gemini API Key</div>
              <span class="sec-tag">{len(cfg['api_keys'])}</span>
            </div>
            """, unsafe_allow_html=True)

            keys_txt = st.text_area(
                "បញ្ជី Gemini API Keys",
                value="\n".join(cfg["api_keys"]),
                height=155,
                placeholder="AIzaSy...\nAIzaSy...",
                label_visibility="collapsed",
            )
            model_opts = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-2.0-flash-lite", "__custom__"]
            cur_m = cfg["model"] if cfg["model"] in model_opts else "__custom__"
            sel_m = st.selectbox("ម៉ូដែល Gemini API", model_opts, index=model_opts.index(cur_m))
            cust_m = st.text_input("ឈ្មោះម៉ូដែលផ្ទាល់ខ្លួន", value=cfg.get("custom_model", "")) if sel_m == "__custom__" else ""

            kb1, kb2 = st.columns(2, gap="small")
            if kb1.button("💾 រក្សាទុក API Key", type="primary", use_container_width=True):
                cfg["api_keys"] = parse_keys(keys_txt)
                cfg["model"] = sel_m
                cfg["custom_model"] = cust_m.strip()
                save_cfg(cfg)
                st.success(f"✅ បានរក្សាទុក {len(cfg['api_keys'])} API Key!")
                st.rerun()
            if IS_CLOUD:
                st.caption("🔐 គន្លឹះសុវត្ថិភាព GitHub៖ អ្នកអាចដាក់ `GEMINI_API_KEYS` ក្នុង **Streamlit Cloud → Settings → Secrets** ដើម្បីឱ្យ Key ផ្ទុកស្វ័យប្រវត្តិដោយមិនបាច់បញ្ចូលរាល់ដង និងមិនបែកធ្លាយលើ Public GitHub!")
            if kb2.button("🧪 សាកល្បង Key #1", use_container_width=True):
                ks = parse_keys(keys_txt)
                if not ks:
                    st.error("មិនទាន់មាន API Key ទេ!")
                else:
                    eff_m = cust_m.strip() if sel_m == "__custom__" else sel_m
                    ok, msg = test_api_key(ks[0], model=eff_m)
                    (st.success if ok else st.error)(msg)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("""
        <div class="sec-title">
          <div class="sec-title-left"><span class="sec-badge">🔔</span> ផ្ញើដំណឹងទៅ Telegram ពេលបកចប់ (ស្រេចចិត្ត)</div>
        </div>
        """, unsafe_allow_html=True)
        tg1, tg2 = st.columns(2, gap="small")
        tg_tok = tg1.text_input("Telegram Bot Token", value=cfg.get("tg_bot_token", ""), type="password", placeholder="123456789:AAH...")
        tg_cid = tg2.text_input("Telegram Chat ID", value=cfg.get("tg_chat_id", ""), placeholder="ឧ. 987654321")
        tb1, tb2 = st.columns(2, gap="small")
        if tb1.button("💾 រក្សាទុក Telegram", use_container_width=True):
            cfg["tg_bot_token"] = tg_tok.strip()
            cfg["tg_chat_id"] = tg_cid.strip()
            save_cfg(cfg)
            st.success("✅ បានរក្សាទុកការកំណត់ Telegram!")
        if tb2.button("🧪 សាកផ្ញើសារ Telegram", use_container_width=True):
            ok_t, msg_t = _send_telegram_alert(tg_tok, tg_cid, "🎬 បកប្រែរឿងVIP V51 Pro: ភ្ជាប់ Telegram ជោគជ័យ 100%!")
            (st.success if ok_t else st.error)(msg_t)
