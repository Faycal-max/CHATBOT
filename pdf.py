"""
pdf.py — مساعد استخراج النصوص من ملفات PDF و DOCX
=====================================================
الدوال المُصدَّرة (تُستخدم في app.py):
    • extract_text_from_pdf(path)   → str
    • extract_text_from_word(path)  → str
    • clean_text(text)              → str
    • split_text(text, size=500)    → list[str]

المكتبات المطلوبة:
    pip install pymupdf python-docx
"""

import re
import fitz          # PyMuPDF  — استخراج النص من PDF
from docx import Document  # python-docx — استخراج النص من DOCX


# ══════════════════════════════════════════════════
#  1.  استخراج النص من PDF
# ══════════════════════════════════════════════════

def extract_text_from_pdf(path: str) -> str:
    """
    يفتح ملف PDF ويستخرج النص من جميع صفحاته.

    المعاملات:
        path (str): المسار الكامل لملف PDF.

    يعيد:
        str: النص المُستخرَج، أو سلسلة فارغة عند الفشل.
    """
    text_parts: list[str] = []

    try:
        doc = fitz.open(path)

        for page_num, page in enumerate(doc, start=1):
            try:
                # استخراج النص مع الحفاظ على تخطيط الكتل النصية
                page_text = page.get_text("text")
                if page_text.strip():
                    text_parts.append(page_text)
            except Exception as page_err:
                print(f"[pdf.py] ⚠ خطأ في الصفحة {page_num}: {page_err}")
                continue

        doc.close()

    except Exception as e:
        print(f"[pdf.py] ❌ تعذّر فتح PDF: {e}")

    return "\n".join(text_parts)


# ══════════════════════════════════════════════════
#  2.  استخراج النص من DOCX
# ══════════════════════════════════════════════════

def extract_text_from_word(path: str) -> str:
    """
    يفتح ملف Word (DOCX) ويستخرج النص من جميع فقراته وجداوله.

    المعاملات:
        path (str): المسار الكامل لملف DOCX.

    يعيد:
        str: النص المُستخرَج، أو سلسلة فارغة عند الفشل.
    """
    text_parts: list[str] = []

    try:
        doc = Document(path)

        # ── الفقرات العادية ──────────────────────────
        for para in doc.paragraphs:
            line = para.text.strip()
            if line:
                text_parts.append(line)

        # ── محتوى الجداول ───────────────────────────
        for table in doc.tables:
            for row in table.rows:
                row_text = "  |  ".join(
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                )
                if row_text:
                    text_parts.append(row_text)

    except Exception as e:
        print(f"[pdf.py] ❌ تعذّر فتح DOCX: {e}")

    return "\n".join(text_parts)


# ══════════════════════════════════════════════════
#  3.  تنظيف النص
# ══════════════════════════════════════════════════

# حروف التشكيل العربية (حركات)
_ARABIC_DIACRITICS = re.compile(r'[\u064B-\u065F\u0670]')

# أحرف خاصة لا فائدة منها في سياق التلخيص
_JUNK_CHARS = re.compile(r'[^\w\s\u0600-\u06FF\u0750-\u077F.,،؛؟!?:()\-\'\"/]')

# سطور قصيرة جداً قد تكون رؤوس صفحات أو تذييلات
_SHORT_LINE = re.compile(r'(?m)^.{1,3}$')

# مسافات وأسطر متعددة
_MULTI_SPACE   = re.compile(r'[ \t]{2,}')
_MULTI_NEWLINE = re.compile(r'\n{3,}')


def clean_text(text: str) -> str:
    """
    يُنظّف النص المُستخرَج من PDF/DOCX قبل تقسيمه.

    الخطوات:
        1. إزالة التشكيل العربي
        2. حذف الأحرف غير المرغوبة
        3. حذف السطور القصيرة جداً (رؤوس/تذييلات)
        4. توحيد المسافات والأسطر الفارغة

    يعيد:
        str: النص المُنظَّف.
    """
    if not text:
        return ""

    # 1) إزالة التشكيل
    text = _ARABIC_DIACRITICS.sub("", text)

    # 2) حذف الأحرف غير المرغوبة
    text = _JUNK_CHARS.sub(" ", text)

    # 3) حذف السطور القصيرة جداً
    text = _SHORT_LINE.sub("", text)

    # 4) توحيد المسافات والأسطر
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_NEWLINE.sub("\n\n", text)

    return text.strip()


# ══════════════════════════════════════════════════
#  4.  تقسيم النص إلى أجزاء (Chunks)
# ══════════════════════════════════════════════════

def split_text(text: str, size: int = 500) -> list[str]:
    """
    يقسّم النص الطويل إلى أجزاء (chunks) بحيث لا يتجاوز كل جزء
    العدد المُحدَّد من الأحرف، مع الحفاظ على حدود الجمل.

    المعاملات:
        text (str) : النص المراد تقسيمه.
        size (int) : الحد الأقصى لحجم كل جزء بالأحرف (افتراضي: 500).

    يعيد:
        list[str]: قائمة بالأجزاء غير الفارغة.
    """
    if not text:
        return []

    # تقسيم عند نهايات الجمل (نقطة / تعجب / استفهام عربي وإنجليزي)
    sentences = re.split(r'(?<=[.!?؟])\s+', text)

    chunks: list[str]  = []
    current_chunk: str = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # إذا كانت الجملة وحدها أكبر من الحجم المطلوب → قسّمها بالكلمات
        if len(sentence) > size:
            # أفرغ المخزن الحالي أولاً
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            words    = sentence.split()
            sub_part = ""
            for word in words:
                if len(sub_part) + len(word) + 1 <= size:
                    sub_part += (" " if sub_part else "") + word
                else:
                    if sub_part:
                        chunks.append(sub_part.strip())
                    sub_part = word
            if sub_part:
                chunks.append(sub_part.strip())

        # الجملة تتسع مع المخزن الحالي
        elif len(current_chunk) + len(sentence) + 1 <= size:
            current_chunk += (" " if current_chunk else "") + sentence

        # لا تتسع → احفظ المخزن وابدأ جزءاً جديداً
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = sentence

    # أضف ما تبقى
    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    # تصفية الأجزاء الفارغة أو القصيرة جداً
    return [c for c in chunks if len(c) > 10]


# ══════════════════════════════════════════════════
#  اختبار مبدئي (شغّل الملف مباشرة للتحقق)
# ══════════════════════════════════════════════════

if __name__ == "__main__":
    sample = """
    هذا نص تجريبي يحتوي على عدة جمل. الجملة الأولى هنا.
    الجملة الثانية تأتي بعدها مباشرة! والجملة الثالثة في النهاية؟
    This is an English sentence. Another one follows it!
    """
    cleaned = clean_text(sample)
    parts   = split_text(cleaned, size=80)

    print("=== النص المُنظَّف ===")
    print(cleaned)
    print(f"\n=== الأجزاء ({len(parts)}) ===")
    for i, p in enumerate(parts, 1):
        print(f"[{i}] {p}")