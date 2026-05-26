from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
import random
import re
import json
import mysql.connector
import bcrypt
import requests as http_requests
from pdf import extract_text_from_pdf, extract_text_from_word, clean_text, split_text
import os, tempfile
import math 
from flask import request, jsonify
from werkzeug.utils import secure_filename
from flask import jsonify, request
from datetime import datetime
import threading

app = Flask(__name__)
# ══════════════════════════════════════════════════
#  CORS — السماح بالاتصال من Live Server (5500) وغيره
# ══════════════════════════════════════════════════
CORS(app, resources={
    r"/*": {
        "origins": ["http://127.0.0.1:5500", "http://localhost:5500", 
                    "http://127.0.0.1:5000", "http://localhost:5000",
                    "http://127.0.0.1:*", "http://localhost:*"],
        "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

@app.route("/chat_stream", methods=["POST", "GET"])
def chat_stream():
    """
    True Server-Sent Events endpoint for Ollama-backed replies.
    /chat stays fast and JSON-only; when it returns stream_required=True, the
    frontend should call this route with the same payload and read token chunks.
    """
    body = request.get_json(silent=True) if request.method == "POST" else request.args.to_dict()
    body = body or {}
    user_id = body.get("user_id", "default_user")
    user_input = (body.get("message") or "").strip()
    user_email = body.get("user_email", None)
    conv_id = body.get("conversation_id", None)

    def generate():
        if not user_input:
            yield _sse({"error": "Empty message"}, event="error")
            return

        lang = detect_language(user_input)
        if conv_id:
            user_conv_db[user_id] = conv_id
        resolved_input = resolve_reference(user_input, user_id, lang)
        state = user_state.get(user_id)
        intent = "unknown"
        messages = None
        header = ""
        footer = ""
        temperature = 0.65
        num_predict = 150

        # Summary streaming: prompt is prepared quickly, then LLM tokens are sent as SSE chunks.
        if state in ("waiting_for_summary", "try_again_summary"):
            book = get_book_by_titre(resolved_input if state == "waiting_for_summary" else user_input)
            if book:
                stored_summary = get_book_summary(book["id"])

                if stored_summary:
                    instant_reply = stored_summary.strip()
                    yield _sse({"chunk": instant_reply})

                    add_to_history(user_id, "user", user_input, intent)
                    add_to_history(user_id, "bot", instant_reply)
                    _db_save(user_id, user_email, user_input, instant_reply)

                    yield _sse({
                        "reply": instant_reply,
                        "intent": "text_summary",
                        "state": user_state.get(user_id),
                        "history_length": len(get_history(user_id))
                    }, event="done")
                    return

                messages, header, footer, _ = build_summary_stream(book, lang)
                intent = "text_summary"
                temperature = 0.4
                num_predict = 250
                user_state[user_id] = None

        if messages is None:
            intent, confidence = get_intent_confidence(resolved_input)
            if intent == "text_summary":
                last_book = get_last_bot_book(user_id)
                ref_words = REFERENCE_WORDS.get(lang, [])
                has_ref = any(w in user_input.lower() for w in ref_words)
                if last_book and has_ref:
                    book = get_book_by_titre(last_book)
                    if book:
                        stored_summary = get_book_summary(book["id"])

                        if stored_summary:
                            instant_reply = stored_summary.strip()
                            yield _sse({"chunk": instant_reply})

                            add_to_history(user_id, "user", user_input, intent)
                            add_to_history(user_id, "bot", instant_reply)
                            _db_save(user_id, user_email, user_input, instant_reply)

                            yield _sse({
                                "reply": instant_reply,
                                "intent": intent,
                                "state": user_state.get(user_id),
                                "history_length": len(get_history(user_id))
                            }, event="done")
                            return

                        messages, header, footer, _ = build_summary_stream(book, lang)
                        temperature = 0.4
                        num_predict = 250
                        user_state[user_id] = None

            if messages is None and is_book_question(resolved_input, intent):
                messages = build_rag_messages(resolved_input, lang)
                temperature = 0.3
                num_predict = 150

            if messages is None:
                messages = build_ollama_fallback_messages(resolved_input, lang, user_id)
                temperature = 0.65
                num_predict = 150

        full_reply = ""
        if header:
            full_reply += header
            yield _sse({"chunk": header})

        for token in _ollama_chat(messages, temperature=temperature, num_predict=num_predict):
            full_reply += token
            yield _sse({"chunk": token})

        if footer:
            full_reply += footer
            yield _sse({"chunk": footer})

        full_reply = full_reply.strip()
        if not full_reply:
            full_reply = (
                "لم أتمكن من الرد الآن. اسألني عن الكتب أو خدمات المكتبة."
                if lang == "arabic" else
                "I couldn't respond right now. Ask me about books or library services."
            )
            yield _sse({"chunk": full_reply})

        add_to_history(user_id, "user", user_input, intent)
        add_to_history(user_id, "bot", full_reply)
        _db_save(user_id, user_email, user_input, full_reply)
        yield _sse({
            "reply": full_reply,
            "intent": intent,
            "state": user_state.get(user_id),
            "history_length": len(get_history(user_id))
        }, event="done")

    return Response(stream_with_context(generate()), mimetype="text/event-stream")


# ==============================
# ==============================
# ==============================
# llama3 via Ollama (Local)
# تأكد أن Ollama يعمل: ollama serve
# وأن النموذج محمّل:  ollama pull llama3
# ==============================
OLLAMA_URL   = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"

# الحد الأقصى للنص المرسل (حرف) — تجنباً لتجاوز نافذة السياق
MAX_TEXT_CHARS = 3000

SYSTEM_PROMPT = """أنت مساعد مكتبة جامعة UTMB.
مهامك: مساعدة المستخدمين في البحث عن الكتب، اقتراحها، تلخيصها، ومعلومات المكتبة.
قواعد يجب اتباعها دائماً:
- رد بنفس لغة المستخدم (عربي أو إنجليزي) فقط.
- كن مختصراً: جملة أو جملتان كافيتان للأسئلة العادية.
- لا تكرر كلام المستخدم، ولا تبدأ بـ "بالطبع" أو "رائع".
- إذا لم تعرف الجواب، قل ذلك بصدق.
- لا تخترع معلومات عن كتب غير موجودة في قاعدة البيانات."""


def _ollama_chat(messages: list, temperature: float = 0.7, num_predict: int = 150):
    """
    ترسل messages إلى Ollama وتقرأ الرد عبر streaming لتجنب Timeout.
    stream=True → نقرأ chunk بـ chunk ونجمّع النص كاملاً.
    """
    payload = {
        "model":    OLLAMA_MODEL,
        "messages": messages,
        "stream":   True,          # ← streaming يحل مشكلة Timeout
        "options": {
            "temperature": temperature,
            "num_predict": num_predict,
            "num_ctx":     2048,   # تقليل نافذة السياق → أسرع على الأجهزة الضعيفة
        }
    }
    try:
        resp = http_requests.post(
            OLLAMA_URL,
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=300,           # وقت أطول لأن streaming يبدأ فوراً
            stream=True
        )

        if resp.status_code != 200:
            print(f"[Ollama] ❌ HTTP {resp.status_code}: {resp.text[:300]}")
            return

        # ── قراءة الرد chunk بـ chunk ──
        for line in resp.iter_lines():
            if not line:
                continue
            try:
                chunk = json.loads(line.decode("utf-8"))
                token = chunk.get("message", {}).get("content", "")
                if token:
                    yield token
                if chunk.get("done", False):
                    break
            except Exception:
                continue

        return
        if False:
            print(f"[Ollama] ✅ Response ({len(full_text)} chars)")
        print("[Ollama] ⚠ Empty response")
        return None

    except http_requests.exceptions.ConnectionError:
        print("[Ollama] ❌ Connection refused — شغّل: ollama serve")
        return None
    except http_requests.exceptions.Timeout:
        print("[Ollama] ❌ Timeout > 300s — جرّب نموذجاً أصغر مثل llama3:8b")
        return None
    except Exception as e:
        print(f"[Ollama] ❌ Unexpected: {e}")
        return None

def _ollama_chat_text(messages: list, temperature: float = 0.7, num_predict: int = 150) -> str | None:
    """
    Compatibility wrapper for legacy code paths that still expect a full string.
    New chat replies stream through /chat_stream; this joins generator chunks only
    where the old helpers cannot stream directly.
    """
    full_text = "".join(_ollama_chat(messages, temperature, num_predict)).strip()
    return full_text or None


def ask_mistral(user_message: str, lang: str = "arabic") -> str:
    """
    يرسل رسالة المستخدم إلى llama3 عبر Ollama ويعيد الرد.
    (الاسم ask_mistral محفوظ لتوافق بقية الكود — يُستدعى للتلخيص فقط)
    """
    result = _ollama_chat_text(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_message}
        ],
        temperature=0.5,   # خُفِّضت من 0.7 لردود أكثر دقة وأقل عشوائية
        num_predict=150
    )

    if result:
        # تنظيف مقدمات شائعة غير مرغوبة
        for prefix in ["بالطبع،", "بالطبع!", "بكل سرور،", "رائع،",
                       "Of course,", "Of course!", "Sure,", "Certainly,"]:
            if result.startswith(prefix):
                result = result[len(prefix):].strip()
        return result

    return (
        "⚠️ النموذج غير متاح. تأكد أن Ollama يعمل: ollama serve"
        if lang == "arabic" else
        "⚠️ Model unavailable. Run: ollama serve"
    )

# ==============================
# البيانات (Intents) - نسخة موسّعة
# ==============================

data = {

    # ----- تحيات -----
    "greeting": [
        # عربي
        "مرحبا", "السلام عليكم", "اهلا", "اهلا بك", "صباح الخير", "مساء الخير",
        "هلا", "هلا والله", "هلو", "ايه", "يا هلا", "وعليكم السلام", "صباح النور",
        "مساء النور", "صبح الخير", "اهلين", "مرحبتين", "هاي", "يو", "يا صديقي",
        "كيف حالك", "كيف الحال", "شو أخبارك", "ايش أخبارك", "كيف عامل",
        "كيف الأحوال", "كيف صحتك", "ما أخبارك", "شلونك", "عساك بخير",
        "هلا فيك", "تحية طيبة", "أهلا وسهلا", "يسعد صباحك", "يسعد مساك",
        # إنجليزي
        "hello", "hi", "hey", "good morning", "good afternoon", "good evening",
        "good day", "howdy", "sup", "what's up", "greetings", "hi there",
        "hey there", "yo", "hiya", "morning", "evening", "how are you",
        "how's it going", "how do you do", "nice to meet you", "pleased to meet you",
        "what's new", "long time no see", "how have you been",
    ],

    # ----- اسم البوت / هوية -----
    "name": [
        # عربي
        "ما اسمك", "من انت", "عرف نفسك", "ما هو اسمك", "ايش اسمك",
        "من أنت بالضبط", "عرّف بنفسك", "قل لي من أنت", "ما هويتك",
        "هل أنت ذكاء اصطناعي", "هل أنت روبوت", "هل أنت إنسان",
        "هل أنت بوت", "ما طبيعتك", "من صنعك", "من برمجك", "من طوّرك",
        "ما هو دورك", "ما وظيفتك", "ما مهمتك",
        # إنجليزي
        "what is your name", "who are you", "your name", "tell me about yourself",
        "what are you", "are you a robot", "are you a bot", "are you human",
        "are you an AI", "who made you", "who created you", "who built you",
        "what's your purpose", "what do you do", "introduce yourself",
        "what kind of bot are you", "are you real",
    ],

    # ----- طلب مساعدة -----
    "help": [
        # عربي
        "ساعدني", "اريد مساعدة", "هل يمكنك المساعدة", "محتاج مساعدة",
        "أحتاج مساعدتك", "ممكن تساعدني", "كيف تساعدني", "أين تساعدني",
        "عندي سؤال", "عندي استفسار", "لا أعرف كيف أبدأ", "من أين أبدأ",
        "كيف أستخدمك", "أرشدني", "دلني", "وجهني", "افيدني",
        "محتاج إرشاد", "أريد أن أعرف", "هل يمكنك مساعدتي",
        # إنجليزي
        "can you help me", "i need help", "help me", "i need assistance",
        "please help", "help", "assist me", "i'm lost", "i don't know where to start",
        "how do i use you", "guide me", "i have a question", "i need guidance",
        "what can i do here", "i need support",
    ],

    # ----- وداع -----
    "goodbye": [
        # عربي
        "مع السلامة", "الى اللقاء", "نراك لاحقا", "باي", "وداعا",
        "سلام", "تصبح على خير", "تصبح على نور", "تصبحون على خير",
        "في أمان الله", "في حفظ الله", "انتهيت", "شكراً وداعاً",
        "خليك بخير", "الى لقاء قريب", "أراك لاحقاً", "بالسلامة",
        "ودعك الله", "رح أمشي", "بكرة نتكلم", "لازم أروح",
        # إنجليزي
        "bye", "goodbye", "see you", "see you later", "take care", "farewell",
        "cya", "good night", "gotta go", "i'm leaving", "later", "peace",
        "until next time", "have a good day", "talk to you later", "ttyl",
        "i'm done", "thanks and bye", "signing off",
    ],

    # ----- تأكيد -----
    "confirm": [
        # عربي
        "نعم", "ايوه", "أجل", "صحيح", "طبعاً", "بالتأكيد", "موافق", "تأكيد",
        "تم", "اريد ذلك", "اوكي", "حسنا", "إي", "أكيد", "بكل سرور",
        "ولازم", "بالطبع", "ما شكّ", "ماشي", "تمام", "حسناً جداً",
        "افعل ذلك", "نعم من فضلك", "أريد", "اكمل", "استمر", "تفضل",
        "صح", "صحيح كلامك", "توافقت معك", "عندك حق",
        # إنجليزي
        "yes", "yeah", "ok", "correct", "sure", "of course", "i agree", "confirm",
        "absolutely", "definitely", "certainly", "proceed", "go ahead", "yep",
        "yup", "affirmative", "roger", "aye", "indeed", "please do",
        "that's right", "agreed", "sounds good", "perfect", "great",
    ],

    # ----- رفض / إلغاء -----
    "deny": [
        # عربي
        "لا", "ليس الآن", "خطأ", "إلغاء", "لا أريد", "غير صحيح", "لأ",
        "لا شكراً", "مش الحين", "مو الحين", "اوقف", "ألغي", "لا حاجة",
        "توقف", "لا تكمل", "غلط", "مش صح", "مش ذاك", "لا يهم",
        "اتركني", "ما أبي", "ما أريد", "سأتصل لاحقاً", "اتركها",
        # إنجليزي
        "no", "nope", "not now", "cancel", "wrong", "i don't want",
        "no thanks", "stop", "never mind", "forget it", "skip it",
        "not interested", "negative", "incorrect", "abort", "quit",
        "don't", "pass", "not today", "maybe later",
    ],

    # ----- خدمات -----
    "services": [
        # عربي
        "ماهي الخدمات التي تقدمها", "ماذا يمكنك ان تفعل", "ماهي مميزاتك",
        "ماذا تقدم", "ما هي امكانياتك", "بماذا يمكنك مساعدتي",
        "ماذا تستطيع", "ما قدراتك", "أخبرني عن خدماتك", "ما هي وظائفك",
        "اريد معرفة ما تفعله", "ما الذي تتقنه", "هل يمكنك التلخيص",
        "هل يمكنك البحث", "ماهي إمكانياتك", "ماذا أستفيد منك",
        # إنجليزي
        "what services do you offer", "what can you do", "tell me your services",
        "what are your features", "what are your capabilities", "list your services",
        "what are you capable of", "how can you help me", "what do you offer",
        "show me what you can do", "what functions do you have",
        "what are your skills", "can you summarize", "can you search books",
    ],

    # ----- شكر -----
    "thanks": [
        # عربي
        "شكرا", "شكرا لك", "ممتن لك", "جزاك الله خيرا", "بارك الله فيك",
        "شكراً جزيلاً", "مشكور", "يعطيك العافية", "ربي يوفقك", "تسلم",
        "تسلم ايدك", "الله يعطيك العافية", "الله يسعدك", "ما قصّرت",
        "تشكر", "مليون شكر", "أشكرك كثيراً", "شكراً جداً", "عاشت ايدك",
        "معزوم عليك", "لك الشكر", "أنت رائع", "احسنت", "بارك الله فيك",
        # إنجليزي
        "thank you", "thanks", "i appreciate that", "many thanks", "thank you so much",
        "thanks a lot", "much appreciated", "grateful", "i'm grateful",
        "you're amazing", "well done", "great job", "awesome", "you rock",
        "thx", "ty", "cheers", "kudos", "that was helpful",
    ],

    # ----- البحث عن كتاب -----
    "search_book": [
        # عربي
        "اريد كتاب", "ابحث عن كتاب", "هل لديك كتاب", "اعطني كتاب",
        "هل يوجد كتاب عن", "احتاج كتاب عن", "دور لي على كتاب",
        "فين كتاب", "وين كتاب", "ابحث لي عن", "هل عندك",
        "أريد إيجاد كتاب", "ساعدني في إيجاد كتاب", "هل يتوفر كتاب",
        "أين أجد كتاب", "ابحث لي", "دور عندك", "أريد كتاباً يتعلق بـ",
        "هل تعرف كتاب عن", "أنا أبحث عن", "أحتاج كتاباً في موضوع",
        "فتش عن كتاب", "ما عندك كتاب بخصوص", "ابحث في المكتبة",
        # إنجليزي
        "i want a book", "search for a book", "find a book",
        "do you have a book", "give me a book", "i need a book",
        "looking for a book", "can you find a book", "search a book",
        "look up a book", "find me a book about", "i'm looking for",
        "help me find", "locate a book", "is there a book on",
        "do you carry", "can you search for", "find something to read about",
    ],

    # ----- تلخيص -----
    "text_summary": [
        # عربي
        "اريد تلخيص هذا الكتاب", "ملخص كتاب", "لخص لي هذا الكتاب",
        "اعطني زبدة كتاب", "اختصر لي هذا النص", "لخص هذا", "ملخص",
        "اعطني ملخصاً", "اريد تلخيص نص", "لخص لي هذا",
        "ما هي أهم نقاط الكتاب", "ما زبدة الموضوع", "اختصر لي",
        "ماذا يتحدث الكتاب", "ما الذي يدور حوله", "اشرح لي باختصار",
        "تلخيص سريع", "أعطني الفكرة الرئيسية", "مجمل الكتاب",
        "ما خلاصة الكتاب", "فحوى الكتاب", "ملخص مختصر",
        # إنجليزي
        "summarize this book", "give me a summary of", "summarize the text",
        "can you summarize", "summary please", "make a summary",
        "brief me on", "give me the gist", "tldr", "too long didn't read",
        "what is the book about", "what's the main idea", "give me highlights",
        "condense this", "in a nutshell", "key points of", "sum it up",
        "what are the main takeaways", "overview of", "abstract of",
    ],

    # ----- استعارة كتاب -----
    "loan_book": [
        # عربي
        "اريد استعارة هذا الكتاب", "هل هذا الكتاب متوفر للاستعارة",
        "اعرني هذا الكتاب", "استعارة الكتاب", "حجز كتاب", "استعير كتاب",
        "أريد اخذ الكتاب", "أريد حجز كتاب", "هل يمكنني استعارة",
        "كيف أستعير كتاب", "أريد اقتراض كتاب", "أريد تأجير كتاب",
        "اشتركوني في الكتاب", "ابغا أستعير", "أخذ الكتاب",
        "أريد نسخة من الكتاب", "هل الكتاب متاح", "أحجز الكتاب",
        "أريد التسجيل للكتاب", "كيف آخذ الكتاب",
        # إنجليزي
        "loan a book", "borrow", "i want to borrow a book",
        "can i take this book", "i want to loan", "check out a book",
        "reserve a book", "how do i borrow", "can i borrow",
        "lend me a book", "i'd like to check out", "book reservation",
        "put a hold on", "request a book", "how to get a book",
        "is this book available", "can i have this book",
    ],

    # ----- توصية بكتاب -----
    "recommend_book": [
        # عربي
        "اقترح لي كتاب", "بماذا تنصحني أن أقرأ", "أعطني اقتراحات لكتب",
        "اريد قراءة شيء جديد", "اريد ان تقترح لي كتاب",
        "نصيحة كتاب", "ما الكتاب الذي تنصحني به",
        "ما أفضل كتاب", "اقترح عليّ", "ما الذي يستحق القراءة",
        "أريد شيئاً مميزاً للقراءة", "ما الكتب الجيدة",
        "ما الكتب الرائجة", "ما أكثر الكتب قراءة", "ما الكتاب المناسب لي",
        "دلني على كتاب جيد", "أعطني توصيات", "ابحث لي عن كتاب مناسب",
        "هل هناك كتب جيدة عن", "ما الكتب التي تنصح بها",
        "ما الكتب المناسبة للمبتدئين في",
        # إنجليزي
        "suggest a book", "recommend something to read", "what should i read",
        "give me a good book", "book recommendation", "recommend a book",
        "what's a good book", "best books", "popular books",
        "what books do you recommend", "top books", "suggest something",
        "i want to read something new", "i'm bored what should i read",
        "good reads", "book suggestions", "suggest a novel",
        "what's worth reading", "must read books",
    ],

    # ----- معلومات عن كتاب -----
    "book_info": [
        # عربي
        "اخبرني عن هذا الكتاب", "ما هو موضوع هذا الكتاب", "معلومات عن الكتاب",
        "ما محتوى الكتاب", "ما تفاصيل الكتاب", "ما أبرز ما في الكتاب",
        "هل الكتاب جيد", "ما رأيك في هذا الكتاب", "كيف الكتاب",
        "هل قرأت هذا الكتاب", "ما فحوى الكتاب", "ماذا يضم الكتاب",
        "فصول الكتاب", "مؤلف الكتاب", "من كتب هذا",
        "ما تقييم الكتاب", "هل الكتاب مفيد", "ما الذي سأتعلمه",
        # إنجليزي
        "tell me about this book", "what is this book about", "book details",
        "book information", "describe the book", "book overview",
        "is this book good", "what do you think of this book",
        "who wrote this book", "book author", "book review",
        "what will i learn from this book", "is this book worth reading",
        "chapters of the book", "book rating", "book contents",
    ],

    # ----- ساعات العمل -----
    "library_hours": [
        # عربي
        "ما ساعات العمل", "متى تفتح المكتبة", "متى تغلق المكتبة",
        "هل المكتبة مفتوحة الآن", "أوقات الدوام", "وقت الفتح",
        "وقت الإغلاق", "متى يمكنني الحضور", "هل تعملون الجمعة",
        "هل تعملون في العطل", "أيام الدوام", "جدول الدوام",
        # إنجليزي
        "what are the library hours", "when does the library open",
        "when does the library close", "is the library open now",
        "working hours", "opening hours", "closing time",
        "are you open on weekends", "are you open on holidays",
        "what days are you open", "schedule",
    ],

    # ----- موقع المكتبة -----
    "library_location": [
        # عربي
        "أين المكتبة", "موقع المكتبة", "عنوان المكتبة", "كيف أصل إلى المكتبة",
        "في أي مكان أنتم", "في أي حي", "أين تقعون",
        "ما الموقع الجغرافي", "خريطة المكتبة", "دلني على المكتبة",
        # إنجليزي
        "where is the library", "library location", "library address",
        "how do i get to the library", "where are you located",
        "what's the address", "directions to library", "library map",
        "find the library", "navigate to library",
    ],

    # ----- قواعد وسياسات المكتبة -----
    "library_rules": [
        # عربي
        "ما قواعد المكتبة", "ما سياسة الاستعارة", "كم مدة الاستعارة",
        "ما الغرامة على التأخير", "كم عدد الكتب المسموح باستعارتها",
        "ما قواعد العضوية", "كيف أشترك في المكتبة", "ما شروط الاستعارة",
        "متى يجب إرجاع الكتاب", "ما العقوبة على إتلاف الكتاب",
        "سياسة المكتبة", "أنظمة المكتبة",
        # إنجليزي
        "what are the library rules", "borrowing policy", "loan period",
        "late fee", "how many books can i borrow", "membership rules",
        "how to join the library", "borrowing conditions",
        "when to return the book", "penalty for damaged book",
        "library policy", "library regulations",
    ],

    # ----- عضوية / تسجيل -----
    "membership": [
        # عربي
        "كيف أسجل في المكتبة", "أريد الانضمام للمكتبة", "عضوية المكتبة",
        "كيف أفتح حساباً", "التسجيل في المكتبة", "هل العضوية مجانية",
        "ما تكلفة العضوية", "ما مزايا العضوية", "كيف أجدد عضويتي",
        "أريد حساباً جديداً", "كيف أشتري اشتراكاً",
        # إنجليزي
        "how to register", "i want to join the library", "library membership",
        "how to create an account", "sign up", "is membership free",
        "membership cost", "membership benefits", "renew membership",
        "new account", "subscription", "register",
    ],

    # ----- الكتب الإلكترونية -----
    "ebook": [
        # عربي
        "هل لديكم كتب إلكترونية", "كتاب رقمي", "أريد كتاباً إلكترونياً",
        "هل يمكنني تحميل كتاب", "PDF", "e-book", "إيبوك",
        "كتب PDF", "تحميل كتاب", "قراءة إلكترونية", "مكتبة رقمية",
        "هل تتوفر كتب للتحميل", "هل هناك نسخة رقمية",
        # إنجليزي
        "do you have ebooks", "digital book", "i want an ebook",
        "can i download a book", "pdf book", "electronic book",
        "download a book", "online reading", "digital library",
        "is there a digital version", "e-reader", "epub",
    ],

    # ----- حسابي / استعاراتي -----
    "my_account": [
        # عربي
        "ما الكتب التي استعرتها", "هل عندي كتب مستعارة", "سجل استعاراتي",
        "تاريخ استعاراتي", "كم كتاباً استعرت", "هل أعدت جميع الكتب",
        "حسابي", "ملف تعريفي", "معلومات حسابي", "استعاراتي الحالية",
        "ما الكتب التي علي إرجاعها", "متى موعد إرجاع الكتاب",
        # إنجليزي
        "what books have i borrowed", "my loans", "my borrowing history",
        "how many books did i borrow", "have i returned all books",
        "my account", "my profile", "account information",
        "current loans", "books to return", "return deadline",
    ],

    # ----- إرجاع كتاب -----
    "return_book": [
        # عربي
        "أريد إرجاع كتاب", "كيف أُعيد الكتاب", "إرجاع الكتاب",
        "أريد إعادة كتاب", "كيف أردّ الكتاب", "تسليم الكتاب",
        "أريد تسليم الكتاب", "هل يمكنني إعادة الكتاب",
        # إنجليزي
        "i want to return a book", "how to return a book", "return a book",
        "book return", "give back a book", "hand in a book",
        "can i return a book", "returning a book",
    ],

    # ----- شكوى / مشكلة -----
    "complaint": [
        # عربي
        "عندي مشكلة", "أريد الشكوى", "الموقع لا يعمل", "هناك خطأ",
        "حدث خطأ", "هناك مشكلة", "لا يعمل بشكل صحيح",
        "تعرّضت لمشكلة", "لديّ شكوى", "الكتاب تالف", "الكتاب ناقص",
        "هناك بيانات خاطئة", "معلومات غير صحيحة",
        # إنجليزي
        "i have a problem", "i want to complain", "the site is not working",
        "there's an error", "something went wrong", "it's not working",
        "i have a complaint", "the book is damaged", "the book is incomplete",
        "wrong information", "incorrect data", "report an issue",
    ],

    # ----- كتب حسب فئة -----
    "books_for_category": [
        # عربي
        "كتب للأطفال", "كتب للمبتدئين", "كتب متقدمة", "كتب علمية",
        "كتب دينية", "كتب تاريخية", "كتب روايات", "كتب أدبية",
        "كتب برمجة", "كتب طبية", "كتب نفسية", "كتب تنمية ذاتية",
        "كتب اقتصادية", "كتب فلسفية", "كتب رياضيات", "كتب فيزياء",
        "كتب كيمياء", "كتب لغة عربية", "كتب لغة إنجليزية",
        "كتب للمراهقين", "كتب للشباب", "كتب للكبار",
        # إنجليزي
        "books for children", "books for beginners", "advanced books",
        "science books", "religious books", "history books", "novels",
        "literature books", "programming books", "medical books",
        "psychology books", "self help books", "economics books",
        "philosophy books", "math books", "physics books",
        "books for teenagers", "books for adults",
    ],

    # ----- تجديد استعارة -----
    "renew_loan": [
        # عربي
        "أريد تجديد الاستعارة", "تمديد مدة الاستعارة", "هل يمكنني تمديد",
        "تجديد الكتاب", "إعادة استعارة", "تمديد الكتاب",
        "أريد مزيداً من الوقت", "تمديد فترة القراءة",
        # إنجليزي
        "i want to renew my loan", "extend borrowing period", "can i extend",
        "renew book", "re-borrow", "extend the book",
        "i need more time", "extend reading period", "loan renewal",
    ],

    # ----- تواصل -----
    "contact": [
        # عربي
        "كيف أتواصل معكم", "رقم الهاتف", "البريد الإلكتروني", "طريقة التواصل",
        "هل لديكم واتساب", "هل لديكم صفحة", "كيف أتصل بالمكتبة",
        "تواصل مع الدعم", "خدمة العملاء", "الدعم الفني",
        # إنجليزي
        "how to contact you", "phone number", "email", "how to reach you",
        "do you have whatsapp", "customer service", "technical support",
        "contact library", "support team", "get in touch",
    ],

    # ----- عرض جميع الكتب -----
    "list_books": [
        # عربي
        "اعرض الكتب", "أرني الكتب", "ما الكتب المتوفرة", "ما الكتب الموجودة",
        "اعرض لي جميع الكتب", "قائمة الكتب", "ما هي الكتب المتاحة",
        "أريد رؤية الكتب", "أرني قائمة الكتب", "عرض المجموعة",
        "ما الكتب التي عندكم", "ما الكتب التي تملكونها", "هل يمكنني رؤية الكتب",
        "اعرض قائمة الكتب", "أين قائمة الكتب", "كل الكتب", "جميع الكتب",
        "اريد ان ارى الكتب", "عرض الكتب المتاحة", "اعطني قائمة بالكتب",
        "ماذا عندك من كتب", "ما هو مخزون الكتب", "كم كتاب لديكم",
        "كم عدد الكتب", "عرض فهرس الكتب", "فهرس المكتبة",
        # إنجليزي
        "show all books", "list all books", "what books do you have",
        "show me the books", "available books", "book catalog", "book list",
        "what books are available", "show book collection", "browse books",
        "all books", "view all books", "display books", "list books",
        "what's in your library", "show inventory", "book inventory",
        "how many books do you have", "browse catalog", "library catalog",
    ],

    # ----- الصفحة التالية -----
    "next_page": [
        "التالي", "الصفحة التالية", "المزيد", "أكمل", "اعرض المزيد",
        "التالية", "استمر", "تابع", "ما يليها", "كمل",
        "next", "next page", "more", "show more", "continue",
        "load more", "keep going", "see more", "go on",
    ],

    # ----- الصفحة السابقة -----
    "prev_page": [
        "السابق", "الصفحة السابقة", "ارجع", "رجوع", "السابقة",
        "الصفحة الأولى", "ارجع للأول", "عد للخلف",
        "previous", "prev", "back", "go back", "previous page",
        "first page", "return", "earlier",
    ],
}

# ==============================
# تحويل البيانات وتدريب النموذج
# ==============================

sentences    = []
intents_list = []

for intent, examples in data.items():
    for sentence in examples:
        sentences.append(sentence)
        intents_list.append(intent)

vectorizer = TfidfVectorizer(ngram_range=(1, 2), analyzer='char_wb', min_df=1)
X = vectorizer.fit_transform(sentences)

model = LinearSVC(C=1.0, max_iter=5000)
model.fit(X, intents_list)

# ==============================
# الردود حسب اللغة
# ==============================

responses = {
    "greeting": {
        "arabic": [
            "مرحباً! كيف يمكنني مساعدتك اليوم؟ 😊",
            "أهلاً وسهلاً! أنا مساعد المكتبة الذكي، كيف أخدمك؟",
            "وعليكم السلام ورحمة الله! بماذا يمكنني خدمتك؟",
            "هلا والله! يسعدني مساعدتك 📚",
            "أهلاً بك في مكتبتنا الذكية! كيف أساعدك؟",
            "صباح الخير! أنا هنا لمساعدتك في كل ما يتعلق بالكتب 📖",
            "مساء النور! سعيد بتواصلك، ما الذي تحتاجه؟",
        ],
        "english": [
            "Hello! How can I help you today? 😊",
            "Hi there! I'm your smart library assistant. What can I do for you?",
            "Hey! Nice to see you! How may I assist you?",
            "Welcome! I'm here to help you with anything library-related 📚",
            "Good day! What are you looking for?",
            "Greetings! Feel free to ask me anything about books 📖",
        ]
    },
    "name": {
        "arabic": [
            "أنا مساعدك الذكي للمكتبة 📚، يمكنني مساعدتك في البحث عن الكتب واستعارتها وتلخيصها.",
            "يمكنك مناداتي مساعد المكتبة! أنا هنا لخدمتك.",
            "أنا بوت المكتبة الذكي، برمجت خصيصاً لمساعدتك في إيجاد الكتب وإدارتها.",
            "اسمي مساعد المكتبة 🤖 — ذكاء اصطناعي في خدمة القراء!",
        ],
        "english": [
            "I am your smart library assistant 📚! I can help you search, borrow, and summarize books.",
            "You can call me Library Bot — here to serve you!",
            "I'm an AI-powered library assistant, built to help readers find the perfect book.",
            "My name is Library Assistant 🤖 — at your service!",
        ]
    },
    "help": {
        "arabic": [
            "كيف يمكنني مساعدتك؟ أستطيع:\n🔍 البحث عن كتب\n📝 تلخيص نصوص\n💡 اقتراح كتب\n📖 استعارة كتب\n🕐 أوقات الدوام\n📍 موقع المكتبة\n\nاكتب ما تريد وسأساعدك! 😊",
            "أنا هنا لمساعدتك! أخبرني ما الذي تبحث عنه.",
            "بكل سرور! يمكنني مساعدتك في البحث عن الكتب وتلخيصها والاستعارة وأكثر. ما حاجتك؟",
        ],
        "english": [
            "How can I help you? I can:\n🔍 Search for books\n📝 Summarize texts\n💡 Recommend books\n📖 Help you borrow\n🕐 Library hours\n📍 Library location\n\nJust tell me what you need! 😊",
            "I'm here for you! Tell me what you're looking for.",
            "Happy to help! I can assist with book search, summaries, borrowing, and more. What do you need?",
        ]
    },
    "goodbye": {
        "arabic": [
            "مع السلامة! أتمنى لك يوماً مليئاً بالمعرفة 👋📚",
            "إلى اللقاء! لا تنسَ أن القراءة نور 🌟",
            "في أمان الله! أراك قريباً في مكتبتنا 😊",
            "تصبح على خير! يسعدني خدمتك في أي وقت 👋",
            "وداعاً! المكتبة دائماً في خدمتك 📖",
        ],
        "english": [
            "Goodbye! Have a wonderful and knowledge-filled day! 👋📚",
            "See you later! Remember — reading is a superpower 🌟",
            "Take care! Come visit the library again soon 😊",
            "Farewell! I'm always here whenever you need me 👋",
            "Bye! Happy reading! 📖",
        ]
    },
    "services": {
        "arabic": [
            "📚 خدماتي تشمل:\n🔍 البحث عن الكتب\n📝 تلخيص النصوص\n💡 اقتراح كتب مناسبة\n📖 استعارة الكتب\nℹ️ معلومات عن الكتب\n🔄 تجديد الاستعارة\n📥 إرجاع الكتب\n🕐 ساعات العمل\n📍 موقع المكتبة\n📋 قواعد المكتبة\n\nاختر ما يناسبك وسأكون معك!",
        ],
        "english": [
            "📚 My services include:\n🔍 Book Search\n📝 Text Summarization\n💡 Book Recommendations\n📖 Book Borrowing\nℹ️ Book Information\n🔄 Loan Renewal\n📥 Book Returns\n🕐 Library Hours\n📍 Library Location\n📋 Library Rules\n\nChoose what you need and I'll be right there!",
        ]
    },
    "thanks": {
        "arabic": [
            "على الرحب والسعة! يسعدني دائماً مساعدتك 😊",
            "لا شكر على واجب! أنا هنا من أجلك 🌟",
            "مرحباً بك في أي وقت! هل هناك شيء آخر؟",
            "يعطيك العافية! سعيد لأنني أفدتك 📚",
            "الشكر لك على ثقتك بنا! هل تحتاج شيئاً آخر؟",
        ],
        "english": [
            "You're very welcome! Always happy to help 😊",
            "No problem at all! I'm here for you 🌟",
            "Anytime! Is there anything else you need?",
            "Glad I could help! 📚",
            "My pleasure! Don't hesitate to ask if you need more help.",
        ]
    },
    "search_book": {
        "arabic": [
            "🔍 ما اسم الكتاب الذي تبحث عنه؟",
            "أخبرني باسم الكتاب أو موضوعه وسأبحث عنه لك فوراً!",
            "بكل سرور! ما الكتاب الذي تودّ إيجاده؟",
            "🔍 اذكر اسم الكتاب أو المؤلف وسأجده لك.",
        ],
        "english": [
            "🔍 What book are you looking for?",
            "Tell me the book name or topic and I'll search right away!",
            "Sure! What book would you like to find?",
            "🔍 Mention the book name or author and I'll locate it for you.",
        ]
    },
    "loan_book": {
        "arabic": [
            "📖 ما اسم الكتاب الذي ترغب في استعارته؟",
            "حسناً! أخبرني باسم الكتاب لأتحقق من توفره وأسجل طلبك.",
            "يسعدني مساعدتك! ما الكتاب الذي تريد استعارته؟",
            "📋 اذكر اسم الكتاب وسأتحقق من إمكانية استعارته.",
        ],
        "english": [
            "📖 What book would you like to borrow?",
            "Great! Tell me the book name and I'll check availability.",
            "Happy to help! Which book would you like to check out?",
            "📋 Mention the book name and I'll handle the loan request.",
        ]
    },
    "deny": {
        "arabic": [
            "حسناً، تم الإلغاء. هل هناك شيء آخر يمكنني مساعدتك به؟ 😊",
            "فهمت! لا مشكلة. هل تحتاج شيئاً آخر؟",
            "حسناً! لا تتردد في العودة إذا احتجت أي مساعدة.",
            "تمام! متى ما احتجتني أنا هنا 😊",
        ],
        "english": [
            "Alright, cancelled. Anything else I can help with? 😊",
            "Understood! No problem. Do you need anything else?",
            "OK! Feel free to come back whenever you need help.",
            "Sure! I'm here whenever you need me 😊",
        ]
    },
    "confirm": {
        "arabic": [
            "ممتاز! كيف يمكنني مساعدتك؟ 😊",
            "رائع! ما الذي تريد فعله؟",
            "تم! سأكون معك خطوة بخطوة.",
            "حسناً! تفضّل، أنا أسمعك.",
        ],
        "english": [
            "Great! How can I help you? 😊",
            "Wonderful! What would you like to do?",
            "Done! I'll be with you every step of the way.",
            "Alright! Go ahead, I'm listening.",
        ]
    },
    "book_info": {
        "arabic": [
            "ℹ️ أخبرني باسم الكتاب وسأعطيك معلومات عنه 📚",
            "بكل سرور! ما اسم الكتاب الذي تريد معلومات عنه؟",
            "سأساعدك في الحصول على تفاصيل الكتاب. ما اسمه؟",
        ],
        "english": [
            "ℹ️ Tell me the book name and I'll give you information about it 📚",
            "Sure! Which book would you like to know about?",
            "I'll help you with book details. What's the book name?",
        ]
    },
    "library_hours": {
        "arabic": [
            "🕐 أوقات عمل المكتبة:\nالأحد - الخميس: 8:00 ص – 8:00 م\nالجمعة: مغلق\nالسبت: 9:00 ص – 5:00 م",
            "⏰ المكتبة مفتوحة من الأحد إلى الخميس من 8 صباحاً حتى 8 مساءً، والسبت من 9 إلى 5.",
        ],
        "english": [
            "🕐 Library Hours:\nSun – Thu: 8:00 AM – 8:00 PM\nFriday: Closed\nSaturday: 9:00 AM – 5:00 PM",
            "⏰ We're open Sunday to Thursday from 8 AM to 8 PM, and Saturday from 9 AM to 5 PM.",
        ]
    },
    "library_location": {
        "arabic": [
            "📍 تقع المكتبة في المبنى الرئيسي، الطابق الأول. يمكنك العثور علينا على الخريطة بالبحث عن اسم مؤسستك.",
            "🗺️ المكتبة موجودة في المبنى الرئيسي. للمساعدة في التوجيه، تواصل معنا مباشرة.",
        ],
        "english": [
            "📍 The library is located in the main building, first floor.",
            "🗺️ We're in the main building. For detailed directions, feel free to contact us directly.",
        ]
    },
    "library_rules": {
        "arabic": [
            "📋 سياسة الاستعارة:\n• مدة الاستعارة: 14 يوماً\n• الحد الأقصى: 3 كتب في آنٍ واحد\n• الغرامة: تُفرض على التأخير\n• التجديد: مسموح مرة واحدة",
            "📖 قواعد المكتبة:\n✅ يُسمح بالاستعارة لمدة أسبوعين\n✅ يمكن تجديد الاستعارة مرة واحدة\n❌ لا يُسمح بالاستعارة عند وجود غرامات مستحقة",
        ],
        "english": [
            "📋 Borrowing Policy:\n• Loan period: 14 days\n• Maximum: 3 books at a time\n• Late fees apply\n• Renewal: allowed once",
            "📖 Library Rules:\n✅ Books can be borrowed for 2 weeks\n✅ One renewal allowed\n❌ Borrowing suspended if fees are unpaid",
        ]
    },
    "membership": {
        "arabic": [
            "🎫 للانضمام إلى المكتبة، أنشئ حساباً من خلال زر التسجيل في الصفحة الرئيسية. العضوية مجانية!",
            "✨ يمكنك التسجيل بسهولة! اضغط على 'إنشاء حساب' وأدخل بياناتك. العضوية مجانية ومتاحة للجميع.",
        ],
        "english": [
            "🎫 To join the library, create an account using the sign-up button on the main page. Membership is free!",
            "✨ Registration is easy! Click 'Create Account', enter your details, and you're set. Membership is free for everyone.",
        ]
    },
    "ebook": {
        "arabic": [
            "📱 نعم! لدينا مجموعة من الكتب الإلكترونية. ابحث عن الكتاب الذي تريده وستجد خيار التحميل إن توفّر.",
            "💻 الكتب الرقمية متوفرة لبعض العناوين. ابحث عن الكتاب وتحقق من توفر النسخة الإلكترونية.",
        ],
        "english": [
            "📱 Yes! We have a collection of eBooks. Search for the book you want and you'll find a download option if available.",
            "💻 Digital books are available for some titres. Search for the book and check for the eBook option.",
        ]
    },
    "my_account": {
        "arabic": [
            "👤 يمكنك الاطلاع على سجل استعاراتك من خلال صفحة حسابك الشخصي في الموقع.",
            "📋 لمعرفة الكتب المستعارة ومواعيد الإرجاع، ادخل إلى حسابك الشخصي.",
        ],
        "english": [
            "👤 You can view your borrowing history from your personal account page on the website.",
            "📋 To check borrowed books and return dates, log in to your personal account.",
        ]
    },
    "return_book": {
        "arabic": [
            "📥 لإرجاع كتاب، يمكنك تسليمه في مكتب الاستقبال بالمكتبة خلال أوقات الدوام.",
            "🔄 لإعادة كتاب، أحضره إلى مكتب المكتبة. إذا كنت تريد تمديد الاستعارة، أخبرني باسم الكتاب.",
        ],
        "english": [
            "📥 To return a book, drop it off at the library reception desk during working hours.",
            "🔄 Bring the book to the library desk. If you'd like to extend instead, let me know the book name.",
        ]
    },
    "complaint": {
        "arabic": [
            "😔 أعتذر عن الإزعاج! يُرجى وصف المشكلة بالتفصيل وسأوجهك للجهة المختصة أو سأحاول حلّها معك.",
            "🙏 نأسف لسماع ذلك! يمكنك التواصل مع فريق الدعم أو وصف المشكلة هنا وسأحاول المساعدة.",
        ],
        "english": [
            "😔 I'm sorry to hear that! Please describe the issue in detail and I'll guide you or try to resolve it.",
            "🙏 We apologize! You can contact our support team or describe the problem here and I'll do my best to help.",
        ]
    },
    "books_for_category": {
        "arabic": [
            "📚 ممتاز! ما التخصص أو الموضوع الذي يهمّك؟ وسأقترح لك أفضل الكتب المتوفرة.",
            "🎯 جيد! أخبرني بالمجال أو الفئة العمرية وسأجد لك الكتب المناسبة.",
        ],
        "english": [
            "📚 Great! What field or topic interests you? I'll suggest the best available books.",
            "🎯 Tell me the subject or age group and I'll find suitable books for you.",
        ]
    },
    "renew_loan": {
        "arabic": [
            "🔄 لتجديد الاستعارة، أخبرني باسم الكتاب وسأتحقق من إمكانية التمديد.",
            "📅 يمكن تجديد الاستعارة مرة واحدة. ما اسم الكتاب الذي تريد تجديده؟",
        ],
        "english": [
            "🔄 To renew your loan, tell me the book name and I'll check if an extension is possible.",
            "📅 Renewals are allowed once. What's the name of the book you'd like to renew?",
        ]
    },
    "contact": {
        "arabic": [
            "📞 للتواصل مع المكتبة:\n📧 البريد الإلكتروني: library@example.com\n📱 الهاتف: 0500000000\nأو تواصل معنا مباشرة من خلال هذا البوت!",
            "🤝 يمكنك التواصل مع فريق الدعم عبر البريد الإلكتروني أو الهاتف المذكورَين في صفحة 'اتصل بنا'.",
        ],
        "english": [
            "📞 Contact the library:\n📧 Email: library@example.com\n📱 Phone: 0500000000\nOr reach us directly through this bot!",
            "🤝 You can contact our support team via the email or phone listed on the 'Contact Us' page.",
        ]
    },
    "recommend_book": {
        "arabic": [
            "📚 ما هو المجال أو التخصص الذي تهتم به؟\n(مثال: تاريخ، علوم، روايات، برمجة، تنمية ذاتية...)",
            "💡 بكل سرور! أخبرني بنوع الكتب التي تحب قراءتها وسأختار لك أفضلها.",
            "🎯 ما الموضوع الذي تودّ التعمق فيه؟ وسأقترح لك ما يناسبك.",
        ],
        "english": [
            "📚 What field or topic are you interested in?\n(e.g. history, science, novels, programming, self-help...)",
            "💡 Sure! Tell me what kind of books you enjoy and I'll pick the best for you.",
            "🎯 What subject would you like to explore? I'll suggest something fitting.",
        ]
    },
    "list_books": {
        "arabic": [
            "📚 هل تريد عرض جميع الكتب أم كتب تصنيف معين؟\nاكتب اسم التصنيف أو اكتب 'الكل' لعرض جميع الكتب.",
            "🗂️ يمكنني عرض قائمة الكتب! هل تريد:\n• كتب تصنيف معين (اكتب اسمه)\n• أم جميع الكتب (اكتب 'الكل')",
        ],
        "english": [
            "📚 Would you like to see all books or books from a specific category?\nType a category name or type 'all' to see all books.",
            "🗂️ I can show you the book list! Do you want:\n• Books from a specific category (type its name)\n• Or all books (type 'all')",
        ]
    },
}

# ==============================
# ذاكرة المحادثة (Context Memory)
# ==============================

user_memory  = {}
user_state   = {}
user_conv_db = {}
MAX_HISTORY  = 20

def extract_key_sentences(text, num_sentences=5):
    """
    استخراج أهم الجمل من النص بناءً على:
    - تكرار الكلمات المهمة
    - موقع الجملة (الأولى والأخيرة أهم)
    - الكلمات المفتاحية
    """
    if not text or len(text) < 100:
        return text
    
    # تقسيم النص إلى جمل
    sentences = re.split(r'[.!?؟\n]+', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
    
    if len(sentences) <= num_sentences:
        return text
    
    # استخراج الكلمات المهمة (استبعاد كلمات شائعة)
    common_words = {'و', 'في', 'من', 'إلى', 'على', 'عن', 'مع', 'هذا', 'ذلك', 'هذه', 
                    'ذلك', 'ثم', 'كان', 'يكون', 'هو', 'هي', 'هم', 'التي', 'الذي',
                    'the', 'and', 'of', 'to', 'in', 'for', 'with', 'on', 'at', 'by',
                    'is', 'are', 'was', 'were', 'be', 'been', 'being'}
    
    # حساب وزن الكلمات
    word_freq = {}
    for sentence in sentences:
        words = re.findall(r'\w{3,}', sentence.lower())
        for word in words:
            if word not in common_words and len(word) > 2:
                word_freq[word] = word_freq.get(word, 0) + 1
    
    # تقييم الجمل
    sentence_scores = []
    for i, sentence in enumerate(sentences):
        words = re.findall(r'\w{3,}', sentence.lower())
        score = sum(word_freq.get(word, 0) for word in words)
        
        # إعطاء وزن أكبر للجمل الأولى والأخيرة
        if i == 0 or i == len(sentences) - 1:
            score *= 1.5
        
        # إعطاء وزن للجمل التي تحتوي على كلمات مفتاحية
        keywords = ['مهم', 'أساسي', 'خلاصة', 'ملخص', 'ختام', 'مقدمة', 'نتيجة', 'استنتاج',
                    'important', 'key', 'main', 'conclusion', 'summary', 'result', 'finally']
        for kw in keywords:
            if kw in sentence.lower():
                score *= 1.3
                break
        
        sentence_scores.append((score, i, sentence))
    
    # اختيار أفضل الجمل
    top_sentences = sorted(sentence_scores, key=lambda x: x[0], reverse=True)[:num_sentences]
    top_sentences = sorted(top_sentences, key=lambda x: x[1])  # ترتيب حسب الموقع الأصلي
    
    return '. '.join([s[2] + '.' for s in top_sentences])


def generate_summary_from_chunks(chunks, lang="arabic", max_length=800):
    """
    توليد ملخص من أجزاء الكتاب باستخدام خوارزميات معالجة النصوص
    """
    if not chunks:
        return None
    
    if lang == "arabic":
        summary_parts = []
        total_length = 0
        
        for i, chunk in enumerate(chunks[:10]):  # نأخذ أول 10 أجزاء
            chunk_text = chunk['chunk_text'] if isinstance(chunk, dict) else chunk
            
            # استخراج أهم الجمل من كل جزء
            key_sentences = extract_key_sentences(chunk_text, num_sentences=3)
            
            # إضافة عنوان لكل جزء (اختياري)
            if i == 0:
                prefix = "**المقدمة:** "
            elif i == len(chunks[:10]) - 1:
                prefix = "**الخاتمة:** "
            else:
                prefix = f"**الجزء {i+1}:** "
            
            summary_part = prefix + key_sentences
            total_length += len(summary_part)
            
            if total_length > max_length:
                # إذا تجاوزنا الحد الأقصى، نضيف "..." ونوقف
                summary_parts.append(summary_part[:max_length - total_length + len(summary_part)] + "...")
                break
            
            summary_parts.append(summary_part)
        
        if not summary_parts:
            return None
        
        # تجميع الملخص النهائي
        final_summary = "\n\n".join(summary_parts)
        
    else:
        # English version
        summary_parts = []
        total_length = 0
        
        for i, chunk in enumerate(chunks[:10]):
            chunk_text = chunk['chunk_text'] if isinstance(chunk, dict) else chunk
            key_sentences = extract_key_sentences(chunk_text, num_sentences=3)
            
            if i == 0:
                prefix = "**Introduction:** "
            elif i == len(chunks[:10]) - 1:
                prefix = "**Conclusion:** "
            else:
                prefix = f"**Part {i+1}:** "
            
            summary_part = prefix + key_sentences
            total_length += len(summary_part)
            
            if total_length > max_length:
                summary_parts.append(summary_part[:max_length - total_length + len(summary_part)] + "...")
                break
            
            summary_parts.append(summary_part)
        
        if not summary_parts:
            return None
        
        final_summary = "\n\n".join(summary_parts)
    
    return final_summary


def summarize_with_mistral(book_titre: str, full_text: str, total_chunks: int, lang: str = "arabic") -> str:
    """
    يرسل نص الكتاب المجلوب من قاعدة البيانات إلى llama3 عبر Ollama للتلخيص.
    (الاسم summarize_with_mistral محفوظ لتوافق بقية الكود)
    """
    # تقليص النص تجنباً لتجاوز نافذة السياق
    text_to_send = full_text[:MAX_TEXT_CHARS]
    if len(full_text) > MAX_TEXT_CHARS:
        text_to_send += "\n[النص مقتطع]"

    if lang == "arabic":
        system_msg  = "أنت خبير في تلخيص الكتب. قدّم ملخصاً منظّماً وشاملاً باللغة العربية الفصيحة."
        instruction = (
            f"لخّص النص التالي من كتاب بعنوان «{book_titre}» "
            f"في نقاط واضحة لا تتجاوز 250 كلمة:\n\n{text_to_send}"
        )
    else:
        system_msg  = "You are an expert book summarizer. Provide a clear, organized summary."
        instruction = (
            f"Summarize the following text from \"{book_titre}\" "
            f"in clear bullet points under 250 words:\n\n{text_to_send}"
        )

    print(f"[Ollama Summary] ▶ model={OLLAMA_MODEL}, chars={len(text_to_send)}")

    ai_summary = _ollama_chat_text(
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user",   "content": instruction}
        ],
        temperature=0.4,
        num_predict=250
    )

    if not ai_summary:
        return None

    # تنسيق الرد النهائي
    if lang == "arabic":
        reply  = f"📖 **ملخص كتاب: {book_titre}**\n"
        reply += "─" * 40 + "\n\n"
        reply += ai_summary
        reply += "\n\n" + "─" * 40 + "\n"
        reply += f"📊 {total_chunks} جزء من قاعدة البيانات  •  🤖 {OLLAMA_MODEL}\n"
        reply += "💡 هل تريد استعارة الكتاب أو معرفة المزيد؟"
    else:
        reply  = f"📖 **Book Summary: {book_titre}**\n"
        reply += "─" * 40 + "\n\n"
        reply += ai_summary
        reply += "\n\n" + "─" * 40 + "\n"
        reply += f"📊 {total_chunks} parts from DB  •  🤖 {OLLAMA_MODEL}\n"
        reply += "💡 Would you like to borrow this book?"
    return reply



def generate_and_store_summary(book_id, titre, full_text, chunks_count, lang="arabic"):
    """
    توليد ملخص مسبق وتخزينه داخل قاعدة البيانات.
    يتم تلخيص أول 3000 حرف فقط لتقليل الضغط على النموذج.
    """
    try:
        summary_source = (full_text or "")[:3000]

        generated_summary = summarize_with_mistral(
            titre,
            summary_source,
            chunks_count,
            lang
        )

        if generated_summary:
            conn = get_db_connection()
            with conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE book SET summary = %s WHERE id = %s",
                        (generated_summary, book_id)
                    )
                conn.commit()

        return generated_summary

    except Exception as e:
        print(f"[Summary Background Error] {e}")
        return None


