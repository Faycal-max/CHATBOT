// ==================== API ====================
// ══════════════════════════════════════════════════
//  API_BASE — رابط سيرفر Flask
// ══════════════════════════════════════════════════
// ⚠️ Flask يعمل دائماً على البورت 5000
// ⚠️ Live Server يعمل على البورت 5500
// ⚠️ يجب أن يشير API_BASE دائماً إلى Flask (5000)
// ──────────────────────────────────────────────────
const API_BASE_URL = (() => {
  // 1. إذا كان المستخدم حدد قاعدة API يدوياً
  const saved = localStorage.getItem('api_base');
  if (saved) {
    console.log('[API] Using saved base URL:', saved);
    return saved;
  }

  // 2. إذا كانت الصفحة تعمل مباشرة من Flask (بورت 5000)
  const currentPort = window.location.port || (window.location.protocol === 'https:' ? '443' : '80');
  console.log('[API] Current page port:', currentPort, '| Origin:', window.location.origin);

  if (currentPort === '5000' || window.location.origin.includes(':5000')) {
    console.log('[API] Running on Flask server, using same origin');
    return window.location.origin;
  }

  // 3. في أي حالة أخرى (Live Server 5500، أو أي بورت آخر)
  // نفترض أن Flask يعمل على 5000
  console.log('[API] Using Flask default: http://127.0.0.1:5000');
  return 'http://127.0.0.1:5000';
})();
// ══════════════════════════════════════════════════
//  يدوي — تغيير رابط API من Console
// ══════════════════════════════════════════════════
// اكتب في Console: setApiUrl('http://127.0.0.1:5000')
// ──────────────────────────────────────────────────
window.setApiUrl = function(url) {
  localStorage.setItem('api_base', url);
  console.log('[API] Manual override set to:', url);
  console.log('[API] Refresh the page to apply');
  return 'تم الحفظ. أعد تحميل الصفحة.';
};
window.getApiUrl = function() {
  console.log('[API] Current API_BASE_URL:', API_BASE_URL);
  return API_BASE_URL;
};


const API = {
    baseURL: API_BASE_URL,

    async sendMessage(userId, message, userEmail, conversationId) {
        try {
            console.log('[Chat] Sending to:', this.baseURL + '/chat');
            const response = await fetch(`${this.baseURL}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_id: userId,
                    message: message,
                    user_email: userEmail,
                    conversation_id: conversationId
                })
            });
            if (!response.ok) {
                console.error('[Chat] HTTP error:', response.status);
                return `⚠️ خطأ من السيرفر: ${response.status} — تأكد من تشغيل Flask على ${this.baseURL}`;
            }
            const data = await response.json();
            return data.reply;
        } catch (error) {
            console.error('[Chat] Connection error:', error);
            return `⚠️ خطأ في الاتصال بالخادم — تأكد أن Flask يعمل على ${this.baseURL}`;
        }
    },

    async signup(name, email, password) {
        try {
            console.log('[API] Signup request to:', this.baseURL + '/signup');
            const response = await fetch(`${this.baseURL}/signup`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, email, password })
            });
            if (!response.ok) {
                console.error('[API] Signup HTTP error:', response.status);
                return { success: false, error: `خطأ من السيرفر: ${response.status}` };
            }
            return await response.json();
        } catch (error) {
            console.error('[API] Signup connection error:', error);
            return { success: false, error: `⚠️ لا يمكن الاتصال بـ ${this.baseURL} — تأكد من تشغيل Flask` };
        }
    },

    async login(email, password) {
        try {
            console.log('[API] Login request to:', this.baseURL + '/login');
            const response = await fetch(`${this.baseURL}/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_email: email, user_password: password })
            });
            if (!response.ok) {
                console.error('[API] Login HTTP error:', response.status);
                return { success: false, error: `خطأ من السيرفر: ${response.status}` };
            }
            return await response.json();
        } catch (error) {
            console.error('[API] Login connection error:', error);
            return { success: false, error: `⚠️ لا يمكن الاتصال بـ ${this.baseURL} — تأكد من تشغيل Flask` };
        }
    },

    async getConversations(userEmail) {
        try {
            const response = await fetch(`${this.baseURL}/get_conversations?user_email=${encodeURIComponent(userEmail)}`);
            return await response.json();
        } catch (error) {
            return { success: false, conversations: [] };
        }
    },

    async getMessages(conversationId) {
        try {
            const response = await fetch(`${this.baseURL}/get_messages/${conversationId}`);
            return await response.json();
        } catch (error) {
            return { success: false, messages: [] };
        }
    },

    async createConversation(userEmail, titre) {
        try {
            const response = await fetch(`${this.baseURL}/save_conversation`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_email: userEmail, conversation_id: null, titre: titre })
            });
            return await response.json();
        } catch (error) {
            return { success: false };
        }
    },

    async deleteConversation(conversationId) {
        try {
            const response = await fetch(`${this.baseURL}/delete_conversation/${conversationId}`, {
                method: 'DELETE'
            });
            return await response.json();
        } catch (error) {
            return { success: false };
        }
    },

    async clearMemory(userId) {
        try {
            await fetch(`${this.baseURL}/clear_memory`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: userId })
            });
        } catch (e) { /* تجاهل */ }
    }
};

