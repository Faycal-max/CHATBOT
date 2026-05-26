// ══════════════════════════════════════════════════
//  admin.js  —  كل زر يعمل + رفع PDF/DOCX
// ══════════════════════════════════════════════════

// اجعل العنوان يشير مباشرة إلى سيرفر Flask
// ══════════════════════════════════════════════════
//  API_BASE — رابط سيرفر Flask
// ══════════════════════════════════════════════════
// ⚠️ Flask يعمل دائماً على البورت 5000
// ⚠️ Live Server يعمل على البورت 5500
// ⚠️ يجب أن يشير API_BASE دائماً إلى Flask (5000)
// ──────────────────────────────────────────────────
let API_BASE = (() => {
  // 1. إذا كان المستخدم حدد قاعدة API يدوياً في الإعدادات
  const saved = localStorage.getItem('api_base');
  if (saved) {
    console.log('[API] Using saved API_BASE from localStorage:', saved);
    return saved;
  }

  // 2. إذا كانت الصفحة تعمل مباشرة من Flask (نفس البورت 5000)
  if (window.location.port === '5000' || window.location.port === '') {
    console.log('[API] Same origin detected:', window.location.origin);
    return window.location.origin;
  }

  // 3. إذا كانت الصفحة تعمل من Live Server (5500) أو أي بورت آخر
  // Flask API دائماً على 5000
  console.log('[API] Live Server detected, using Flask default:', 'http://127.0.0.1:5000');
  return 'http://127.0.0.1:5000';
})();
// ══════════════════════════════════════════════════
//  اختبار الاتصال بالـ API
// ══════════════════════════════════════════════════
async function testApiConnection() {
  try {
    console.log('[API Test] Testing connection to:', API_BASE);
    const res = await fetch(`${API_BASE}/admin/stats`, { method: 'GET' });
    if (res.ok) {
      console.log('[API Test] ✅ Connection successful!');
      return true;
    } else {
      console.error('[API Test] ❌ HTTP', res.status, await res.text());
      return false;
    }
  } catch (err) {
    console.error('[API Test] ❌ Connection failed:', err.message);
    console.error('[API Test] Make sure Flask is running on:', API_BASE);
    return false;
  }
}


const CAT_COLORS = ['#3b82f6','#378add','#ef9f27','#d4537e','#888780','#a78bfa','#fb923c','#60a5fa'];
const BOOK_COLORS = [
  'linear-gradient(135deg,#3b82f6,#1a3fa0)',
  'linear-gradient(135deg,#378add,#185fa5)',
  'linear-gradient(135deg,#d4537e,#72243e)',
  'linear-gradient(135deg,#ef9f27,#854f0b)',
  'linear-gradient(135deg,#a78bfa,#7c3aed)',
  'linear-gradient(135deg,#fb923c,#c2410c)',
];
const BOOK_EMOJIS = ['💻','📊','🧠','📝','📖','🔬','📐','🌍'];

// ══════════════════════════════════════════════════
//  INIT
// ══════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', async () => {

  // ══════════════════════════════════════════════════
  //  حماية الصفحة — يجب أن يكون المستخدم Admin
  // ══════════════════════════════════════════════════
  const savedUser = localStorage.getItem('utmb_current_user');
  let adminUser = null;
  try { adminUser = savedUser ? JSON.parse(savedUser) : null; } catch(e) {}

  if (!adminUser || adminUser.role !== 'admin') {
    // غير مخوّل → أعد التوجيه لصفحة الشات
    window.location.href = 'index.html';
    return;
  }

  // عرض اسم الأدمن في الـ sidebar وتوبار
  const adminNameEls = document.querySelectorAll('.admin-name');
  adminNameEls.forEach(el => el.textContent = adminUser.name || 'مدير النظام');
  const topbarUserBtn = document.getElementById('topbarUser');
  if (topbarUserBtn) topbarUserBtn.innerHTML = `<i class="ti ti-user-circle"></i> مرحباً، ${adminUser.name || 'مدير النظام'}`;

  // ══════════════════════════════════════════════════
  //  Init بقية الصفحة
  // ══════════════════════════════════════════════════
  initNav();
  initLogout();
  initRefresh();
  initUploadPage();
  initSettingsPage();
  initGlobalUpload();

  // ══════════════════════════════════════════════════
  //  اختبار الاتصال بالـ API
  // ══════════════════════════════════════════════════
  console.log('[Admin] Testing API connection...');
  const apiOk = await testApiConnection();
  if (!apiOk) {
    showToast('⚠️ لا يمكن الاتصال بسيرفر Flask — تأكد من تشغيله على ' + API_BASE, 'error');
  }

  // تحميل الصفحة الرئيسية
  showPage('dashboard');
});

// ══════════════════════════════════════════════════
//  NAVIGATION — كل nav-item يفتح صفحة حقيقية
// ══════════════════════════════════════════════════
const PAGES = ['dashboard','books','users','conversations','categories','upload','stats','settings'];