def get_book_summary(book_id):
    """
    جلب الملخص المخزن مسبقاً من قاعدة البيانات.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT summary FROM book WHERE id = %s LIMIT 1",
            (book_id,)
        )

        result = cursor.fetchone()
        cursor.close()

        if result and result.get("summary"):
            return result["summary"]

        return None

    except Exception as e:
        print(f"Error in get_book_summary: {e}")
        return None
    finally:
        if conn and conn.is_connected():
            conn.close()


def summarize_book_smart(book_id, book_titre, lang="arabic"):
    """
    يجلب النص الكامل من جدول chunks في قاعدة البيانات
    ويرسله مباشرةً لـ llama3 عبر Ollama للتلخيص.
    """
    chunks = get_book_chunks(book_id, limit=5)

    if not chunks:
        return None

    total_chunks = len(chunks)

    full_text = "\n\n".join(
        chunk["chunk_text"] if isinstance(chunk, dict) else str(chunk)
        for chunk in chunks
    )

    # Mistral هو الوحيد الذي يلخص — لا fallback كلاسيكي
    return summarize_with_mistral(book_titre, full_text, total_chunks, lang)


def summarize_book_from_chunks(book_id, book_titre, lang="arabic"):
    """
    نقطة دخول موحّدة للتلخيص — تستدعي summarize_book_smart مباشرةً.
    """
    return summarize_book_smart(book_id, book_titre, lang)


# ── الدالة القديمة محفوظة كـ fallback داخلي فقط (لا تُستدعى مباشرة) ──
def _summarize_book_from_chunks_legacy(book_id, book_titre, lang="arabic"):
    """
    يلخص كتاباً باستخدام الأجزاء المخزنة في قاعدة البيانات (بدون AI خارجي)
    """
    chunks = get_book_chunks(book_id, limit=15)

    if not chunks:
        return None
    
    # استخدام التلخيص الذكي المدمج
    smart_summary = summarize_book_smart(book_id, book_titre, lang)
    
    if smart_summary:
        return smart_summary
    
    # خطة بديلة: تلخيص بسيط إذا فشل التلخيص الذكي
    full_text = ". ".join([chunk['chunk_text'] for chunk in chunks[:8]])
    
    if lang == "arabic":
        # أخذ أول 500 حرف كملخص بسيط
        if len(full_text) > 500:
            simple_summary = full_text[:500] + "..."
        else:
            simple_summary = full_text
        
        reply = f"📖 **ملخص كتاب: {book_titre}**\n\n"
        reply += "─" * 40 + "\n\n"
        reply += simple_summary
        reply += "\n\n─" * 40 + "\n"
        reply += "📝 هذا ملخص مبني على الأجزاء المتوفرة.\n"
        
    else:
        if len(full_text) > 500:
            simple_summary = full_text[:500] + "..."
        else:
            simple_summary = full_text
        
        reply = f"📖 **Book Summary: {book_titre}**\n\n"
        reply += "─" * 40 + "\n\n"
        reply += simple_summary
        reply += "\n\n─" * 40 + "\n"
        reply += "📝 This summary is based on available parts.\n"
    
    return reply

def split_text_into_chunks(text, chunk_size=500):
    """
    تقسيم النص الطويل إلى أجزاء صغيرة
    """
    chunks = []
    sentences = re.split(r'(?<=[.!?؟])\s+', text)
    
    current_chunk = ""
    for sentence in sentences:
        if len(current_chunk) + len(sentence) < chunk_size:
            current_chunk += sentence + " "
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = sentence + " "
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks

def get_book_chunks(book_id, limit=15):
    """
    يجلب أجزاء (chunks) من كتاب معين من قاعدة البيانات
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # تحقق من وجود جدول chunks
        cursor.execute("SHOW TABLES LIKE 'chunks'")
        if not cursor.fetchone():
            cursor.close()
            return []
        
        cursor.execute("""
            SELECT content as chunk_text,id as  chunk_index 
            FROM chunks 
            WHERE document_id = %s 
            ORDER BY id
            LIMIT %s
        """, (book_id, limit))
        
        chunks = cursor.fetchall()
        cursor.close()
        return chunks
    except Exception as e:
        print(f"Error in get_book_chunks: {e}")
        return []
    finally:
        if conn and conn.is_connected():
            conn.close()