API.getLibraryDashboard = async function(userEmail) {
    try {
        const qs = userEmail ? `?user_email=${encodeURIComponent(userEmail)}&limit=3` : '?limit=3';
        const response = await fetch(`${this.baseURL}/library/dashboard${qs}`);
        return await response.json();
    } catch (error) {
        return { success: false, borrowing: { total: 0, limit: 10 }, recommended: [] };
    }
};

// ==================== Global State ====================
let currentUser = null;
let currentChatId = null;
let isLoading = false;
let typingEl = null;
let conversationsList = [];
let renamingChat = null;

const GUEST_SESSION_ID = 'guest_' + Math.random().toString(36).substr(2, 9);

function getUserId() {
    return currentUser ? currentUser.email.replace(/[^a-zA-Z0-9]/g, '_') : GUEST_SESSION_ID;
}

// ==================== Helpers ====================
function formatDate(ts) {
    if (!ts) return '';
    const d = new Date(ts);
    const now = new Date();
    const diff = (now - d) / 1000;
    if (diff < 60) return 'الآن';
    if (diff < 3600) return Math.floor(diff / 60) + ' د';
    if (diff < 86400) return Math.floor(diff / 3600) + ' س';
    return d.toLocaleDateString('ar-SA', { day: '2-digit', month: 'short' });
}