function showPage(name) {
  PAGES.forEach(p => {
    const el = document.getElementById('page-' + p);
    if (el) el.style.display = (p === name) ? '' : 'none';
  });

  // عنوان التوبار
  const titles = {
    dashboard: 'لوحة التحكم', books: 'الكتب', users: 'المستخدمون',
    conversations: 'المحادثات', categories: 'التصنيفات',
    upload: 'رفع كتاب', stats: 'الإحصائيات', settings: 'الإعدادات'
  };
  document.getElementById('topbarTitle').textContent = titles[name] || name;

  // تحميل البيانات حسب الصفحة
  if (name === 'dashboard')     { loadStats(); loadRecentBooks(); loadRecentConversations(); loadCategories(); }
  if (name === 'books')         loadAllBooks();
  if (name === 'users')         loadUsers();
  if (name === 'conversations') loadAllConversations();
  if (name === 'categories')    loadCategoriesTable();
  if (name === 'stats')         loadStatsDetail();
}

function initNav() {
  document.querySelectorAll('.nav-item').forEach(item => {
    // ═══════════════════════════════════════════════════════
    //  معالجة زر "صفحة الشات" — توجيه مباشر لـ index.html
    // ═══════════════════════════════════════════════════════
    if (item.id === 'gotoChatBtn') {
      item.addEventListener('click', e => {
        e.preventDefault();
        window.location.href = 'index.html';
      });
      return; // انتقل للعنصر التالي
    }

    // تجاهل العناصر التي ليس لها صفحة (dataset.page)
    if (!item.dataset.page) return;

    item.addEventListener('click', e => {
      e.preventDefault();
      document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
      item.classList.add('active');
      const page = item.dataset.page;
      if (page) showPage(page);
    });
  });

  // زر "عرض الكل" للمحادثات
  document.getElementById('viewAllConvBtn')?.addEventListener('click', () => {
    navTo('conversations');
  });

  // زر "رفع كتاب" في صفحة الكتب
  document.getElementById('uploadFromBooksBtn')?.addEventListener('click', () => navTo('upload'));
}

function navTo(page) {
  document.querySelectorAll('.nav-item').forEach(i => {
    i.classList.toggle('active', i.dataset.page === page);
  });
  showPage(page);
}

// ══════════════════════════════════════════════════
//  LOGOUT
// ══════════════════════════════════════════════════
function initLogout() {
  document.getElementById('logoutBtn')?.addEventListener('click', () => {
    if (confirm('هل تريد تسجيل الخروج؟')) {
      localStorage.removeItem('utmb_current_user');
      window.location.href = 'index.html';
    }
  });
}

// ══════════════════════════════════════════════════
//  REFRESH
// ══════════════════════════════════════════════════
function initRefresh() {
  document.getElementById('refreshBtn')?.addEventListener('click', () => {
    const active = document.querySelector('.nav-item.active')?.dataset.page || 'dashboard';
    showPage(active);
  });
}

// ══════════════════════════════════════════════════
//  SETTINGS
// ══════════════════════════════════════════════════
function initSettingsPage() {
  const input = document.getElementById('settingsApiBase');
  const msg = document.getElementById('settingsMsg');

  if (input) {
    input.value = API_BASE;
    // إضافة توضيح للمستخدم
    input.placeholder = 'مثال: http://127.0.0.1:5000';
  }

  document.getElementById('saveSettingsBtn')?.addEventListener('click', () => {
    const newBase = document.getElementById('settingsApiBase').value.trim();
    if (!newBase) {
      if (msg) msg.textContent = '❌ الرابط لا يمكن أن يكون فارغاً';
      return;
    }

    // التحقق من صحة الرابط
    try {
      new URL(newBase);
    } catch (e) {
      if (msg) msg.textContent = '❌ صيغة الرابط غير صحيحة';
      return;
    }

    API_BASE = newBase;
    localStorage.setItem('api_base', API_BASE);
    if (msg) {
      msg.textContent = '✅ تم الحفظ — جاري تحديث الصفحة...';
      msg.style.color = '#1a3fa0';
    }

    // إعادة تحميل الصفحة لتطبيق التغييرات
    setTimeout(() => {
      const active = document.querySelector('.nav-item.active')?.dataset.page || 'dashboard';
      showPage(active);
      if (msg) msg.textContent = '';
    }, 800);
  });
}

// ══════════════════════════════════════════════════
//  HELPERS
// ══════════════════════════════════════════════════
async function apiFetch(path, params = {}) {
  const base = API_BASE || window.location.origin;
  const fullPath = path.startsWith('/') ? path : '/' + path;
  const url = new URL(fullPath, base);
  Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
  const res = await fetch(url);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

function fmt(n)  { return Number(n ?? 0).toLocaleString('ar-DZ'); }
function shortDate(iso) { return iso ? String(iso).split(' ')[0] : '—'; }
function escHtml(str) {
  const d = document.createElement('div');
  d.textContent = String(str ?? '');
  return d.innerHTML;
}
function fmtSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1048576) return (bytes/1024).toFixed(1) + ' KB';
  return (bytes/1048576).toFixed(1) + ' MB';
}