def get_book_by_titre(book_titre):
    """
    يبحث عن كتاب باستخدام العنوان ويعيد معلوماته الكاملة
    """
    conn = None
    try:
        book_titre = normalize_text(book_titre)
        if not book_titre:
            return None
            
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT id, titre, category 
            FROM book 
            WHERE titre LIKE %s 
            LIMIT 1
        """, ("%" + book_titre + "%",))
        
        book = cursor.fetchone()
        cursor.close()
        return book
    except Exception as e:
        print(f"Error in get_book_by_titre: {e}")
        return None
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/process_book_text", methods=["POST"])
def process_book_text():
    """
    API لمعالجة نص كتاب وتقسيمه إلى chunks وتخزينه في قاعدة البيانات
    يتوقع JSON: { "book_id": 1, "book_text": "نص الكتاب الطويل..." }
    """
    body = request.json
    book_id = body.get("book_id")
    book_text = body.get("book_text", "")
    
    if not book_id or not book_text:
        return jsonify({"success": False, "error": "book_id and book_text are required"})
    
    # تقسيم النص إلى أجزاء
    chunks = split_text_into_chunks(book_text, chunk_size=500)
    
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # حذف الأجزاء القديمة
        cursor.execute("DELETE FROM chunks WHERE document_id = %s", (book_id,))
        
        # إضافة الأجزاء الجديدة
        for idx, chunk in enumerate(chunks):
            cursor.execute(
                "INSERT INTO chunks (document_id, content) VALUES (%s, %s)",
                (book_id, chunk)
            )
        
        conn.commit()
        cursor.close()
        
        return jsonify({
            "success": True, 
            "message": f"تم تقسيم الكتاب إلى {len(chunks)} جزء",
            "chunks_count": len(chunks)
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()

def get_history(user_id):
    return user_memory.get(user_id, [])

def add_to_history(user_id, role, content, intent=None):
    if user_id not in user_memory:
        user_memory[user_id] = []
    user_memory[user_id].append({"role": role, "content": content, "intent": intent})
    if len(user_memory[user_id]) > MAX_HISTORY:
        user_memory[user_id] = user_memory[user_id][-MAX_HISTORY:]

def clear_history(user_id):
    user_memory[user_id] = []
    user_state[user_id]  = None

def get_last_bot_book(user_id):
    for msg in reversed(get_history(user_id)):
        if msg["role"] == "bot" and "📖" in msg["content"]:
            for line in msg["content"].split("\n"):
                if "📖" in line:
                    return line.replace("📖", "").strip()
    return None

def get_last_user_intent(user_id):
    for msg in reversed(get_history(user_id)):
        if msg["role"] == "user" and msg.get("intent"):
            return msg["intent"]
    return None

# ==============================
# كلمات الإشارة المرجعية
# ==============================


REFERENCE_WORDS = {
    # كلمات الإشارة العربية - مطابقة كلمة كاملة
    "arabic": [
        "هذا", "ذلك", "نفسه", "الكتاب المذكور", "هو", "منه", "عنه",
        "ذكرته", "نفس الكتاب", "المذكور", "السابق"
    ],
    # أنماط الإشارة الإنجليزية - مطابقة دقيقة بحدود الكلمة
    "english": [
        r"\bit\b", r"\bthis\b", r"\bthat\b", r"\bsame book\b",
        r"\bthe book\b", r"\bmentioned\b", r"\bthat one\b",
        r"\bthe above\b", r"\bprevious one\b"
    ]
}

def resolve_reference(user_input, user_id, lang):
    """
    يحل الإشارات المرجعية فقط عندما تكون الرسالة إشارةً واضحة
    (لا تحتوي على حروف خاصة بأسماء الكتب مثل أحرف كبيرة في منتصف الجملة).
    """
    text_lower = user_input.lower().strip()

    if lang == "arabic":
        ref_words = REFERENCE_WORDS["arabic"]
        has_reference = any(
            re.search(r'(?<!\w)' + re.escape(w) + r'(?!\w)', text_lower)
            for w in ref_words
        )
    else:
        ref_patterns = REFERENCE_WORDS["english"]
        has_reference = any(re.search(pat, text_lower) for pat in ref_patterns)

    if has_reference:
        # تحقق إضافي: إذا كان النص يبدو باسم كتاب حقيقي (أحرف كبيرة في منتصفه)
        # مثل "The Great Gatsby" -> نتجنب الاستبدال
        words = user_input.split()
        capitalized_mid = sum(1 for w in words[1:] if w and w[0].isupper() and w.lower() not in
                              ("it", "this", "that", "the", "a", "an", "and", "or", "of", "in", "on"))
        if capitalized_mid >= 1:
            # يبدو اسم كتاب -> لا نستبدل
            return user_input

        last_book = get_last_bot_book(user_id)
        if last_book:
            return last_book

    return user_input

# ==============================
# دوال مساعدة
# ==============================

def detect_language(text):
    return "arabic" if re.search(r'[\u0600-\u06FF]', text) else "english"

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="chatbot",
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
        use_unicode=True,
    )

def normalize_text(text):
    """تطبيع النص: إزالة المسافات الزائدة وتوحيد الأحرف."""
    if not text:
        return ""
    # إزالة المسافات من البداية والنهاية وتوحيدها داخل النص
    text = re.sub(r'\s+', ' ', text.strip())
    return text


def get_book(text):
    conn = None
    try:
        text = normalize_text(text)
        if not text:
            return None
        conn = get_db_connection()
        cursor = conn.cursor()
        # البحث في titre
        cursor.execute("SELECT titre, category FROM book WHERE titre LIKE %s", ("%" + text + "%",))
        result = cursor.fetchall()
        cursor.close()
        return result if result else None
    except Exception as e:
        print(f"Error in get_book: {e}")
        return None
    finally:
        if conn and conn.is_connected():
            conn.close()

def get_recommend(category=""):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute(
                "SELECT titre, category FROM book WHERE category LIKE %s ORDER BY RAND() LIMIT 3",
                ("%" + category + "%",)
            )
        else:
            cursor.execute("SELECT titre, category FROM book ORDER BY RAND() LIMIT 3")
        result = cursor.fetchall()
        cursor.close()
        return result if result else None
    except Exception as e:
        print(f"Error in get_recommend: {e}")
        return None
    finally:
        if conn and conn.is_connected():
            conn.close()


# ==============================
# عرض قائمة الكتب مع Pagination
# ==============================

BOOKS_PER_PAGE = 8   # عدد الكتب لكل صفحة

def get_all_books(page=1, category="", search=""):
    """
    يجلب الكتب من DB مع دعم:
    - التصفية حسب category
    - البحث في العنوان
    - ترقيم الصفحات
    يعيد: { books: [...], total: int, page: int, total_pages: int }
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # بناء شرط WHERE - فقط titre و category
        conditions = []
        params = []
        
        if category and category.lower() not in ("الكل", "all", "كل", "الجميع"):
            conditions.append("category LIKE %s")
            params.append("%" + category + "%")
            
        if search:
            conditions.append("titre LIKE %s")
            params.append("%" + search + "%")

        where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        # عدد الكتب الكلي
        cursor.execute(f"SELECT COUNT(*) AS cnt FROM book {where_clause}", params)
        total = cursor.fetchone()["cnt"]

        # جلب الصفحة المطلوبة - فقط titre و category
        offset = (page - 1) * BOOKS_PER_PAGE
        total_pages = max(1, -(-total // BOOKS_PER_PAGE)) if total > 0 else 1
        
        cursor.execute(
            f"SELECT titre, category FROM book {where_clause} ORDER BY titre LIMIT %s OFFSET %s",
            params + [BOOKS_PER_PAGE, offset]
        )
        books = cursor.fetchall()
        cursor.close()

        return {
            "books": books,
            "total": total,
            "page": page,
            "total_pages": total_pages,
        }
    except Exception as e:
        print(f"Error in get_all_books: {e}")
        return {"books": [], "total": 0, "page": 1, "total_pages": 1}
    finally:
        if conn and conn.is_connected():
            conn.close()


def build_books_list_reply(result, lang="arabic"):
    """يبني رسالة قائمة الكتب."""
    books = result["books"]
    page = result["page"]
    total_pages = result["total_pages"]
    total = result["total"]

    if not books:
        return (
            "❌ لا توجد كتب مطابقة في قاعدة البيانات."
            if lang == "arabic" else
            "❌ No matching books found in the database."
        )

    if lang == "arabic":
        reply = f"📚 قائمة الكتب — الصفحة {page} من {total_pages} (الإجمالي: {total} كتاب)\n"
        reply += "─" * 35 + "\n"
        for i, book in enumerate(books, start=1 + (page - 1) * BOOKS_PER_PAGE):
            line = f"{i}. 📖 {book['titre']}"
            # فقط عرض التصنيف إذا كان موجوداً
            if book.get('category'):
                line += f"\n    🏷️ التصنيف: {book['category']}"
            reply += line + "\n"
        reply += "─" * 35 + "\n"
        if page < total_pages:
            reply += "👉 اكتب 'التالي' لعرض الصفحة التالية"
        if page > 1:
            reply += "  |  👈 'السابق' للصفحة السابقة"
    else:
        reply = f"📚 Book List — Page {page} of {total_pages} (Total: {total} books)\n"
        reply += "─" * 35 + "\n"
        for i, book in enumerate(books, start=1 + (page - 1) * BOOKS_PER_PAGE):
            line = f"{i}. 📖 {book['titre']}"
            if book.get('category'):
                line += f"\n    🏷️ Category: {book['category']}"
            reply += line + "\n"
        reply += "─" * 35 + "\n"
        if page < total_pages:
            reply += "👉 Type 'next' to see the next page"
        if page > 1:
            reply += "  |  👈 'back' for previous page"

    return reply


# حالة pagination لكل مستخدم: { user_id: {page, category, search} }
user_browse_state = {}

# ==============================
# كشف النية مع السياق
# ==============================

def predict_intent(user_input, user_id):
    history   = get_history(user_id)
    user_msgs = [h["content"] for h in history if h["role"] == "user"]
    context_parts = []
    if user_msgs:
        context_parts.append(user_msgs[-1])
    context_parts.append(user_input)
    context_text = " ".join(context_parts)

    intent_current = model.predict(vectorizer.transform([user_input]))[0]
    intent_context = model.predict(vectorizer.transform([context_text]))[0]
    return intent_current if intent_current == intent_context else intent_context

# ==============================
# جلب ملخص الكتاب من قاعدة البيانات
# ==============================

def get_book_with_summary(book_name):
    """
    يبحث عن الكتاب في DB ويعيد صفاً يحتوي على بيانات الكتاب.
    """
    conn = None
    try:
        book_name = normalize_text(book_name)
        if not book_name:
            return None
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute(
            "SELECT id, titre, category FROM book WHERE titre LIKE %s LIMIT 1",
            ("%" + book_name + "%",)
        )
        row = cursor.fetchone()
        cursor.close()
        return row if row else None
    except Exception as e:
        print(f"Error in get_book_with_summary: {e}")
        return None
    finally:
        if conn and conn.is_connected():
            conn.close()

def build_book_summary_reply(book, lang):
    """
    يجلب نص الكتاب من قاعدة البيانات ويرسله لـ Mistral للتلخيص.
    """
    chunks = get_book_chunks(book['id'], limit=20)

    if not chunks:
        return (
            "❌ لا توجد نصوص مخزنة لهذا الكتاب في قاعدة البيانات."
            if lang == "arabic"
            else "❌ No text stored for this book in the database."
        )

    full_text   = "\n\n".join(c['chunk_text'] for c in chunks)
    total_parts = len(chunks)

    result = summarize_with_mistral(book['titre'], full_text, total_parts, lang)

    if result:
        return result

    return (
        "⚠️ النموذج غير متاح حالياً. تأكد أن Ollama يعمل:\n  ollama serve\n  ollama pull llama3"
        if lang == "arabic"
        else "⚠️ Model unavailable. Make sure Ollama is running:\n  ollama serve\n  ollama pull llama3"
    )


@app.route("/summarize_book/<int:book_id>", methods=["GET"])
def summarize_book_api(book_id):
    """
    API لتلخيص كتاب مباشرة
    GET /summarize_book/1?lang=arabic
    """
    lang = request.args.get("lang", "arabic")
    
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # جلب معلومات الكتاب
        cursor.execute("SELECT id, titre, category FROM book WHERE id = %s", (book_id,))
        book = cursor.fetchone()
        
        if not book:
            return jsonify({"success": False, "error": "Book not found"})
        
        # جلب الأجزاء
        cursor.execute("""
            SELECT content as chunks_text
            FROM chunks 
            WHERE document_id = %s 
            ORDER BY id 
            LIMIT 15
        """, (book_id,))
        
        chunks = cursor.fetchall()
        cursor.close()
        
        if not chunks:
            return jsonify({
                "success": False, 
                "error": "No chunks found for this book. Please process the book text first."
            })
        
        # توليد الملخص
        summary = summarize_book_smart(book_id, book['titre'], lang)
        
        return jsonify({
            "success": True,
            "book_titre": book['titre'],
            "category": book['category'],
            "disponible": book.get("disponible", 1),
            "chunks_used": len(chunks)
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()

# ==============================
# حفظ في DB
# ==============================

def db_save_message(conversation_id, role, content):
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (%s, %s, %s)",
            (conversation_id, role, content)
        )
        cursor.execute("UPDATE conversations SET updated_at=NOW() WHERE id=%s", (conversation_id,))
        conn.commit()
        cursor.close()
    except Exception as e:
        print(f"Error saving message to DB: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()

def _db_save(user_id, user_email, user_input, reply):
    conv_id = user_conv_db.get(user_id)
    if user_email and conv_id:
        db_save_message(conv_id, "user", user_input)
        db_save_message(conv_id, "bot",  reply)

# ==============================
# API Routes
# ==============================

@app.route("/save_conversation", methods=["POST"])
def save_conversation():
    body            = request.json
    user_email      = body.get("user_email")
    conversation_id = body.get("conversation_id")
    titre           = body.get("titre", "محادثة جديدة")
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor()
        if conversation_id:
            cursor.execute(
                "UPDATE conversations SET title=%s, updated_at=NOW() WHERE id=%s AND user_email=%s",
                (titre, conversation_id, user_email)
            )
        else:
            cursor.execute("INSERT INTO conversations (user_email, title) VALUES (%s, %s)", (user_email, titre))
            conversation_id = cursor.lastrowid
        conn.commit()
        cursor.close()
        return jsonify({"success": True, "conversation_id": conversation_id})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/save_message", methods=["POST"])
def save_message():
    body            = request.json
    conversation_id = body.get("conversation_id")
    role            = body.get("role")
    content         = body.get("content")
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (%s, %s, %s)",
            (conversation_id, role, content)
        )
        cursor.execute("UPDATE conversations SET updated_at=NOW() WHERE id=%s", (conversation_id,))
        conn.commit()
        cursor.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/get_conversations", methods=["GET"])
def get_conversations():
    user_email = request.args.get("user_email")
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT c.id, c.title, c.created_at, c.updated_at,
                      (SELECT content FROM messages
                       WHERE conversation_id=c.id
                       ORDER BY created_at DESC LIMIT 1) AS last_message
               FROM conversations c
               WHERE c.user_email=%s
               AND EXISTS (SELECT 1 FROM messages WHERE conversation_id=c.id)
               ORDER BY c.updated_at DESC""",
            (user_email,)
        )
        conversations = cursor.fetchall()
        cursor.close()
        return jsonify({"success": True, "conversations": conversations})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/get_messages/<int:conversation_id>", methods=["GET"])
def get_messages(conversation_id):
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, role, content, created_at FROM messages WHERE conversation_id=%s ORDER BY created_at",
            (conversation_id,)
        )
        messages = cursor.fetchall()
        cursor.close()
        return jsonify({"success": True, "messages": messages})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/delete_conversation/<int:conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id):
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM conversations WHERE id=%s", (conversation_id,))
        conn.commit()
        cursor.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/login", methods=["POST"])
def login():
    body     = request.json
    email    = body.get("user_email")
    password = body.get("user_password")
    if not email or not password:
        return jsonify({"success": False, "error": "Email and password are required"})
    conn = None
    try:
        conn   = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()
        if user and bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
            return jsonify({
                "success": True,
                "user": {
                    "email": user["email"],
                    "name":  user["name"],
                    "role":  user.get("role", "user")   # ← إرجاع الدور
                }
            })
        return jsonify({"success": False, "error": "Invalid credentials"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "error": str(err)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/signup", methods=["POST"])
def signup():
    body     = request.json
    name     = body.get("name")
    email    = body.get("email")
    password = body.get("password")
   

    if not name or not email or not password:
        return jsonify({"success": False, "error": "All fields are required"})
    conn = None

    # 2. التحقق من طول كلمة المرور (8 أحرف أو أكثر)
    if len(password) < 8:
        return jsonify({"success": False, "error": "يجب أن تكون كلمة المرور 8 أحرف على الأقل"})
    
    # 3. التحقق من صيغة الإيميل باستخدام Regex
    email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
    if not re.match(email_regex, email):
        return jsonify({"success": False, "error": "صيغة البريد الإلكتروني غير صحيحة"})
    
    
    
    try:
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        conn   = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        if cursor.fetchone():
            cursor.close()
            return jsonify({"success": False, "error": "Email already exists"})
        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )
        conn.commit()
        cursor.close()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/clear_memory", methods=["POST"])
def clear_memory():
    user_id = request.json.get("user_id", "default_user")
    clear_history(user_id)
    return jsonify({"success": True, "message": "تم مسح ذاكرة المحادثة"})


@app.route("/get_memory", methods=["GET"])
def get_memory():
    user_id = request.args.get("user_id", "default_user")
    history = get_history(user_id)
    return jsonify({
        "success":        True,
        "history_count":  len(history),
        "current_state":  user_state.get(user_id),
        "last_book":      get_last_bot_book(user_id),
        "last_intent":    get_last_user_intent(user_id),
        "history":        history
    })

# ══════════════════════════════════════════════════════════════
#  HYBRID CHATBOT ENGINE
#  ┌─────────────────────────────────────────────────────┐
#  │  User Message                                       │
#  │       ↓                                             │
#  │  [1] State Machine  (انتظار إدخال من المستخدم)      │
#  │       ↓ (لا يوجد state)                             │
#  │  [2] Rules Check    (TF-IDF + LinearSVC)            │
#  │       ↓ (نية معروفة)        ↓ (نية غير معروفة)     │
#  │  [3] Book Intent?          [5] Ollama LLM           │
#  │       ↓ نعم                                         │
#  │  [4] DB / RAG Search                                │
#  └─────────────────────────────────────────────────────┘
# ══════════════════════════════════════════════════════════════

# النوايا التي تعتمد على قاعدة البيانات مباشرة
BOOK_DB_INTENTS = {
    "search_book", "recommend_book", "text_summary",
    "loan_book", "list_books", "books_for_category", "book_info"
}

# النوايا التي تُعالَج بـ Rules ثابتة (لا تحتاج DB ولا AI)
RULES_ONLY_INTENTS = {
    "greeting", "name", "help", "goodbye", "confirm", "deny",
    "thanks", "services", "library_hours", "library_location",
    "library_rules", "membership", "ebook", "my_account",
    "return_book", "complaint", "renew_loan", "contact",
    "next_page", "prev_page"
}

# حد الثقة: إذا كان النموذج غير واثق → نحول لـ Ollama
# رُفع من 0.35 إلى 0.45 لتقليل إرسال رسائل واضحة لـ Ollama
CONFIDENCE_THRESHOLD = 0.45


def get_intent_confidence(user_input: str) -> tuple[str, float]:
    """
    يعيد (intent, confidence_score).
    نستخدم decision_function ونحوّل إلى احتمال تقريبي.
    """
    vec = vectorizer.transform([user_input])
    intent = model.predict(vec)[0]
    # decision_function: كلما كبر الرقم كلما كانت الثقة أعلى
    scores = model.decision_function(vec)[0]
    # نُطبّع: نأخذ القيمة الأعلى كنسبة تقريبية
    max_score = float(max(scores))
    # تحويل بسيط إلى [0,1] باستخدام sigmoid
    confidence = 1 / (1 + math.exp(-max_score * 0.5))
    return intent, confidence


def is_book_question(user_input: str, intent: str) -> bool:
    """
    يحدد هل الرسالة تتعلق بالكتب وتحتاج بحثاً في قاعدة البيانات.
    — يعتمد أولاً على النية المصنَّفة من النموذج
    — يستخدم الكلمات المفتاحية كطبقة ثانية فقط إذا كانت النية غير محددة
    — يستثني الجمل القصيرة (<= 3 كلمات) من الكلمات المفتاحية لتجنب التضارب
    """
    # الاعتماد الأول والأهم: النية المصنَّفة بوضوح
    if intent in BOOK_DB_INTENTS:
        return True

    # لا نطبق الكلمات المفتاحية على رسائل قصيرة جداً (تحيات، شكر، إلخ)
    words = user_input.split()
    if len(words) <= 3:
        return False

    # كلمات قوية تدل حصرياً على طلب كتاب (وليس مجرد ذكر مكتبة)
    strong_ar = ["كتاب", "كتب", "ابحث", "أبحث", "تلخيص", "ملخص",
                 "استعار", "استعارة", "اقترح", "توصية", "رواية", "روايه", "مؤلف"]
    strong_en = ["book", "books", "summarize", "summary", "borrow",
                 "recommend", "novel", "author", "catalog"]
    text = user_input.lower()
    return (
        any(kw in text for kw in strong_ar) or
        any(kw in text for kw in strong_en)
    )


def search_rag(user_input: str, lang: str) -> str | None:
    """
    [4] RAG — البحث في قاعدة البيانات بـ chunks وإيجاد الأجزاء الأقرب
    لسؤال المستخدم ثم إرسالها لـ Ollama للإجابة بشكل سياقي.
    يُستدعى عندما يكون السؤال عاماً عن كتاب لكن لا يوجد اسم محدد.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        # البحث النصي البسيط في chunks
        words = [w for w in re.findall(r'\w{4,}', user_input) if w not in
                 {'الذي', 'التي', 'هذا', 'هذه', 'ذلك', 'book', 'tell', 'about', 'what'}]
        if not words:
            cursor.close()
            return None
        # بناء استعلام LIKE متعدد الكلمات
        like_clauses = " OR ".join(["content LIKE %s"] * len(words))
        params = [f"%{w}%" for w in words[:5]]  # حد أقصى 5 كلمات
        cursor.execute(
            f"SELECT b.titre, c.content FROM chunks c "
            f"JOIN book b ON b.id = c.document_id "
            f"WHERE {like_clauses} LIMIT 2",
            params
        )
        rows = cursor.fetchall()
        cursor.close()

        if not rows:
            return None

        # تجميع السياق المسترجع
        context_parts = []
        seen_titles = set()
        for row in rows:
            if row['titre'] not in seen_titles:
                context_parts.append(f"[{row['titre']}]: {row['content'][:300]}")
                seen_titles.add(row['titre'])

        context = "\n\n".join(context_parts)

        if lang == "arabic":
            prompt = (
                f"بناءً على المحتوى التالي من قاعدة بيانات المكتبة:\n\n{context}\n\n"
                f"أجب على سؤال المستخدم بإيجاز: {user_input}"
            )
        else:
            prompt = (
                f"Based on the following content from the library database:\n\n{context}\n\n"
                f"Answer the user's question concisely: {user_input}"
            )

        result = _ollama_chat_text(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt}
            ],
            temperature=0.3,
            num_predict=150
        )
        return result

    except Exception as e:
        print(f"[RAG] ❌ Error: {e}")
        return None
    finally:
        if conn and conn.is_connected():
            conn.close()


# تتبع آخر رد لكل مستخدم لمنع التكرار
def build_rag_messages(user_input: str, lang: str) -> list | None:
    """
    Build a small RAG prompt without calling Ollama.
    /chat can return immediately with stream_required, then /chat_stream uses
    these messages for true SSE token streaming.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        words = [w for w in re.findall(r'\w{4,}', user_input) if w not in
                 {'الذي', 'التي', 'هذا', 'هذه', 'ذلك', 'book', 'tell', 'about', 'what'}]
        if not words:
            cursor.close()
            return None

        words = words[:5]
        like_clauses = " OR ".join(["content LIKE %s"] * len(words))
        params = [f"%{w}%" for w in words]
        cursor.execute(
            f"SELECT b.titre, c.content FROM chunks c "
            f"JOIN book b ON b.id = c.document_id "
            f"WHERE {like_clauses} LIMIT 2",
            params
        )
        rows = cursor.fetchall()
        cursor.close()

        if not rows:
            return None

        context_parts = []
        seen_titles = set()
        for row in rows:
            if row['titre'] not in seen_titles:
                context_parts.append(f"[{row['titre']}]: {row['content'][:300]}")
                seen_titles.add(row['titre'])

        context = "\n\n".join(context_parts)
        prompt = (
            f"بناءً على المحتوى التالي من قاعدة بيانات المكتبة:\n\n{context}\n\n"
            f"أجب على سؤال المستخدم بإيجاز: {user_input}"
            if lang == "arabic" else
            f"Based on the following content from the library database:\n\n{context}\n\n"
            f"Answer the user's question concisely: {user_input}"
        )
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
    except Exception as e:
        print(f"[RAG] Build error: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()


_last_reply_per_user: dict = {}


def handle_rules_intent(intent: str, lang: str, user_id: str) -> str:
    """
    [2] Rules Handler — يعيد رداً ثابتاً وسريعاً بدون AI.
    — يمنع تكرار نفس الرد للمستخدم نفسه بالاختيار من بين الردود المتاحة
    """
    if intent not in responses or lang not in responses[intent]:
        return "أنا هنا لمساعدتك! 😊" if lang == "arabic" else "I'm here to help! 😊"

    options = responses[intent][lang]
    if len(options) == 1:
        return options[0]

    # اختيار رد مختلف عن آخر رد
    last_key  = f"{user_id}:{intent}:{lang}"
    last_used = _last_reply_per_user.get(last_key)
    available = [r for r in options if r != last_used]
    chosen    = random.choice(available if available else options)
    _last_reply_per_user[last_key] = chosen
    return chosen


def build_ollama_fallback_messages(user_input: str, lang: str, user_id: str) -> list:
    """Build a short fallback context without calling Ollama."""
    history = get_history(user_id)
    last_book = get_last_bot_book(user_id)
    system_content = SYSTEM_PROMPT
    if last_book:
        system_content += (
            f"\n\n[سياق: آخر كتاب ذُكر في المحادثة هو «{last_book}»، استخدم هذا السياق إذا كان ذا صلة.]"
            if lang == "arabic" else
            f"\n\n[Context: Last book mentioned was '{last_book}'. Use this if relevant.]"
        )

    messages = [{"role": "system", "content": system_content}]
    history_pairs = history[:-1] if history else []
    for msg in history_pairs[-4:]:
        role = "user" if msg["role"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["content"]})
    messages.append({"role": "user", "content": user_input})
    return messages


def handle_ollama_fallback(user_input: str, lang: str, user_id: str) -> str:
    """
    [5] Ollama Fallback — يُستدعى عندما لا تُعرَف النية أو الثقة منخفضة.
    — يبني سياقاً نظيفاً من آخر 3 تبادلات (user+bot)
    — لا يُضيف الرسالة الحالية مرتين
    — يُضيف تلميح الكتاب الأخير بشكل طبيعي في system prompt
    """
    history   = get_history(user_id)
    last_book = get_last_bot_book(user_id)

    # system prompt يتضمن سياق الكتاب إذا وُجد
    system_content = SYSTEM_PROMPT
    if last_book:
        system_content += (
            f"\n\n[سياق: آخر كتاب ذُكر في المحادثة هو «{last_book}»، استخدم هذا السياق إذا كان ذا صلة.]"
            if lang == "arabic" else
            f"\n\n[Context: Last book mentioned was '{last_book}'. Use this if relevant.]"
        )

    messages = [{"role": "system", "content": system_content}]

    # نأخذ آخر 3 تبادلات كاملة (user + bot) من التاريخ، باستثناء الرسالة الأخيرة
    # لأننا سنضيفها أدناه كرسالة جديدة
    history_pairs = history[:-1] if history else []  # استثناء آخر رسالة (هي الحالية)
    for msg in history_pairs[-6:]:                    # 3 تبادلات = 6 رسائل
        role = "user" if msg["role"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["content"]})

    # الرسالة الحالية
    messages.append({"role": "user", "content": user_input})

    result = _ollama_chat_text(messages, temperature=0.65, num_predict=150)

    if result:
        # تنظيف الرد: إزالة مقدمات شائعة غير مرغوبة
        for prefix in ["بالطبع،", "بالطبع!", "بكل سرور،", "بكل سرور!", "رائع،", "رائع!",
                       "Of course,", "Of course!", "Sure,", "Certainly,"]:
            if result.startswith(prefix):
                result = result[len(prefix):].strip()
        return result

    return (
        "لم أتمكن من الرد الآن. اسألني عن الكتب أو خدمات المكتبة. 📚"
        if lang == "arabic" else
        "I couldn't respond right now. Ask me about books or library services. 📚"
    )


# ══════════════════════════════════════════════════════════════
# نقطة النهاية الرئيسية للدردشة
# ══════════════════════════════════════════════════════════════

def _sse(payload: dict, event: str | None = None) -> str:
    """Format a Server-Sent Events frame."""
    prefix = f"event: {event}\n" if event else ""
    return prefix + f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def build_summary_stream(book, lang: str) -> tuple[list | None, str, str, int]:
    """Build summary prompt plus static header/footer; tokens stream between them."""
    chunks = get_book_chunks(book['id'], limit=5)
    if not chunks:
        return None, "", "", 0

    total_chunks = len(chunks)
    full_text = "\n\n".join(
        chunk["chunk_text"] if isinstance(chunk, dict) else str(chunk)
        for chunk in chunks
    )
    text_to_send = full_text[:MAX_TEXT_CHARS]
    if len(full_text) > MAX_TEXT_CHARS:
        text_to_send += "\n[النص مقتطع]"

    if lang == "arabic":
        system_msg = "أنت خبير في تلخيص الكتب. قدم ملخصاً منظماً وشاملاً باللغة العربية الفصيحة."
        instruction = (
            f"لخص النص التالي من كتاب بعنوان «{book['titre']}» "
            f"في نقاط واضحة لا تتجاوز 250 كلمة:\n\n{text_to_send}"
        )
        header = f"📖 **ملخص كتاب: {book['titre']}**\n" + "─" * 40 + "\n\n"
        footer = "\n\n" + "─" * 40 + f"\n📊 {total_chunks} جزء من قاعدة البيانات  •  🤖 {OLLAMA_MODEL}\n💡 هل تريد استعارة الكتاب أو معرفة المزيد؟"
    else:
        system_msg = "You are an expert book summarizer. Provide a clear, organized summary."
        instruction = (
            f"Summarize the following text from \"{book['titre']}\" "
            f"in clear bullet points under 250 words:\n\n{text_to_send}"
        )
        header = f"📖 **Book Summary: {book['titre']}**\n" + "─" * 40 + "\n\n"
        footer = "\n\n" + "─" * 40 + f"\n📊 {total_chunks} parts from DB  •  🤖 {OLLAMA_MODEL}\n💡 Would you like to borrow this book?"

    messages = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": instruction}
    ]
    return messages, header, footer, total_chunks


@app.route("/chat", methods=["POST"])
def chat():
    body       = request.json
    user_id    = body.get("user_id", "default_user")
    user_input = body.get("message", "").strip()
    user_email = body.get("user_email", None)
    conv_id    = body.get("conversation_id", None)

    if not user_input:
        return jsonify({"reply": "الرجاء إدخال رسالة"})

    # ── تهيئة ──────────────────────────────────────────────
    lang           = detect_language(user_input)
    if conv_id:
        user_conv_db[user_id] = conv_id
    resolved_input = resolve_reference(user_input, user_id, lang)
    state          = user_state.get(user_id)
    intent         = "unknown"   # يُحدَّث لاحقاً
    reply          = None

    # ══════════════════════════════════════════════════════
    # [1] STATE MACHINE — معالجة حالة الانتظار أولاً
    #     إذا كان البوت ينتظر إدخالاً محدداً من المستخدم
    #     (اسم كتاب، تصنيف، إلخ) نعالجه هنا مباشرة
    # ══════════════════════════════════════════════════════

    if state == "waiting_book":
        # ── ينتظر: اسم الكتاب للبحث ──
        result = get_book(resolved_input)
        if result:
            reply = "✅ وجدت الكتاب:\n" if lang == "arabic" else "✅ Found:\n"
            for book in result:
                reply += f"📖 {book[0]}\n"
            user_state[user_id] = None
        else:
            reply = (
                "❌ لم أجده. جرب اسماً مختلفاً أو اكتب 'لا' للإلغاء."
                if lang == "arabic" else
                "❌ Not found. Try a different name or type 'no' to cancel."
            )
            user_state[user_id] = "try_again_book"
        intent = "search_book"

    elif state == "waiting_request_loan":
        # ── ينتظر: اسم الكتاب للاستعارة ──
        result = get_book(resolved_input)
        if result:
            reply = "✅ تم تسجيل طلب الاستعارة:\n" if lang == "arabic" else "✅ Loan request registered:\n"
            for book in result:
                reply += f"📖 {book[0]}\n"
        else:
            reply = (
                "❌ لم أجد هذا الكتاب. تأكد من الاسم."
                if lang == "arabic" else
                "❌ Book not found. Please check the name."
            )
        user_state[user_id] = None
        intent = "loan_book"

    elif state == "waiting_recommend":
        # ── ينتظر: مجال أو تصنيف للتوصية ──
        result = get_recommend(resolved_input)
        if result:
            reply = "📚 إليك بعض الكتب المقترحة:\n" if lang == "arabic" else "📚 Recommended books:\n"
            for book in result:
                reply += f"📖 {book[0]}\n"
        else:
            reply = (
                "❌ لم أجد كتباً في هذا المجال. جرب تخصصاً آخر."
                if lang == "arabic" else
                "❌ No books found. Try another topic."
            )
        user_state[user_id] = None
        intent = "recommend_book"

    elif state == "waiting_for_summary":
        # ── ينتظر: اسم الكتاب للتلخيص ──
        book = get_book_by_titre(resolved_input)
        if book:
            stored_summary = get_book_summary(book["id"])
            if stored_summary:
                reply = stored_summary.strip()
                add_to_history(user_id, "user", user_input, "text_summary")
                add_to_history(user_id, "bot", reply)
                _db_save(user_id, user_email, user_input, reply)
                user_state[user_id] = None
                return jsonify({
                    "reply": reply,
                    "intent": "text_summary",
                    "state": user_state.get(user_id),
                    "history_length": len(get_history(user_id))
                })
            return jsonify({
                "stream_required": True,
                "stream_type": "summary",
                "intent": "text_summary",
                "state": user_state.get(user_id),
            })
        else:
            reply = (
                "❌ لم أجد الكتاب. أعد المحاولة أو اكتب 'لا' للإلغاء."
                if lang == "arabic" else
                "❌ Book not found. Try again or type 'no' to cancel."
            )
            user_state[user_id] = "try_again_summary"
        intent = "text_summary"

    elif state == "try_again_book":
        # ── إعادة محاولة البحث عن كتاب ──
        quick_intent = model.predict(vectorizer.transform([user_input]))[0]
        if quick_intent == "deny":
            user_state[user_id] = None
            reply = random.choice(responses["deny"][lang])
        else:
            result = get_book(user_input)
            if result:
                reply = "✅ وجدت:\n" if lang == "arabic" else "✅ Found:\n"
                for book in result:
                    reply += f"📖 {book[0]}\n"
                user_state[user_id] = None
            else:
                reply = (
                    "❌ ما زلت لا أجده. جرب اسماً مختلفاً أو 'لا' للإلغاء."
                    if lang == "arabic" else
                    "❌ Still not found. Try different name or 'no' to cancel."
                )

    elif state == "try_again_summary":
        # ── إعادة محاولة تلخيص ──
        quick_intent = model.predict(vectorizer.transform([user_input]))[0]
        if quick_intent == "deny":
            user_state[user_id] = None
            reply = random.choice(responses["deny"][lang])
        else:
            book = get_book_by_titre(user_input)
            if book:
                stored_summary = get_book_summary(book["id"])
                if stored_summary:
                    reply = stored_summary.strip()
                    add_to_history(user_id, "user", user_input, "text_summary")
                    add_to_history(user_id, "bot", reply)
                    _db_save(user_id, user_email, user_input, reply)
                    user_state[user_id] = None
                    return jsonify({
                        "reply": reply,
                        "intent": "text_summary",
                        "state": user_state.get(user_id),
                        "history_length": len(get_history(user_id))
                    })
                return jsonify({
                    "stream_required": True,
                    "stream_type": "summary",
                    "intent": "text_summary",
                    "state": user_state.get(user_id),
                })
            else:
                reply = (
                    "❌ ما زلت لا أجد الكتاب. جرب اسماً مختلفاً."
                    if lang == "arabic" else
                    "❌ Still not found. Try a different name."
                )

    elif state == "waiting_list_books":
        # ── ينتظر: تصنيف أو "الكل" لعرض قائمة الكتب ──
        quick_intent = model.predict(vectorizer.transform([user_input]))[0]
        if quick_intent == "deny":
            user_state[user_id] = None
            reply = random.choice(responses["deny"][lang])
        else:
            lower_input = user_input.strip().lower()
            category = "" if lower_input in ("الكل", "all", "كل", "الجميع", "جميع") else user_input.strip()
            result   = get_all_books(page=1, category=category)
            user_browse_state[user_id] = {"page": 1, "category": category, "search": ""}
            reply = build_books_list_reply(result, lang)
            user_state[user_id] = "browsing_books" if result["total_pages"] > 1 else None
        intent = "list_books"

    elif state == "browsing_books":
        # ── تصفح الكتب: التالي / السابق ──
        quick_intent = model.predict(vectorizer.transform([user_input]))[0]
        browse = user_browse_state.get(user_id, {"page": 1, "category": "", "search": ""})

        if quick_intent == "deny":
            user_state[user_id] = None
            reply = random.choice(responses["deny"][lang])
        elif quick_intent in ("next_page", "prev_page"):
            new_page = browse["page"] + (1 if quick_intent == "next_page" else -1)
            new_page = max(1, new_page)
            result   = get_all_books(page=new_page, category=browse["category"], search=browse["search"])
            user_browse_state[user_id]["page"] = new_page
            reply = build_books_list_reply(result, lang)
            if result["total_pages"] <= 1:
                user_state[user_id] = None
        else:
            # خرج من وضع التصفح — نُصفّر الـ state ونترك المعالجة لـ [2] أدناه
            user_state[user_id] = None
            # reply تبقى None → سيتم معالجتها في [2] Rules Check أدناه

    # ══════════════════════════════════════════════════════
    # [2] RULES CHECK — إذا لا يوجد state نشط
    #     نكشف النية بـ TF-IDF + SVM
    # ══════════════════════════════════════════════════════

    if reply is None:
        intent, confidence = get_intent_confidence(resolved_input)
        print(f"[Hybrid] intent={intent} | confidence={confidence:.2f} | lang={lang}")

        # ── [3] هل النية متعلقة بالكتب / قاعدة البيانات؟ ──
        if is_book_question(resolved_input, intent):

            # [4] DB / RAG — معالجة سؤال الكتاب
            if intent == "search_book":
                user_state[user_id] = "waiting_book"
                reply = random.choice(responses["search_book"][lang])

            elif intent == "recommend_book" or intent == "books_for_category":
                user_state[user_id] = "waiting_recommend"
                reply = random.choice(responses["recommend_book"][lang])

            elif intent == "text_summary":
                last_book = get_last_bot_book(user_id)
                ref_words = REFERENCE_WORDS.get(lang, [])
                has_ref   = any(w in user_input.lower() for w in ref_words)
                if last_book and has_ref:
                    book = get_book_by_titre(last_book)
                    if book:
                        stored_summary = get_book_summary(book["id"])
                        if stored_summary:
                            reply = stored_summary.strip()
                            add_to_history(user_id, "user", user_input, "text_summary")
                            add_to_history(user_id, "bot", reply)
                            _db_save(user_id, user_email, user_input, reply)
                            user_state[user_id] = None
                            return jsonify({
                                "reply": reply,
                                "intent": "text_summary",
                                "state": user_state.get(user_id),
                                "history_length": len(get_history(user_id))
                            })
                        return jsonify({
                            "stream_required": True,
                            "stream_type": "summary",
                            "intent": "text_summary",
                            "state": user_state.get(user_id),
                        })
                    else:
                        user_state[user_id] = "waiting_for_summary"
                        reply = (
                            "📝 أخبرني باسم الكتاب لأجلب ملخصه."
                            if lang == "arabic" else
                            "📝 Tell me the book name to fetch its summary."
                        )
                else:
                    user_state[user_id] = "waiting_for_summary"
                    reply = (
                        "📝 ما اسم الكتاب الذي تريد تلخيصه؟"
                        if lang == "arabic" else
                        "📝 What book would you like me to summarize?"
                    )

            elif intent == "loan_book":
                last_book = get_last_bot_book(user_id)
                ref_words = REFERENCE_WORDS.get(lang, [])
                has_ref   = any(w in user_input.lower() for w in ref_words)
                if last_book and has_ref and get_book(last_book):
                    reply = (
                        f"✅ تم تسجيل طلب استعارة:\n📖 {last_book}"
                        if lang == "arabic" else
                        f"✅ Loan request registered:\n📖 {last_book}"
                    )
                    user_state[user_id] = None
                else:
                    user_state[user_id] = "waiting_request_loan"
                    reply = random.choice(responses["loan_book"][lang])

            elif intent == "list_books":
                user_state[user_id] = "waiting_list_books"
                reply = random.choice(responses["list_books"][lang])

            elif intent == "book_info":
                last_book = get_last_bot_book(user_id)
                if last_book:
                    reply = (
                        f"ℹ️ الكتاب المذكور: 📖 {last_book}\n"
                        "هل تريد استعارته أو تلخيصه؟"
                        if lang == "arabic" else
                        f"ℹ️ Book mentioned: 📖 {last_book}\n"
                        "Would you like to borrow or summarize it?"
                    )
                else:
                    reply = random.choice(responses["book_info"][lang])

            else:
                # سؤال عن كتاب لكن النية غير واضحة → RAG
                return jsonify({
                    "stream_required": True,
                    "stream_type": "rag_or_fallback",
                    "intent": intent,
                    "state": user_state.get(user_id),
                })

        # ── [2] Rules Only — نية معروفة + ثقة كافية ──
        elif intent in RULES_ONLY_INTENTS and confidence >= CONFIDENCE_THRESHOLD:

            if intent == "goodbye":
                reply = random.choice(responses["goodbye"][lang])
                clear_history(user_id)
            else:
                reply = handle_rules_intent(intent, lang, user_id)

        # ── [5] Ollama Fallback — نية غير معروفة أو ثقة منخفضة ──
        else:
            print(f"[Hybrid] → Ollama fallback (confidence={confidence:.2f})")
            return jsonify({
                "stream_required": True,
                "stream_type": "fallback",
                "intent": intent,
                "state": user_state.get(user_id),
            })

    # ══════════════════════════════════════════════════════
    # حفظ في الذاكرة وقاعدة البيانات
    # ══════════════════════════════════════════════════════
    add_to_history(user_id, "user", user_input, intent)
    add_to_history(user_id, "bot",  reply)
    _db_save(user_id, user_email, user_input, reply)

    return jsonify({
        "reply":          reply,
        "intent":         intent,
        "state":          user_state.get(user_id),
        "history_length": len(get_history(user_id))
    })

# ==============================
# API — عرض الكتب مع فلترة وترقيم صفحات
# ==============================

@app.route("/books", methods=["GET"])
def books_api():
    """
    GET /books?page=1&category=&search=&lang=arabic
    يعيد قائمة الكتب مع بيانات الترقيم.
    """
    page     = int(request.args.get("page", 1))
    category = request.args.get("category", "").strip()
    search   = request.args.get("search", "").strip()

    result = get_all_books(page=page, category=category, search=search)
    return jsonify({
        "success":     True,
        "books":       result["books"],
        "total":       result["total"],
        "page":        result["page"],
        "total_pages": result["total_pages"],
        "per_page":    BOOKS_PER_PAGE,
    })


@app.route("/books/categories", methods=["GET"])
def books_categories():
    """GET /books/categories — يعيد قائمة التصنيفات المتاحة في DB."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM book WHERE category IS NOT NULL AND category != '' ORDER BY category")
        categories = [row[0] for row in cursor.fetchall()]
        cursor.close()
        return jsonify({"success": True, "categories": categories})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})
    finally:
        if conn and conn.is_connected():
            conn.close()


