# -*- coding: utf-8 -*-
"""ফ্রি, লোকাল Lightroom preset sales assistant (কোনো paid AI/API লাগে না)।"""
from __future__ import annotations

import os
import re
import time
import threading
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MAX_INPUT_CHARS = 1000
REACTION_COOLDOWN = 60
ADMIN_WHATSAPP = (os.getenv("ADMIN_WHATSAPP") or "").strip()
_history: dict[int, list[tuple[str, str]]] = {}
_last_reaction: dict[int, float] = {}
_lock = threading.Lock()

_PRICE_RE = re.compile(
    r"দাম|দর(?!কার)|মূল্য|মুল্য|টাকা|প্রাইস|রেট|কত\s*(পড়|লাগ|হবে|করে)|"
    r"price|cost|how much|\brate\b|\bdam\b|\bdaam\b|\btaka\b|\bkoto\b|\bpricing\b|discount|payment",
    re.IGNORECASE,
)


def _wa_link() -> str:
    digits = re.sub(r"\D", "", ADMIN_WHATSAPP)
    if digits.startswith("0"):
        digits = "880" + digits[1:]
    return "https://wa.me/" + digits if digits else ""


def price_redirect_message() -> str:
    link = _wa_link()
    if link:
        return f"দাম ও পেমেন্টের তথ্য জানতে অ্যাডমিনের সঙ্গে WhatsApp-এ যোগাযোগ করুন।\n{link}"
    return "দাম ও পেমেন্টের তথ্য জানতে অনুগ্রহ করে বটের অ্যাডমিনের সঙ্গে যোগাযোগ করুন।"


def is_price_question(text: str) -> bool:
    return bool(_PRICE_RE.search(text or ""))


def _product_info() -> str:
    path = BASE_DIR / "product_info.txt"
    try:
        return "\n".join(
            line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        )
    except OSError:
        return ""


def _product_answer() -> str:
    info = _product_info()
    if not info:
        return "আমাদের Lightroom preset সম্পর্কে বিস্তারিত তথ্য এখনো যোগ করা হয়নি। অনুগ্রহ করে অ্যাডমিনের সঙ্গে যোগাযোগ করুন।"
    # Keep the answer grounded in the seller-provided product facts.
    facts = []
    for line in info.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if not value or any(marker in value.lower() for marker in ("(যেমন", "(মোবাইল", "(সংখ্যা", "(পেমেন্ট", "(সংক্ষেপ", "(থাকলে", "লিখুন")):
            continue
        facts.append(f"{key.strip()}: {value}")
    if not facts:
        return "আমাদের Lightroom preset-এর তথ্য এখনো সম্পূর্ণভাবে যোগ করা হয়নি। কোন তথ্য জানতে চান, অ্যাডমিন নিশ্চিত করে দেবেন।"
    return "আমাদের প্রিসেট সম্পর্কে দেওয়া তথ্য:\n" + "\n".join(facts[:6])


def _reply_for(text: str) -> str:
    q = (text or "").strip().lower()
    if not q:
        return "আপনার প্রশ্নটি লিখে পাঠান।"
    if is_price_question(q):
        return price_redirect_message()
    if any(k in q for k in ("hello", "hi", "হ্যালো", "হাই", "আসসালামু", " সালাম")):
        return "হ্যালো! 👋 Lightroom preset সম্পর্কে কী জানতে চান? প্রিসেটের ধরন, ব্যবহার বা ইনস্টল করার নিয়ম জানতে প্রশ্ন করুন।"
    if any(k in q for k in ("কতগুলো", "কত গুলো", "কয়টা", "কয়টা", "কতটি", "how many", "number of presets")):
        return "প্রিসেটের প্যাকে কতটি ফাইল আছে, সেই নির্দিষ্ট তথ্য product_info.txt-এ দেওয়া নেই। অ্যাডমিনের সঙ্গে যোগাযোগ করে নিশ্চিত হয়ে নিন।"
    if any(k in q for k in ("প্রিসেট কী", "preset ki", "what is a preset", "what are presets", "preset মানে")):
        return ("Lightroom preset হলো আগে থেকে তৈরি করা এডিটিং সেটিংসের সমষ্টি। এটি ছবিতে দ্রুত একটি নির্দিষ্ট রঙ ও টোনের লুক দিতে সাহায্য করে। "
                "ছবিভেদে Exposure ও White Balance সামান্য ঠিক করতে হতে পারে।")
    if any(k in q for k in ("ইনস্টল", "install", "ব্যবহার", "use kor", "কিভাবে লাগাব", "how to use", "apply preset")):
        return ("সাধারণভাবে Lightroom-এ প্রিসেট যোগ করার পর একটি ছবি খুলে Presets অংশ থেকে পছন্দের প্রিসেট বেছে নেওয়া যায়। "
                "তবে আপনার ফাইলের ধরন ও Lightroom সংস্করণ অনুযায়ী ধাপ আলাদা হতে পারে। নির্দিষ্ট নির্দেশনার জন্য অ্যাডমিনের দেওয়া প্যাকের তথ্য দেখুন।")
    if any(k in q for k in ("কী কী", "কি কি", "কোন ধরনের", "ধরন", "প্যাক", "কয়টা", "কয়টা", "কতগুলো", "কত গুলো", "mobile", "desktop", "মোবাইল", "ডেস্কটপ", "ডেলিভারি", "রিফান্ড", "refund", "delivery")):
        return _product_answer()
    if any(k in q for k in ("অর্ডার", "কিনতে", "কিনব", "নিতে চাই", "buy", "order", "purchase")):
        if ADMIN_WHATSAPP:
            return "অর্ডার ও প্যাকের বিস্তারিত জানতে অ্যাডমিনের সঙ্গে WhatsApp-এ যোগাযোগ করুন: " + _wa_link()
        return "অর্ডার করতে বটের অ্যাডমিনের সঙ্গে যোগাযোগ করুন।"
    if any(k in q for k in ("ধন্যবাদ", "thanks", "thank you", "ভালো", "nice", "great")):
        return "আপনাকে স্বাগতম! 😊 Lightroom preset নিয়ে আর কোনো প্রশ্ন থাকলে লিখুন।"
    return ("আমি Lightroom preset বিক্রির সহায়ক বট। প্রিসেট কী, কীভাবে ব্যবহার বা ইনস্টল করবেন, "
            "অথবা প্যাকের তথ্য জানতে প্রশ্ন করুন। নির্দিষ্ট পণ্যের তথ্য না থাকলে অ্যাডমিন নিশ্চিত করবেন।")


def get_ai_reply(chat_id: int, text: str) -> str:
    """Compatibility function retained from the supplied module; uses local rules only."""
    text = (text or "").strip()[:MAX_INPUT_CHARS]
    if not text:
        return ""
    answer = _reply_for(text)
    with _lock:
        history = _history.setdefault(int(chat_id), [])
        history.append((text, answer))
        del history[:-5]
    return answer


async def get_ai_reply_async(chat_id: int, text: str) -> str:
    return get_ai_reply(chat_id, text)


def get_reaction_reply(chat_id: int):
    now = time.monotonic()
    with _lock:
        if now - _last_reaction.get(int(chat_id), 0) < REACTION_COOLDOWN:
            return None
        _last_reaction[int(chat_id)] = now
    return "আপনার ভালোবাসার জন্য ধন্যবাদ ❤️ কোনো প্রিসেট নিয়ে জানতে চাইলে লিখুন, আমি সাহায্য করব।"


def reset_history(chat_id: int) -> None:
    with _lock:
        _history.pop(int(chat_id), None)