function escHtml(str) {
    return (str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function escAttr(str) {
    return escHtml(str).replace(/"/g, '&quot;');
}

function scrollToBottom() {
    const area = document.getElementById('chatMessagesArea');
    if (area) area.scrollTop = area.scrollHeight;
}

function updateLibraryHours() {
    const now = new Date();
    const day = now.getDay();
    const minutes = now.getHours() * 60 + now.getMinutes();
    const schedule = {
        0: { label: 'Sunday', open: 8 * 60, close: 20 * 60, text: '08:00 AM - 08:00 PM' },
        1: { label: 'Monday', open: 8 * 60, close: 20 * 60, text: '08:00 AM - 08:00 PM' },
        2: { label: 'Tuesday', open: 8 * 60, close: 20 * 60, text: '08:00 AM - 08:00 PM' },
        3: { label: 'Wednesday', open: 8 * 60, close: 20 * 60, text: '08:00 AM - 08:00 PM' },
        4: { label: 'Thursday', open: 8 * 60, close: 20 * 60, text: '08:00 AM - 08:00 PM' },
        5: { label: 'Friday', open: null, close: null, text: 'Closed' },
        6: { label: 'Saturday', open: 9 * 60, close: 17 * 60, text: '09:00 AM - 05:00 PM' },
    };
    const today = schedule[day];
    const isOpen = today.open !== null && minutes >= today.open && minutes < today.close;

    document.getElementById('libraryOpenState').textContent = isOpen ? 'Open Now' : 'Closed Now';
    document.getElementById('libraryOpenNote').textContent = isOpen
        ? `Closes at ${day === 6 ? '05:00 PM' : '08:00 PM'}`
        : getNextOpeningNote(day, minutes, schedule);
    document.getElementById('libraryTodayLabel').textContent = today.label;
    document.getElementById('libraryTodayHours').textContent = today.text;
    document.getElementById('libraryStatusDot')?.classList.toggle('closed', !isOpen);
}

function getNextOpeningNote(day, minutes, schedule) {
    const today = schedule[day];
    if (today.open !== null && minutes < today.open) {
        return `Opens today at ${day === 6 ? '09:00 AM' : '08:00 AM'}`;
    }
    for (let offset = 1; offset <= 7; offset++) {
        const nextDay = (day + offset) % 7;
        const next = schedule[nextDay];
        if (next.open !== null) {
            return `Opens ${next.label} at ${nextDay === 6 ? '09:00 AM' : '08:00 AM'}`;
        }
    }
    return 'Temporarily closed';
}

function renderRecommendedBooks(books) {
    const container = document.getElementById('recommendedBooks');
    if (!container) return;
    if (!books || !books.length) {
        container.innerHTML = '<div class="recommend-empty">No books found in database.</div>';
        return;
    }
    const covers = ['cover-green', 'cover-blue', 'cover-gold'];
    container.innerHTML = books.map((book, index) => {
        const rawTitle = book.titre || 'Untitled book';
        const title = escHtml(rawTitle);
        const titleAttr = escAttr(rawTitle);
        const category = escHtml(book.category || 'Library book');
        const badge = String(book.disponible) === '0' ? 'Unavailable' : 'Available';
        return `
            <button class="recommend-item info-action" data-msg="Tell me about ${titleAttr}">
                <div class="book-cover ${covers[index % covers.length]}"></div>
                <div class="recommend-copy">
                    <strong>${title}</strong>
                    <span>${category}</span>
                    <em>${badge}</em>
                </div>
            </button>
        `;
    }).join('');
    bindInfoActions(container);
}

function updateBorrowingCard(borrowing) {
    const total = borrowing?.total || 0;
    const limit = borrowing?.limit || 10;
    document.getElementById('borrowCount').textContent = total;
    const alert = document.getElementById('borrowAlert');
    if (!alert) return;
    if (!currentUser) {
        alert.textContent = 'Sign in to sync borrowing';
    } else if (total === 0) {
        alert.textContent = 'No borrowed books yet';
    } else {
        alert.textContent = `${Math.max(limit - total, 0)} borrowing slots left`;
    }
}

async function loadLibraryPanel() {
    updateLibraryHours();
    const data = await API.getLibraryDashboard(currentUser?.email);
    if (data.success) {
        updateBorrowingCard(data.borrowing);
        renderRecommendedBooks(data.recommended);
    } else {
        updateBorrowingCard({ total: 0, limit: 10 });
        renderRecommendedBooks([]);
    }
}

function bindInfoActions(root = document) {
    root.querySelectorAll('.info-action').forEach(action => {
        if (action.dataset.boundInfoAction) return;
        action.dataset.boundInfoAction = '1';
        action.addEventListener('click', () => {
            const msg = action.dataset.msg;
            if (msg) sendMessage(msg);
        });
    });
}

// مؤشر الكتابة يبقى متوافقاً مع الردود السريعة والتلخيصات الجاهزة
function showTyping() {
    if (typingEl) typingEl.remove();
    const area = document.getElementById('chatMessagesArea');
    const div = document.createElement('div');
    div.className = 'message-bubble ai';
    div.innerHTML = `<div class="message-content"><div class="typing-indicator"><span></span><span></span><span></span></div></div>`;
    area.appendChild(div);
    typingEl = div;
    scrollToBottom();
}

function hideTyping() {
    if (typingEl) { typingEl.remove(); typingEl = null; }
}

function formatBubbleText(text) {
    let safe = (text || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    safe = safe.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    safe = safe.replace(/\n/g, '<br>');
    return safe;
}

function appendBubble(role, text, animate = true) {
    const area = document.getElementById('chatMessagesArea');
    const div = document.createElement('div');
    div.className = 'message-bubble ' + role;
    if (!animate) div.style.animation = 'none';
    div.innerHTML = `<div class="message-content">${formatBubbleText(text)}</div>`;
    area.appendChild(div);
    scrollToBottom();
}

function showGreeting(show) {
    const el = document.getElementById('greetingContainer');
    if (el) el.classList.toggle('hidden', !show);
}

function showServices(show) {
    const el = document.getElementById('servicesBar');
    if (el) el.classList.toggle('hidden', !show);
}

// ==================== Sidebar History ====================
function renderHistory() {
    const container = document.getElementById('historyList');
    if (!currentUser) {
        container.innerHTML = '<div class="empty-history">سجّل دخولك لحفظ محادثاتك</div>';
        return;
    }
    if (!conversationsList.length) {
        container.innerHTML = '<div class="empty-history">لا توجد محادثات بعد.<br>ابدأ الكتابة!</div>';
        return;
    }
    container.innerHTML = '';
    conversationsList.forEach(chat => {
        const item = document.createElement('div');
        item.className = 'history-item' + (chat.id === currentChatId ? ' active' : '');
        item.dataset.id = chat.id;
        const title = escHtml(chat.title || 'محادثة');
        const preview = escHtml(chat.last_message || '');
        item.innerHTML = `
            <div class="hist-title">${title}</div>
            <div class="hist-date">${formatDate(chat.updated_at)}</div>
            ${preview ? `<div class="hist-preview">${preview}</div>` : ''}
            <div class="hist-actions">
                <button class="hist-action-btn rename" title="تعديل">✏️</button>
                <button class="hist-action-btn delete" title="حذف">🗑️</button>
            </div>
        `;

        item.addEventListener('click', (e) => {
            if (!e.target.closest('.hist-actions')) openChat(chat.id);
        });

        item.querySelector('.rename').addEventListener('click', (e) => {
            e.stopPropagation();
            renamingChat = chat;
            document.getElementById('renameInput').value = chat.title || '';
            document.getElementById('renameModal').classList.remove('hidden');
            document.getElementById('renameInput').focus();
        });

        item.querySelector('.delete').addEventListener('click', async (e) => {
            e.stopPropagation();
            if (!confirm('حذف هذه المحادثة؟')) return;
            await API.deleteConversation(chat.id);
            if (currentChatId === chat.id) {
                currentChatId = null;
                document.getElementById('chatMessagesArea').innerHTML = '';
                showGreeting(true);
                showServices(true);
            }
            await loadConversations();
        });

        container.appendChild(item);
    });
}

async function loadConversations() {
    if (!currentUser) return;
    const result = await API.getConversations(currentUser.email);
    if (result.success) {
        conversationsList = result.conversations || [];
        renderHistory();
    }
}

async function openChat(chatId) {
    currentChatId = chatId;
    const result = await API.getMessages(chatId);
    const area = document.getElementById('chatMessagesArea');
    area.innerHTML = '';

    if (result.success && result.messages && result.messages.length > 0) {
        showGreeting(false);
        showServices(false);
        for (const msg of result.messages) {
            const role = msg.role === 'user' ? 'user' : 'ai';
            appendBubble(role, msg.content, false);
        }
    } else {
        showGreeting(true);
        showServices(true);
    }
    renderHistory();
}

// ==================== New Chat ====================
async function startNewChat() {
    currentChatId = null;
    document.getElementById('chatMessagesArea').innerHTML = '';
    showGreeting(true);
    showServices(true);
    await API.clearMemory(getUserId());
    renderHistory();
}

// ==================== Send Message ====================
async function sendMessage(text) {
    text = (text || '').trim();
    if (!text || isLoading) return;

    // إخفاء الترحيب والخدمات
    showGreeting(false);
    showServices(false);

    appendBubble('user', text);
    document.getElementById('chatInput').value = '';
    // إعادة حجم textarea
    const inp = document.getElementById('chatInput');
    inp.style.height = 'auto';

    isLoading = true;
    showTyping();

    // *** الخطوة الحرجة: إنشاء المحادثة في DB قبل إرسال الرسالة ***
    // حتى يصل الـ conversation_id للـ Flask ويحفظ الرسائل
    if (!currentChatId && currentUser) {
        const shortTitle = text.length > 50 ? text.substring(0, 50) + '...' : text;
        const res = await API.createConversation(currentUser.email, shortTitle);
        if (res.success) {
            currentChatId = res.conversation_id;
        }
    }

    const reply = await API.sendMessage(
        getUserId(),
        text,
        currentUser ? currentUser.email : null,
        currentChatId
    );

    hideTyping();

    // تحسين عرض التلخيصات الجاهزة المخزنة مسبقاً
    // إذا كان الرد قصيراً أو تلخيصاً جاهزاً لا نحتاج تأثيرات إضافية
    appendBubble('ai', reply, false);

    // تحديث القائمة في الـ sidebar
    await loadConversations();
    await loadLibraryPanel();

    isLoading = false;
}

// ==================== Modals ====================
function showModal(id) { document.getElementById(id)?.classList.remove('hidden'); }
function hideModal(id) { document.getElementById(id)?.classList.add('hidden'); }

// Rename modal
document.getElementById('renameCancelBtn')?.addEventListener('click', () => {
    hideModal('renameModal');
    renamingChat = null;
});

document.getElementById('renameConfirmBtn')?.addEventListener('click', async () => {
    if (!renamingChat) return;
    const newTitle = document.getElementById('renameInput').value.trim();
    if (!newTitle) return;
    await fetch(`${API.baseURL}/save_conversation`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_email: currentUser?.email,
            conversation_id: renamingChat.id,
            titre: newTitle
        })
    }).catch(() => {});
    hideModal('renameModal');
    renamingChat = null;
    await loadConversations();
});

// تبديل login ↔ signup
document.getElementById('switchToSignup')?.addEventListener('click', () => {
    hideModal('loginModal'); showModal('signupModal');
});
document.getElementById('switchToLogin')?.addEventListener('click', () => {
    hideModal('signupModal'); showModal('loginModal');
});

// تسجيل دخول
document.getElementById('loginSubmitBtn')?.addEventListener('click', async () => {
    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value;
    const errEl = document.getElementById('loginError');
    errEl.textContent = '';
    if (!email || !password) { errEl.textContent = 'يرجى إدخال البريد وكلمة المرور'; return; }

    const result = await API.login(email, password);
    if (result.success) {
        currentUser = result.user || { email, name: email.split('@')[0], role: 'user' };
        localStorage.setItem('utmb_current_user', JSON.stringify(currentUser));
        hideModal('loginModal');

        // ── توجيه Admin مباشرة إلى لوحة التحكم ──
        if (currentUser.role === 'admin') {
            window.location.href = 'admin.html';
            return;
        }

        updateUIForUser();
        await loadLibraryPanel();
        await loadConversations();
        if (conversationsList.length > 0) {
            await openChat(conversationsList[0].id);
        }
    } else {
        errEl.textContent = result.error || 'بيانات الدخول غير صحيحة';
    }
});

// إنشاء حساب
document.getElementById('signupSubmitBtn')?.addEventListener('click', async () => {
    const name = document.getElementById('signupName').value.trim();
    const email = document.getElementById('signupEmail').value.trim();
    const password = document.getElementById('signupPassword').value;
    const confirm = document.getElementById('signupConfirm').value;
    const errEl = document.getElementById('signupError');
    errEl.textContent = '';
    if (!name || !email || !password) { errEl.textContent = 'يرجى تعبئة جميع الحقول'; return; }
    if (password !== confirm) { errEl.textContent = 'كلمتا المرور غير متطابقتين'; return; }

    const result = await API.signup(name, email, password);
    if (result.success) {
        alert('تم إنشاء الحساب! يمكنك الدخول الآن.');
        hideModal('signupModal');
        showModal('loginModal');
        ['signupName', 'signupEmail', 'signupPassword', 'signupConfirm']
            .forEach(id => document.getElementById(id).value = '');
    } else {
        errEl.textContent = result.error || 'فشل التسجيل';
    }
});

// ==================== Auth UI ====================
// ==================== Auth UI ====================
function updateUIForUser() {
    // نستخدم querySelector لجلب القسم الأيمن 
    const navRight = document.querySelector('.nav-right');
    const sidebarUserName = document.getElementById('sidebarUserName');
    const sidebarUserEmail = document.getElementById('sidebarUserEmail');

    if (!navRight) return;

    if (currentUser) {
        const isAdmin = currentUser.role === 'admin';
        const displayName = currentUser.name || currentUser.email || 'User';
        const firstName = displayName.split(' ')[0];

        // بناء الشكل الجديد لاسم المستخدم وزر تسجيل الخروج
        navRight.innerHTML = `
            <div class="user-chip" title="${escAttr(displayName)}">
                <div class="user-avatar">
                    <svg width="16" height="16" fill="currentColor" viewBox="0 0 24 24"><path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z"/></svg>
                </div>
                <span class="user-name">${escHtml(firstName)}</span>
                ${isAdmin ? '<span style="font-size:10px; background:#ef4444; color:white; padding:2px 6px; border-radius:10px; margin-left:4px;">Admin</span>' : ''}
            </div>
            ${isAdmin ? '<a class="center-btn" style="text-decoration:none;" href="admin.html">لوحة التحكم</a>' : ''}
            <button class="logout-btn-nav" id="logoutBtn" title="تسجيل الخروج">
                <svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/>
                </svg>
            </button>
        `;
        if (sidebarUserName) sidebarUserName.textContent = currentUser.name;
        if (sidebarUserEmail) sidebarUserEmail.textContent = currentUser.email;
        document.getElementById('logoutBtn')?.addEventListener('click', logout);
    } else {
        // حالة عدم تسجيل الدخول (زائر)
        navRight.innerHTML = `<button class="center-btn active" id="loginBtnNav" style="background:#3b82f6; color:white; border:none;">تسجيل الدخول</button>`;
        if (sidebarUserName) sidebarUserName.textContent = 'زائر';
        if (sidebarUserEmail) sidebarUserEmail.textContent = 'سجل للدخول لحفظ محادثاتك';
        document.getElementById('loginBtnNav')?.addEventListener('click', () => showModal('loginModal'));
    }
}



function logout() {
    currentUser = null;
    currentChatId = null;
    localStorage.removeItem('utmb_current_user');
    updateUIForUser();
    document.getElementById('chatMessagesArea').innerHTML = '';
    showGreeting(true);
    showServices(true);
    conversationsList = [];
    renderHistory();
    loadLibraryPanel();
}

function loadCurrentUser() {
    const saved = localStorage.getItem('utmb_current_user');
    if (saved) {
        try { currentUser = JSON.parse(saved); return true; } catch (e) { return false; }
    }
    return false;
}

// ==================== Button Listeners ====================

// بطاقات الخدمات
document.querySelectorAll('.service-card').forEach(card => {
    card.addEventListener('click', () => {
        const msg = card.dataset.msg;
        if (msg) sendMessage(msg);
    });
});

// إرسال
bindInfoActions();

document.getElementById('sendMsgBtn')?.addEventListener('click', () => {
    sendMessage(document.getElementById('chatInput').value);
});

document.getElementById('chatInput')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage(e.target.value);
    }
});