@app.route("/library/dashboard", methods=["GET"])
def library_dashboard():
    user_email = request.args.get("user_email", "").strip()
    limit = max(1, min(6, int(request.args.get("limit", 3))))

    try:
        recommended = db_fetchall(
            """
            SELECT id, titre, category, disponible
            FROM book
            ORDER BY COALESCE(created_at, '1970-01-01') DESC, id DESC
            LIMIT %s
            """,
            (limit,)
        )

        borrowed_books = []
        total_borrowed = 0
        if user_email:
            count_row = db_fetchone(
                """
                SELECT COUNT(*) AS n
                FROM conversations c
                JOIN messages m ON m.conversation_id = c.id
                WHERE c.user_email = %s
                  AND m.role = 'bot'
                  AND (
                    m.content LIKE %s
                    OR m.content LIKE %s
                    OR m.content LIKE %s
                  )
                """,
                (
                    user_email,
                    "%Loan request registered%",
                    "%تم تسجيل طلب استعارة%",
                    "%تم تسجيل طلب الاستعارة%",
                )
            )
            total_borrowed = count_row.get("n", 0)
            rows = db_fetchall(
                """
                SELECT m.content, m.created_at
                FROM conversations c
                JOIN messages m ON m.conversation_id = c.id
                WHERE c.user_email = %s
                  AND m.role = 'bot'
                  AND (
                    m.content LIKE %s
                    OR m.content LIKE %s
                    OR m.content LIKE %s
                  )
                ORDER BY m.created_at DESC
                LIMIT 10
                """,
                (
                    user_email,
                    "%Loan request registered%",
                    "%تم تسجيل طلب استعارة%",
                    "%تم تسجيل طلب الاستعارة%",
                )
            )
            for row in rows:
                content = row.get("content") or ""
                title = content.split("📖")[-1].strip() if "📖" in content else content.strip()
                borrowed_books.append({
                    "title": title.splitlines()[0] if title else "Book request",
                    "created_at": row.get("created_at"),
                })

        return jsonify({
            "success": True,
            "borrowing": {
                "total": total_borrowed,
                "limit": 10,
                "books": fmt_dates(borrowed_books),
            },
            "recommended": fmt_dates(recommended),
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500



ALLOWED_EXTENSIONS = {'pdf', 'docx'}
 
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
 
 
@app.route('/admin/upload_book', methods=['POST'])
def admin_upload_book():
    """
    استقبال ملف PDF أو DOCX، استخراج نصه، وحفظه في قاعدة البيانات.
    يستخدم نفس دوال pdf.py الموجودة في مشروعك.
    """
    if 'file' not in request.files:
        return jsonify({'error': 'لم يتم إرسال ملف'}), 400
 
    file     = request.files['file']
    category = request.form.get('category', '').strip() or None
 
    if file.filename == '':
        return jsonify({'error': 'اسم الملف فارغ'}), 400
 
    if not allowed_file(file.filename):
        return jsonify({'error': 'يُقبل فقط PDF أو DOCX'}), 400
 
    # حفظ مؤقت
    suffix   = '.' + file.filename.rsplit('.', 1)[1].lower()
    tmp_path = None
 
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name
 
        # ── استخراج النص ──
        if suffix == '.pdf':
            text = extract_text_from_pdf(tmp_path)
        else:
            text = extract_text_from_word(tmp_path)
 
        if not text.strip():
            return jsonify({'error': 'لم يتم استخراج أي نص من الملف'}), 422
 
        # ── تنظيف وتقسيم ──
        text   = clean_text(text)
        chunks = split_text(text, size=500)
        titre  = secure_filename(file.filename)   # اسم الملف كعنوان
 
        # ── الحفظ في قاعدة البيانات ──
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                # إدراج الكتاب
                cur.execute(
                    "INSERT INTO book (titre, category, summary) VALUES (%s, %s, %s)",
                    (titre, category, None)  # summary will be updated later
                )
                book_id = cur.lastrowid
 
                # إدراج المقاطع
                for chunk in chunks:
                    cur.execute(
                        "INSERT INTO chunks (document_id, content) VALUES (%s, %s)",
                        (book_id, chunk)
                    )
                
                # ── توليد الملخص وحفظه ──
                # تجميع النص المستخرج بالكامل قبل التلخيص
                full_text_for_summary = " ".join(chunks)
                
                # الافتراضي هو عربي، يمكن إضافة كشف لغة هنا إذا لزم الأمر
                generated_summary = summarize_with_mistral(titre, full_text_for_summary, len(chunks), lang="arabic")

                if generated_summary:
                    # حفظ الملخص (تحديث حقل summary في جدول book)
                    # يجب تهيئة حقل جديد باسم 'summary' في جدول 'book'
                    cur.execute(
                        "UPDATE book SET summary = %s WHERE id = %s",
                        (generated_summary, book_id)
                    )

            conn.commit()

        return jsonify({
            'success': True,
            'titre':   titre,
            'book_id': book_id,
            'chunks':  len(chunks),
            'summary_generated': generated_summary is not None,
            'message': 'تم حفظ الكتاب وتوليد الملخص بنجاح' if generated_summary else 'تم حفظ الكتاب بدون تلخيص تلقائي'
        }), 201
 
    except Exception as e:
        return jsonify({'error': str(e)}), 500
 
    finally:
        # حذف الملف المؤقت دائماً
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)
 


 
def db_fetchone(sql, params=()):
    conn = get_db_connection()
    with conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(sql, params)
            return cur.fetchone() or {}
 
 
def db_fetchall(sql, params=()):
    conn = get_db_connection()
    with conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(sql, params)
            return cur.fetchall()
 
 
def db_execute(sql, params=()):
    conn = get_db_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
 
 
def fmt_dates(rows):
    """تحويل datetime إلى string في قاموس أو قائمة"""
    if isinstance(rows, dict):
        rows = {k: (v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, datetime) else v)
                for k, v in rows.items()}
    else:
        rows = [{k: (v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, datetime) else v)
                 for k, v in r.items()} for r in rows]
    return rows
 
 