// ══════════════════════════════════════════════════
//  1. STAT CARDS
// ══════════════════════════════════════════════════
async function loadStats() {
  try {
    console.log('[loadStats] Fetching stats from:', API_BASE + '/admin/stats');
    const d = await apiFetch('/admin/stats');
    console.log('[loadStats] Data received:', d);

    // التحقق من وجود البطاقات قبل محاولة التعبئة
    const cards = document.querySelectorAll('#page-dashboard .stat-card');
    if (cards.length === 0) {
      console.warn('[loadStats] لا توجد بطاقات إحصائيات في الصفحة');
      return;
    }

    if (cards[0]) setCard(0, d.total_books,        `+${d.books_this_month || 0} هذا الشهر`,         true);
    if (cards[1]) setCard(1, d.total_users,         `${d.active_users || 0} نشطون هذا الشهر`,        true);
    if (cards[2]) setCard(2, d.total_conversations, `+${d.conversations_this_month || 0} هذا الشهر`, true);
    if (cards[3]) setCard(3, d.total_messages,      `+${d.messages_this_month || 0} هذا الشهر`,      true);

    updateBadge('الكتب',      d.total_books);
    updateBadge('المستخدمون', d.total_users);
    updateBadge('المحادثات',  d.total_conversations);
  } catch (err) {
    console.error('[loadStats] خطأ:', err);
    console.error('[loadStats] تأكد من أن Flask يعمل على:', API_BASE);
    showToast('تعذّر جلب الإحصائيات: ' + err.message + ' — تأكد من تشغيل Flask', 'error');
  }
}

function setCard(index, num, trendText, isUp) {
  const card = document.querySelectorAll('#page-dashboard .stat-card')[index];
  if (!card) return;
  card.querySelector('.stat-num').textContent = fmt(num);
  const trend = card.querySelector('.stat-trend');
  if (trend) {
    trend.className = `stat-trend ${isUp ? 'up' : 'down'}`;
    trend.innerHTML = `<i class="ti ti-trending-${isUp ? 'up' : 'down'}"></i> ${trendText}`;
  }
}

function updateBadge(label, count) {
  document.querySelectorAll('.nav-item').forEach(item => {
    if (item.textContent.trim().includes(label)) {
      const b = item.querySelector('.nav-badge');
      if (b) b.textContent = fmt(count);
    }
  });
}

// ══════════════════════════════════════════════════
//  2. RECENT BOOKS
// ══════════════════════════════════════════════════
async function loadRecentBooks() {
  const grid = document.getElementById('booksGrid');
  if (!grid) return;
  try {
    const books = await apiFetch('/admin/recent_books', { limit: 4 });
    renderBooksGrid(grid, books);
  } catch (err) {
    grid.innerHTML = `<p style="color:#e53e3e;font-size:12px;grid-column:1/-1">خطأ: ${escHtml(err.message)}</p>`;
  }
}

function renderBooksGrid(grid, books) {
  grid.innerHTML = '';
  if (!books.length) {
    grid.innerHTML = '<p style="color:#aaa;font-size:12px;grid-column:1/-1;text-align:center">لا توجد كتب بعد</p>';
    return;
  }
  books.forEach((b, i) => {
    grid.insertAdjacentHTML('beforeend', `
      <div class="book-card" data-id="${b.id}">
        <div class="book-cover" style="background:${BOOK_COLORS[i % BOOK_COLORS.length]}">${BOOK_EMOJIS[i % BOOK_EMOJIS.length]}</div>
        <div class="book-title" title="${escHtml(b.titre)}">${escHtml(b.titre || 'بدون عنوان')}</div>
        <div class="book-date">${shortDate(b.created_at)}</div>
      </div>
    `);
  });
}