// auto-resize
document.getElementById('chatInput')?.addEventListener('input', function () {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

// محادثة جديدة
document.getElementById('newChatBtn')?.addEventListener('click', startNewChat);

// sidebar toggle
document.getElementById('sidebarToggleBtn')?.addEventListener('click', () => {
    document.getElementById('sidebarPanel').classList.toggle('collapsed');
});

// ==================== Center Buttons Navigation ====================
document.querySelectorAll('.nav-center .center-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        // إزالة حالة التفعيل من جميع الأزرار في المنتصف
        document.querySelectorAll('.nav-center .center-btn').forEach(b => b.classList.remove('active'));
        // إضافة حالة التفعيل للزر الذي تم الضغط عليه
        this.classList.add('active');
        
        // هنا يمكنك إضافة منطق التنقل بين الصفحات مستقبلاً
        // مثلاً: إذا كان الزر يحمل اسم Help، أظهر واجهة المساعدة
    });
});

// ==================== Init ====================
(async function init() {
    loadCurrentUser();

    updateUIForUser();
    showGreeting(true);
    showServices(true);
    await loadLibraryPanel();
    setInterval(updateLibraryHours, 60000);

    if (currentUser) {
        await loadConversations();
        if (conversationsList.length > 0) {
            await openChat(conversationsList[0].id);
        }
    } else {
        document.getElementById('historyList').innerHTML =
            '<div class="empty-history">سجّل دخولك لحفظ محادثاتك</div>';
    }
})();