# ══════════════════════════════════════════════════════════════
#  1.  /admin/stats  —  إحصائيات لوحة التحكم
# ══════════════════════════════════════════════════════════════
@app.route('/admin/stats')
def admin_stats():
    try:
        m = datetime.now().month
        y = datetime.now().year
 
        data = {
            "total_books":
                db_fetchone("SELECT COUNT(*) AS n FROM book")["n"],
            "books_this_month":
                db_fetchone("SELECT COUNT(*) AS n FROM book WHERE MONTH(created_at)=%s AND YEAR(created_at)=%s", (m, y))["n"],
            "total_users":
                db_fetchone("SELECT COUNT(*) AS n FROM users")["n"],
            "active_users":
                db_fetchone("SELECT COUNT(DISTINCT user_email) AS n FROM conversations WHERE MONTH(created_at)=%s AND YEAR(created_at)=%s", (m, y))["n"],
            "total_conversations":
                db_fetchone("SELECT COUNT(*) AS n FROM conversations")["n"],
            "conversations_this_month":
                db_fetchone("SELECT COUNT(*) AS n FROM conversations WHERE MONTH(created_at)=%s AND YEAR(created_at)=%s", (m, y))["n"],
            "total_messages":
                db_fetchone("SELECT COUNT(*) AS n FROM messages")["n"],
            "messages_this_month":
                db_fetchone("SELECT COUNT(*) AS n FROM messages WHERE MONTH(created_at)=%s AND YEAR(created_at)=%s", (m, y))["n"],
        }
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ══════════════════════════════════════════════════════════════
#  2.  /admin/recent_books  —  آخر الكتب المضافة
# ══════════════════════════════════════════════════════════════
@app.route('/admin/recent_books')
def admin_recent_books():
    try:
        limit = int(request.args.get('limit', 4))
        rows  = db_fetchall(
            "SELECT id, titre, category, disponible, created_at "
            "FROM book ORDER BY created_at DESC LIMIT %s", (limit,)
        )
        return jsonify(fmt_dates(rows))
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ══════════════════════════════════════════════════════════════
#  3.  /admin/recent_conversations  —  أحدث المحادثات
# ══════════════════════════════════════════════════════════════
@app.route('/admin/recent_conversations')
def admin_recent_conversations():
    try:
        limit = int(request.args.get('limit', 5))
        rows  = db_fetchall(
            """
            SELECT c.id, c.user_email, c.title, c.created_at, c.updated_at,
                   COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
            LIMIT %s
            """, (limit,)
        )
        return jsonify(fmt_dates(rows))
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ══════════════════════════════════════════════════════════════
#  4.  /admin/categories  —  توزيع التصنيفات
# ══════════════════════════════════════════════════════════════
@app.route('/admin/categories')
def admin_categories():
    try:
        total = db_fetchone("SELECT COUNT(*) AS n FROM book")["n"] or 1
        rows  = db_fetchall(
            """
            SELECT IFNULL(category,'غير مصنّف') AS category,
                   COUNT(*) AS count,
                   ROUND(COUNT(*)*100.0/%s, 1) AS pct
            FROM book GROUP BY category ORDER BY count DESC
            """, (total,)
        )
        return jsonify(rows)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ══════════════════════════════════════════════════════════════