// ══════════════════════════════════════════════════
//  3. RECENT CONVERSATIONS
// ══════════════════════════════════════════════════
async function loadRecentConversations() {
  const tbody = document.getElementById('convTableBody');
  if (!tbody) return;
  try {
    const convs = await apiFetch('/admin/recent_conversations', { limit: 5 });
    tbody.innerHTML = '';
    if (!convs.length) {
      tbody.innerHTML = '<tr><td colspan="4" style="color:#aaa;text-align:center;padding:16px">لا توجد بيانات</td></tr>';
      return;
    }
    convs.forEach(c => {
      const email   = c.user_email ? c.user_email.split('@')[0] : '—';
      const msgs    = c.message_count || 0;
      const pillCls = msgs > 10 ? 'sp-active' : msgs > 0 ? 'sp-returned' : 'sp-late';
      const pillTxt = msgs > 10 ? 'نشطة' : msgs > 0 ? 'عادية' : 'فارغة';
      tbody.insertAdjacentHTML('beforeend', `
        <tr>
          <td><div class="book-name">${escHtml(c.title || 'محادثة جديدة')}</div></td>
          <td><div class="user-name">${escHtml(email)}</div></td>
          <td style="color:#aaa;font-size:11.5px">${shortDate(c.updated_at || c.created_at)}</td>
          <td><span class="status-pill ${pillCls}">${pillTxt}</span></td>
        </tr>
      `);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="4" style="color:#e53e3e;padding:12px">خطأ: ${escHtml(err.message)}</td></tr>`;
  }
}

// ══════════════════════════════════════════════════
//  4. DONUT CATEGORIES
// ══════════════════════════════════════════════════
async function loadCategories() {
  try {
    const cats = await apiFetch('/admin/categories');
    if (!cats?.length) return;
    const legend = document.querySelector('#page-dashboard .legend');
    if (legend) {
      legend.innerHTML = '';
      cats.slice(0, 8).forEach((c, i) => {
        legend.insertAdjacentHTML('beforeend', `
          <div class="legend-row">
            <div class="l-dot" style="background:${CAT_COLORS[i % CAT_COLORS.length]}"></div>
            <div class="l-name">${escHtml(c.category)}</div>
            <div class="l-pct">${c.pct}%</div>
          </div>`);
      });
    }
    const svg = document.querySelector('#page-dashboard .donut-svg');
    if (!svg) return;
    const circ = 2 * Math.PI * 38;
    let offset = 0;
    svg.querySelectorAll('circle:not(:first-child)').forEach(s => s.remove());
    cats.slice(0, 8).forEach((c, i) => {
      const len = (c.pct / 100) * circ;
      const el  = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      el.setAttribute('cx', 50); el.setAttribute('cy', 50); el.setAttribute('r', 38);
      el.setAttribute('fill', 'none');
      el.setAttribute('stroke', CAT_COLORS[i % CAT_COLORS.length]);
      el.setAttribute('stroke-width', '16');
      el.setAttribute('stroke-dasharray', `${len.toFixed(1)} ${circ.toFixed(1)}`);
      el.setAttribute('stroke-dashoffset', `-${offset.toFixed(1)}`);
      el.setAttribute('transform', 'rotate(-90 50 50)');
      svg.appendChild(el);
      offset += len;
    });
  } catch (err) { console.error('loadCategories:', err); }
}

// ══════════════════════════════════════════════════
//  5. ALL BOOKS PAGE
// ══════════════════════════════════════════════════
async function loadAllBooks() {
  const tbody = document.querySelector('#allBooksTable tbody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#aaa;padding:20px">جارٍ التحميل...</td></tr>';
  try {
    const res = await apiFetch('/admin/books', { limit: 50 });
    const books = res.data || res;
    tbody.innerHTML = '';
    if (!books.length) {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#aaa;padding:20px">لا توجد كتب</td></tr>';
      return;
    }
    books.forEach((b, i) => {
      const hasSummary = b.summary && b.summary.trim().length > 0;
      const summaryBadge = hasSummary
        ? `<span class="summary-badge summary-badge--done" onclick="openSummaryModal(${b.id}, '${escHtml(b.titre||'')}')"><i class="ti ti-check"></i> موجود</span>`
        : `<span class="summary-badge summary-badge--none" onclick="openSummaryModal(${b.id}, '${escHtml(b.titre||'')}')"><i class="ti ti-alert-circle"></i> غير موجود</span>`;
      tbody.insertAdjacentHTML('beforeend', `
        <tr>
          <td style="color:#aaa;font-size:11px">${i + 1}</td>
          <td><div class="book-name">${escHtml(b.titre)}</div></td>
          <td style="color:#666;font-size:12px">${escHtml(b.category || '—')}</td>
          <td style="color:#aaa;font-size:11.5px">${shortDate(b.created_at)}</td>
          <td>${summaryBadge}</td>
          <td style="display:flex;gap:6px;align-items:center">
            <button onclick="openSummaryModal(${b.id}, '${escHtml(b.titre||'')}')"
              style="background:#f0fdf4;border:1px solid #86efac;color:#166534;
                     padding:4px 12px;border-radius:20px;font-size:11px;cursor:pointer;font-family:inherit;
                     display:inline-flex;align-items:center;gap:4px;transition:all .13s"
              onmouseover="this.style.background='#dcfce7'"
              onmouseout="this.style.background='#f0fdf4'">
              <i class="ti ti-file-text"></i> تلخيص
            </button>
            <button onclick="openEditModal(${b.id}, '${escHtml(b.titre||'')}', '${escHtml(b.category||'')}')"
              style="background:#f0f6ff;border:1px solid #378add30;color:#185fa5;
                     padding:4px 12px;border-radius:20px;font-size:11px;cursor:pointer;font-family:inherit;
                     display:inline-flex;align-items:center;gap:4px;transition:all .13s"
              onmouseover="this.style.background='#dbeafe'"
              onmouseout="this.style.background='#f0f6ff'">
              <i class="ti ti-pencil"></i> تعديل
            </button>
            <button onclick="deleteBook(${b.id}, this)"
              style="background:#fff0f0;border:1px solid #fca5a5;color:#a32d2d;
                     padding:4px 12px;border-radius:20px;font-size:11px;cursor:pointer;font-family:inherit">
              <i class="ti ti-trash"></i> حذف
            </button>
          </td>
        </tr>
      `);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" style="color:#e53e3e;padding:12px">خطأ: ${escHtml(err.message)}</td></tr>`;
  }
}

async function deleteBook(id, btn) {
  if (!confirm('هل تريد حذف هذا الكتاب؟')) return;
  btn.disabled = true;
  btn.textContent = '...';
  try {
    const res = await fetch(`${API_BASE || window.location.origin}/admin/books/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error((await res.json()).error || 'فشل الحذف');
    btn.closest('tr').remove();
    showToast('تم حذف الكتاب', 'success');
    loadStats();
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = '<i class="ti ti-trash"></i> حذف';
    showToast('خطأ: ' + err.message, 'error');
  }
}

// ══════════════════════════════════════════════════
//  5b. EDIT BOOK MODAL
// ══════════════════════════════════════════════════
function openEditModal(id, titre, category) {
  document.getElementById('editBookId').value       = id;
  document.getElementById('editBookTitre').value    = titre || '';
  document.getElementById('editBookCategory').value = category || '';
  document.getElementById('editBookModal').style.display = 'flex';
}

function closeEditModal() {
  document.getElementById('editBookModal').style.display = 'none';
}

async function saveBookEdit() {
  const id       = document.getElementById('editBookId').value;
  const titre    = document.getElementById('editBookTitre').value.trim();
  const category = document.getElementById('editBookCategory').value.trim();
  const saveBtn  = document.getElementById('saveEditBtn');

  if (!titre) {
    showToast('⚠️ عنوان الكتاب مطلوب', 'error');
    return;
  }

  saveBtn.disabled  = true;
  saveBtn.innerHTML = '<div class="spinner" style="width:14px;height:14px;border-width:2px"></div> جارٍ الحفظ...';

  try {
    const res = await fetch(`${API_BASE || window.location.origin}/admin/books/${id}`, {
      method:  'PUT',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ titre, category })
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || 'فشل التعديل');

    closeEditModal();
    showToast('✅ تم تعديل الكتاب بنجاح');
    loadAllBooks();
    loadStats();
  } catch (err) {
    showToast('❌ خطأ: ' + err.message, 'error');
  } finally {
    saveBtn.disabled  = false;
    saveBtn.innerHTML = '<i class="ti ti-device-floppy"></i> حفظ التعديلات';
  }
}

// ══════════════════════════════════════════════════
//  5c. SUMMARY MODAL
// ══════════════════════════════════════════════════
async function openSummaryModal(bookId, titre) {
  document.getElementById('summaryBookId').value = bookId;
  document.getElementById('summaryBookTitle').textContent = titre || '—';
  document.getElementById('summaryContent').innerHTML = '<p style="color:#aaa;text-align:center;padding:20px">جارٍ التحميل...</p>';
  document.getElementById('summaryLoading').style.display = 'none';
  document.getElementById('generateSummaryBtn').disabled = false;
  document.getElementById('generateSummaryBtn').innerHTML = '<i class="ti ti-sparkles"></i> توليد ملخص';
  document.getElementById('summaryModal').style.display = 'flex';

  try {
    const res = await fetch(`${API_BASE || window.location.origin}/admin/books/${bookId}/summary`);
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || 'فشل جلب الملخص');

    if (json.has_summary && json.summary) {
      document.getElementById('summaryContent').innerHTML =
        `<div class="summary-text">${escHtml(json.summary).replace(/\n/g, '<br>')}</div>`;
      document.getElementById('generateSummaryBtn').innerHTML = '<i class="ti ti-refresh"></i> إعادة التوليد';
    } else {
      document.getElementById('summaryContent').innerHTML =
        '<p style="color:#aaa;text-align:center;padding:20px">لا يوجد ملخص بعد. اضغط على "توليد ملخص" لإنشاء ملخص تلقائي.</p>';
    }
  } catch (err) {
    document.getElementById('summaryContent').innerHTML =
      `<p style="color:#e53e3e;text-align:center;padding:20px">خطأ: ${escHtml(err.message)}</p>`;
  }
}

function closeSummaryModal() {
  document.getElementById('summaryModal').style.display = 'none';
}

async function generateSummary() {
  const bookId = document.getElementById('summaryBookId').value;
  const btn = document.getElementById('generateSummaryBtn');

  btn.disabled = true;
  btn.innerHTML = '<div class="spinner" style="width:14px;height:14px;border-width:2px"></div> جارٍ التوليد...';
  document.getElementById('summaryContent').style.display = 'none';
  document.getElementById('summaryLoading').style.display = 'block';

  try {
    const res = await fetch(`${API_BASE || window.location.origin}/admin/books/${bookId}/summarize`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lang: 'arabic' })
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || 'فشل توليد الملخص');

    document.getElementById('summaryContent').innerHTML =
      `<div class="summary-text">${escHtml(json.summary).replace(/\n/g, '<br>')}</div>`;
    document.getElementById('summaryContent').style.display = 'block';
    document.getElementById('summaryLoading').style.display = 'none';

    btn.innerHTML = '<i class="ti ti-refresh"></i> إعادة التوليد';
    showToast('تم توليد الملخص وحفظه بنجاح');
    loadAllBooks();
  } catch (err) {
    document.getElementById('summaryContent').innerHTML =
      `<p style="color:#e53e3e;text-align:center;padding:20px">خطأ: ${escHtml(err.message)}</p>`;
    document.getElementById('summaryContent').style.display = 'block';
    document.getElementById('summaryLoading').style.display = 'none';
    showToast('خطأ: ' + err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

// ══════════════════════════════════════════════════
//  6. USERS PAGE
// ══════════════════════════════════════════════════
async function loadUsers() {
  const tbody = document.querySelector('#usersTable tbody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#aaa;padding:20px">جارٍ التحميل...</td></tr>';
  try {
    const users = await apiFetch('/admin/users');
    tbody.innerHTML = '';
    if (!users.length) {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#aaa;padding:20px">لا يوجد مستخدمون</td></tr>';
      return;
    }
    users.forEach((u, i) => {
      const isAdmin  = (u.role || '').toLowerCase() === 'admin';
      const rolePill = isAdmin
        ? `<span class="status-pill sp-active" style="background:rgba(37,99,235,.13);color:#1a3fa0">🛡️ Admin</span>`
        : `<span class="status-pill sp-returned" style="background:rgba(55,138,221,.12);color:#185fa5">👤 User</span>`;

      tbody.insertAdjacentHTML('beforeend', `
        <tr>
          <td style="color:#aaa;font-size:11px">${i + 1}</td>
          <td><div class="book-name">${escHtml(u.name || '—')}</div></td>
          <td style="color:#666;font-size:12px">${escHtml(u.email || '—')}</td>
          <td>${rolePill}</td>
          <td style="text-align:center"><span class="status-pill sp-active">${fmt(u.conversations)}</span></td>
          <td>
            <button
              onclick="openRoleModal(${u.id}, '${escHtml(u.name||'')}', '${escHtml(u.email||'')}', '${escHtml(u.role||'user')}')"
              style="background:#f0f6ff;border:1px solid #378add30;color:#185fa5;
                     padding:4px 12px;border-radius:20px;font-size:11px;cursor:pointer;font-family:inherit;
                     display:inline-flex;align-items:center;gap:4px;transition:all .13s"
              onmouseover="this.style.background='#dbeafe'"
              onmouseout="this.style.background='#f0f6ff'">
              <i class="ti ti-shield"></i> تغيير الدور
            </button>
          </td>
        </tr>
      `);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" style="color:#e53e3e;padding:12px">خطأ: ${escHtml(err.message)}</td></tr>`;
  }
}

// ══════════════════════════════════════════════════
//  ROLE MODAL
// ══════════════════════════════════════════════════
function openRoleModal(id, name, email, currentRole) {
  document.getElementById('roleUserId').value     = id;
  document.getElementById('roleUserName').textContent  = name || '—';
  document.getElementById('roleUserEmail').textContent = email || '—';

  const isAdmin = (currentRole || '').toLowerCase() === 'admin';
  document.getElementById('roleCurrentBadge').innerHTML = isAdmin
    ? `<span class="status-pill sp-active" style="background:rgba(37,99,235,.13);color:#1a3fa0">🛡️ Admin</span>`
    : `<span class="status-pill sp-returned" style="background:rgba(55,138,221,.12);color:#185fa5">👤 User</span>`;

  document.getElementById('roleSelect').value = isAdmin ? 'admin' : 'user';
  document.getElementById('changeRoleModal').style.display = 'flex';
}

function closeRoleModal() {
  document.getElementById('changeRoleModal').style.display = 'none';
}

async function saveUserRole() {
  const id       = document.getElementById('roleUserId').value;
  const newRole  = document.getElementById('roleSelect').value;
  const saveBtn  = document.getElementById('saveRoleBtn');

  saveBtn.disabled  = true;
  saveBtn.innerHTML = '<div class="spinner" style="width:14px;height:14px;border-width:2px"></div> جارٍ الحفظ...';

  try {
    const res = await fetch(`${API_BASE || window.location.origin}/admin/users/${id}/role`, {
      method:  'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ role: newRole })
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || 'فشل التحديث');

    closeRoleModal();
    showToast(`✅ تم تغيير الدور إلى "${newRole}" بنجاح`);
    loadUsers(); // تحديث الجدول
  } catch (err) {
    showToast('❌ خطأ: ' + err.message, 'error');
  } finally {
    saveBtn.disabled  = false;
    saveBtn.innerHTML = '<i class="ti ti-device-floppy"></i> حفظ التغيير';
  }
}

// ══════════════════════════════════════════════════
//  7. ALL CONVERSATIONS PAGE
// ══════════════════════════════════════════════════
async function loadAllConversations() {
  const tbody = document.querySelector('#allConvTable tbody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#aaa;padding:20px">جارٍ التحميل...</td></tr>';
  try {
    const convs = await apiFetch('/admin/recent_conversations', { limit: 100 });
    tbody.innerHTML = '';
    if (!convs.length) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#aaa;padding:20px">لا توجد محادثات</td></tr>';
      return;
    }
    convs.forEach((c, i) => {
      const email = c.user_email ? c.user_email.split('@')[0] : '—';
      tbody.insertAdjacentHTML('beforeend', `
        <tr>
          <td style="color:#aaa;font-size:11px">${i + 1}</td>
          <td><div class="book-name">${escHtml(c.title || 'محادثة جديدة')}</div></td>
          <td><div class="user-name">${escHtml(email)}</div></td>
          <td style="text-align:center"><span class="status-pill sp-active">${fmt(c.message_count || 0)}</span></td>
          <td style="color:#aaa;font-size:11.5px">${shortDate(c.updated_at || c.created_at)}</td>
        </tr>
      `);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" style="color:#e53e3e;padding:12px">خطأ: ${escHtml(err.message)}</td></tr>`;
  }
}

// ══════════════════════════════════════════════════
//  8. CATEGORIES TABLE
// ══════════════════════════════════════════════════
async function loadCategoriesTable() {
  const tbody = document.querySelector('#catsTable tbody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;color:#aaa;padding:20px">جارٍ التحميل...</td></tr>';
  try {
    const cats = await apiFetch('/admin/categories');
    tbody.innerHTML = '';
    cats.forEach((c, i) => {
      tbody.insertAdjacentHTML('beforeend', `
        <tr>
          <td>
            <div style="display:flex;align-items:center;gap:8px">
              <div style="width:10px;height:10px;border-radius:50%;background:${CAT_COLORS[i % CAT_COLORS.length]}"></div>
              <div class="book-name">${escHtml(c.category)}</div>
            </div>
          </td>
          <td style="color:#555">${fmt(c.count)}</td>
          <td>
            <div style="display:flex;align-items:center;gap:8px">
              <div style="flex:1;background:#f0f0f0;border-radius:4px;height:6px;overflow:hidden">
                <div style="height:100%;background:${CAT_COLORS[i % CAT_COLORS.length]};width:${c.pct}%"></div>
              </div>
              <span style="font-size:12px;color:#555;width:36px">${c.pct}%</span>
            </div>
          </td>
        </tr>
      `);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="3" style="color:#e53e3e;padding:12px">خطأ: ${escHtml(err.message)}</td></tr>`;
  }
}

// ══════════════════════════════════════════════════
//  9. STATS DETAIL PAGE
// ══════════════════════════════════════════════════
async function loadStatsDetail() {
  const grid = document.getElementById('statsDetailGrid');
  if (!grid) return;
  try {
    const d = await apiFetch('/admin/stats');
    const items = [
      { label:'إجمالي الكتب',       val: d.total_books,           icon:'ti-book',        cls:'si-green' },
      { label:'كتب هذا الشهر',      val: d.books_this_month,      icon:'ti-book-upload',  cls:'si-green' },
      { label:'إجمالي المستخدمين',  val: d.total_users,           icon:'ti-users',        cls:'si-blue'  },
      { label:'نشطون هذا الشهر',    val: d.active_users,          icon:'ti-user-check',   cls:'si-blue'  },
      { label:'إجمالي المحادثات',   val: d.total_conversations,   icon:'ti-message',      cls:'si-amber' },
      { label:'محادثات هذا الشهر',  val: d.conversations_this_month, icon:'ti-message-plus', cls:'si-amber' },
      { label:'إجمالي الرسائل',     val: d.total_messages,        icon:'ti-messages',     cls:'si-red'   },
      { label:'رسائل هذا الشهر',    val: d.messages_this_month,   icon:'ti-message-2',    cls:'si-red'   },
    ];
    grid.innerHTML = items.map(it => `
      <div class="stat-card">
        <div class="stat-top">
          <div class="stat-label">${it.label}</div>
          <div class="stat-icon ${it.cls}"><i class="ti ${it.icon}"></i></div>
        </div>
        <div class="stat-num">${fmt(it.val)}</div>
      </div>`).join('');
  } catch (err) {
    grid.innerHTML = `<p style="color:#e53e3e">${escHtml(err.message)}</p>`;
  }
}

// ══════════════════════════════════════════════════
//  10. UPLOAD  — صفحة رفع الملف + الزر في الداشبورد
// ══════════════════════════════════════════════════
let selectedFile = null;

function initUploadPage() {
  const dropZone   = document.getElementById('dropZone');
  const fileInput  = document.getElementById('fileInput');
  const uploadInfo = document.getElementById('uploadInfo');
  const clearBtn   = document.getElementById('clearFileBtn');
  const doUpload   = document.getElementById('doUploadBtn');

  if (!dropZone) return;

  // فتح مربع الاختيار عند الضغط على منطقة الإسقاط
  dropZone.addEventListener('click', () => fileInput.click());

  // Drag & Drop
  dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
  dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
  dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    const f = e.dataTransfer.files[0];
    if (f) setFile(f);
  });

  fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) setFile(fileInput.files[0]);
  });

  clearBtn?.addEventListener('click', clearFile);
  doUpload?.addEventListener('click', doUploadFile);

  // زر "رفع كتاب" في الداشبورد
  document.getElementById('openUploadBtn')?.addEventListener('click', () => navTo('upload'));
}

function initGlobalUpload() {
  // لا يوجد استخدام لـ globalFileInput حالياً لكنه موجود كاحتياط
}

function setFile(file) {
  const allowed = ['application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
  if (!allowed.includes(file.type) && !file.name.match(/\.(pdf|docx)$/i)) {
    showToast('يُقبل فقط PDF أو DOCX', 'error'); return;
  }
  if (file.size > 50 * 1024 * 1024) {
    showToast('حجم الملف يتجاوز 50 MB', 'error'); return;
  }
  selectedFile = file;
  document.getElementById('uploadFileName').textContent = file.name;
  document.getElementById('uploadFileSize').textContent = fmtSize(file.size);
  document.getElementById('uploadInfo').style.display = '';
  document.getElementById('dropZone').style.display   = 'none';
  document.getElementById('uploadResult').style.display = 'none';
}

function clearFile() {
  selectedFile = null;
  document.getElementById('fileInput').value = '';
  document.getElementById('uploadInfo').style.display    = 'none';
  document.getElementById('uploadProgress').style.display = 'none';
  document.getElementById('uploadResult').style.display  = 'none';
  document.getElementById('dropZone').style.display      = '';
}

async function doUploadFile() {
  if (!selectedFile) return;
  const category = document.getElementById('uploadCategory')?.value.trim() || '';

  // إخفاء النموذج وعرض شريط التقدم
  document.getElementById('uploadInfo').style.display     = 'none';
  document.getElementById('uploadProgress').style.display = '';
  const bar        = document.getElementById('progressBar');
  const statusText = document.getElementById('uploadStatusText');
  const resultDiv  = document.getElementById('uploadResult');

  const steps = [
    { pct: 20, msg: '📄 قراءة الملف...' },
    { pct: 50, msg: '🧹 استخراج النص...' },
    { pct: 75, msg: '✂️ تقسيم المحتوى...' },
    { pct: 90, msg: '💾 الحفظ في قاعدة البيانات...' },
  ];

  // تحريك شريط التقدم أثناء الرفع
  let stepIdx = 0;
  const stepInterval = setInterval(() => {
    if (stepIdx < steps.length) {
      bar.style.width = steps[stepIdx].pct + '%';
      statusText.textContent = steps[stepIdx].msg;
      stepIdx++;
    }
  }, 600);

  try {
    const formData = new FormData();
    formData.append('file', selectedFile);
    if (category) formData.append('category', category);

    const res  = await fetch(`${API_BASE || window.location.origin}/admin/upload_book`, {
      method: 'POST',
      body:   formData,
    });
    const json = await res.json();

    clearInterval(stepInterval);
    bar.style.width = '100%';
    statusText.textContent = '✅ اكتملت المعالجة';

    setTimeout(() => {
      document.getElementById('uploadProgress').style.display = 'none';
      resultDiv.style.display = '';

      if (res.ok) {
        resultDiv.innerHTML = `
          <div style="background:#f0fdf9;border:1px solid #a7f3d0;border-radius:8px;padding:16px;direction:rtl">
            <p style="font-weight:600;color:#1a3fa0;margin-bottom:6px">✅ تم حفظ الكتاب بنجاح</p>
            <p style="font-size:12.5px;color:#555">العنوان: <strong>${escHtml(json.titre || selectedFile.name)}</strong></p>
            <p style="font-size:12.5px;color:#555">عدد المقاطع: <strong>${json.chunks || '—'}</strong></p>
            <button onclick="clearFile()" class="btn-add" style="margin-top:12px">
              <i class="ti ti-plus"></i> رفع ملف آخر
            </button>
          </div>`;
        loadStats();
        loadRecentBooks();
      } else {
        resultDiv.innerHTML = `
          <div style="background:#fff0f0;border:1px solid #fca5a5;border-radius:8px;padding:16px">
            <p style="font-weight:600;color:#a32d2d">❌ فشل الرفع</p>
            <p style="font-size:12.5px;color:#555">${escHtml(json.error || 'خطأ غير معروف')}</p>
            <button onclick="clearFile()" style="margin-top:10px;padding:6px 16px;border:1px solid #fca5a5;
              border-radius:20px;background:#fff;color:#a32d2d;cursor:pointer;font-family:inherit;font-size:12px">
              المحاولة مجدداً
            </button>
          </div>`;
      }
    }, 400);

  } catch (err) {
    clearInterval(stepInterval);
    document.getElementById('uploadProgress').style.display = 'none';
    resultDiv.style.display = '';
    resultDiv.innerHTML = `
      <div style="background:#fff0f0;border:1px solid #fca5a5;border-radius:8px;padding:16px">
        <p style="font-weight:600;color:#a32d2d">❌ تعذّر الاتصال بالسيرفر</p>
        <p style="font-size:12px;color:#555">${escHtml(err.message)}</p>
        <button onclick="clearFile()" style="margin-top:10px;padding:6px 16px;border:1px solid #fca5a5;
          border-radius:20px;background:#fff;color:#a32d2d;cursor:pointer;font-family:inherit;font-size:12px">
          المحاولة مجدداً
        </button>
      </div>`;
  }
}

// ══════════════════════════════════════════════════
//  TOAST
// ══════════════════════════════════════════════════
function showToast(msg, type = 'success') {
  document.getElementById('__toast')?.remove();
  const t = document.createElement('div');
  t.id = '__toast';
  const bg  = type === 'error' ? '#fff0f0' : '#f0fdf9';
  const bdr = type === 'error' ? '#fca5a5' : '#a7f3d0';
  const clr = type === 'error' ? '#a32d2d' : '#1a3fa0';
  t.style.cssText = `position:fixed;top:14px;left:50%;transform:translateX(-50%);
    background:${bg};border:1px solid ${bdr};border-radius:8px;
    padding:10px 22px;font-size:13px;color:${clr};z-index:9999;
    box-shadow:0 2px 12px rgba(0,0,0,.1);direction:rtl;white-space:nowrap`;
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 4000);
}