#  5.  /admin/books  GET  —  قائمة الكتب
#      /admin/books  POST —  إضافة كتاب
# ══════════════════════════════════════════════════════════════
@app.route('/admin/books', methods=['GET', 'POST'])
def admin_books():
    if request.method == 'GET':
        try:
            page   = max(1, int(request.args.get('page', 1)))
            limit  = max(1, int(request.args.get('limit', 20)))
            offset = (page - 1) * limit
            total  = db_fetchone("SELECT COUNT(*) AS n FROM book")["n"]
            rows   = db_fetchall(
                "SELECT * FROM book ORDER BY created_at DESC LIMIT %s OFFSET %s",
                (limit, offset)
            )
            return jsonify({
                "data":  fmt_dates(rows),
                "total": total,
                "page":  page,
                "pages": -(-total // limit)
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
 
    # POST — إضافة كتاب
    try:
        body     = request.get_json(force=True)
        titre    = (body.get('titre') or '').strip()
        category = (body.get('category') or '').strip() or None
        disponible  = (body.get('disponible') or '').strip() or None
 
        if not titre:
            return jsonify({"error": "titre is required"}), 422
 
        new_id = db_execute(
            "INSERT INTO book (titre, category, disponible) VALUES (%s, %s, %s)",
            (titre, category, disponible)
        )
        return jsonify({"id": new_id, "message": "تمت إضافة الكتاب بنجاح"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ══════════════════════════════════════════════════════════════
#  6.  /admin/books/<id>  DELETE  —  حذف كتاب
# ══════════════════════════════════════════════════════════════
@app.route('/admin/books/<int:book_id>', methods=['DELETE'])
def admin_delete_book(book_id):
    try:
        existing = db_fetchone("SELECT id FROM book WHERE id=%s", (book_id,))
        if not existing:
            return jsonify({"error": "الكتاب غير موجود"}), 404
        db_execute("DELETE FROM book WHERE id=%s", (book_id,))
        return jsonify({"message": "تم حذف الكتاب بنجاح"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ══════════════════════════════════════════════════════════════
#  6b. /admin/books/<id>  PUT  —  تعديل معلومات كتاب
# ══════════════════════════════════════════════════════════════
@app.route('/admin/books/<int:book_id>', methods=['PUT'])
def admin_update_book(book_id):
    try:
        existing = db_fetchone("SELECT id FROM book WHERE id=%s", (book_id,))
        if not existing:
            return jsonify({"error": "الكتاب غير موجود"}), 404

        body      = request.get_json(force=True)
        titre     = (body.get('titre') or '').strip()
        category  = (body.get('category') or '').strip() or None

        if not titre:
            return jsonify({"error": "titre is required"}), 422

        db_execute(
            "UPDATE book SET titre=%s, category=%s WHERE id=%s",
            (titre, category, book_id)
        )
        return jsonify({"message": "تم تعديل الكتاب بنجاح"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ══════════════════════════════════════════════════════════════
#  6c. /admin/books/<id>/summarize  POST  —  توليد ملخص وحفظه
# ══════════════════════════════════════════════════════════════
@app.route('/admin/books/<int:book_id>/summarize', methods=['POST'])
def admin_summarize_book(book_id):
    """توليد ملخص لكتاب من أجزائه المخزنة وحفظه في قاعدة البيانات."""
    try:
        book = db_fetchone("SELECT id, titre, summary FROM book WHERE id=%s", (book_id,))
        if not book:
            return jsonify({"error": "الكتاب غير موجود"}), 404

        chunks = get_book_chunks(book_id, limit=15)
        if not chunks:
            return jsonify({"error": "لا توجد أجزاء نصية لهذا الكتاب. يرجى رفع ملف PDF أو DOCX أولاً."}), 422

        full_text = "\n\n".join(
            chunk["chunk_text"] if isinstance(chunk, dict) else str(chunk)
            for chunk in chunks
        )

        body = request.get_json(silent=True) or {}
        lang = body.get("lang", "arabic")

        generated_summary = summarize_with_mistral(
            book["titre"], full_text, len(chunks), lang
        )

        if not generated_summary:
            return jsonify({"error": "فشل توليد الملخص. تأكد من أن Ollama يعمل."}), 502

        db_execute(
            "UPDATE book SET summary=%s WHERE id=%s",
            (generated_summary, book_id)
        )

        return jsonify({
            "success": True,
            "book_id": book_id,
            "summary": generated_summary,
            "message": "تم توليد الملخص وحفظه بنجاح"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ══════════════════════════════════════════════════════════════
#  6d. /admin/books/<id>/summary  GET  —  جلب ملخص كتاب
# ══════════════════════════════════════════════════════════════
@app.route('/admin/books/<int:book_id>/summary', methods=['GET'])
def admin_get_book_summary(book_id):
    """جلب الملخص المخزن لكتاب معين."""
    try:
        book = db_fetchone("SELECT id, titre, summary FROM book WHERE id=%s", (book_id,))
        if not book:
            return jsonify({"error": "الكتاب غير موجود"}), 404

        return jsonify({
            "book_id": book_id,
            "titre": book["titre"],
            "summary": book.get("summary") or None,
            "has_summary": bool(book.get("summary"))
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ══════════════════════════════════════════════════════════════
#  7.  /admin/users  —  قائمة المستخدمين
# ══════════════════════════════════════════════════════════════
@app.route('/admin/users')
def admin_users():
    try:
        rows = db_fetchall(
            """
            SELECT u.id, u.name, u.email, u.role,
                   COUNT(c.id) AS conversations
            FROM users u
            LEFT JOIN conversations c ON c.user_email = u.email
            GROUP BY u.id ORDER BY u.id DESC
            """
        )
        return jsonify(rows)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ══════════════════════════════════════════════════════════════
#  8.  /admin/users/<id>/role  PATCH  —  تغيير دور المستخدم
# ══════════════════════════════════════════════════════════════
@app.route('/admin/users/<int:user_id>/role', methods=['PATCH'])
def update_user_role(user_id):
    try:
        body    = request.get_json(force=True)
        new_role = (body.get('role') or '').strip().lower()

        if new_role not in ('admin', 'user'):
            return jsonify({"error": "الدور يجب أن يكون 'admin' أو 'user'"}), 422

        existing = db_fetchone("SELECT id FROM users WHERE id=%s", (user_id,))
        if not existing:
            return jsonify({"error": "المستخدم غير موجود"}), 404

        db_execute("UPDATE users SET role=%s WHERE id=%s", (new_role, user_id))
        return jsonify({"success": True, "user_id": user_id, "role": new_role})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==============================
# تشغيل السيرفر
# ==============================

if __name__ == "__main__":
    total_examples = sum(len(v) for v in data.values())
    print("=" * 55)
    print("🚀  Library Chatbot Server")
    print("🌐  http://localhost:5000")
    print(f"🧠  Context Memory: آخر {MAX_HISTORY} رسالة")
    print(f"🎯  Intents: {len(data)}")
    print(f"📊  Training examples: {total_examples}")
    print("=" * 55)
    app.run(debug=True, host="0.0.0.0", port=5000, threaded=True)
