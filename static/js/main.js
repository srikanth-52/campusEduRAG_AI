/**
 * Main JavaScript Handler for Student Portal & RAG Chatbot
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Mobile Sidebar Toggle
    const sidebarToggleBtn = document.getElementById('sidebar-toggle-btn');
    const sidebar = document.getElementById('app-sidebar');

    if (sidebarToggleBtn && sidebar) {
        sidebarToggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });
    }

    // 2. Attendance Batch Selection Helper
    const markAllPresentBtn = document.getElementById('btn-mark-all-present');
    if (markAllPresentBtn) {
        markAllPresentBtn.addEventListener('click', function () {
            const radioButtons = document.querySelectorAll('input[type="radio"][value="PRESENT"]');
            radioButtons.forEach(rb => rb.checked = true);
        });
    }

    // 3. Quick Prompt Pills Handler
    const promptPills = document.querySelectorAll('.prompt-pill');
    const chatInput = document.getElementById('chat-query-input');
    const chatForm = document.getElementById('chat-query-form');

    if (promptPills && chatInput) {
        promptPills.forEach(pill => {
            pill.addEventListener('click', function () {
                chatInput.value = this.textContent.trim();
                if (chatForm) {
                    submitChatMessage(chatInput.value);
                }
            });
        });
    }

    // 4. Chat Submission Handler
    if (chatForm) {
        chatForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const queryText = chatInput.value.trim();
            if (queryText) {
                submitChatMessage(queryText);
            }
        });
    }
});

/**
 * Sends question to the Django RAG AI Chatbot API and renders stream response.
 */
function submitChatMessage(queryText) {
    const chatInput = document.getElementById('chat-query-input');
    const chatMessagesContainer = document.getElementById('chat-messages-box');
    const sendBtn = document.getElementById('chat-send-btn');

    if (!queryText || !chatMessagesContainer) return;

    // Clear input
    if (chatInput) chatInput.value = '';

    // Append User Message Bubble
    const userBubble = document.createElement('div');
    userBubble.className = 'message-bubble message-user';
    userBubble.textContent = queryText;
    chatMessagesContainer.appendChild(userBubble);

    // Append Typing Indicator
    const typingBubble = document.createElement('div');
    typingBubble.className = 'message-bubble message-bot';
    typingBubble.id = 'ai-typing-indicator';
    typingBubble.innerHTML = `
        <div class="d-flex align-items-center gap-2 text-muted">
            <div class="spinner-border spinner-border-sm text-primary" role="status"></div>
            <span>Analyzing campus knowledge documents...</span>
        </div>
    `;
    chatMessagesContainer.appendChild(typingBubble);
    chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;

    if (sendBtn) sendBtn.disabled = true;

    // Fetch from RAG API
    fetch('/chatbot/api/ask/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken') || ''
        },
        body: JSON.stringify({ query: queryText })
    })
    .then(response => response.json())
    .then(data => {
        // Remove typing indicator
        const indicator = document.getElementById('ai-typing-indicator');
        if (indicator) indicator.remove();

        // Create Bot Response Bubble
        const botBubble = document.createElement('div');
        botBubble.className = 'message-bubble message-bot';

        let parsedContent = data.answer || "No response received.";
        if (window.marked) {
            parsedContent = marked.parse(parsedContent);
        } else {
            parsedContent = `<p>${parsedContent.replace(/\n/g, '<br>')}</p>`;
        }

        let sourcesHtml = '';
        if (data.sources && data.sources.length > 0) {
            sourcesHtml = `
                <div class="message-sources">
                    <strong><i class="fas fa-book-open text-primary me-1"></i> Grounded Sources:</strong><br>
            `;
            data.sources.forEach(src => {
                const link = src.file_url ? `<a href="${src.file_url}" target="_blank" class="text-decoration-none">` : '';
                const linkEnd = src.file_url ? ` <i class="fas fa-external-link-alt fa-xs"></i></a>` : '';
                sourcesHtml += `
                    <span class="source-chip">
                        <i class="fas fa-file-alt"></i> ${link}${src.title} (${src.doc_type})${linkEnd}
                    </span>
                `;
            });
            sourcesHtml += `</div>`;
        }

        botBubble.innerHTML = `
            <div>${parsedContent}</div>
            ${sourcesHtml}
        `;

        chatMessagesContainer.appendChild(botBubble);
        chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
    })
    .catch(error => {
        const indicator = document.getElementById('ai-typing-indicator');
        if (indicator) indicator.remove();

        const errorBubble = document.createElement('div');
        errorBubble.className = 'message-bubble message-bot border-danger text-danger';
        errorBubble.textContent = "Error connecting to AI Assistant. Please check server logs.";
        chatMessagesContainer.appendChild(errorBubble);
    })
    .finally(() => {
        if (sendBtn) sendBtn.disabled = false;
        if (chatInput) chatInput.focus();
    });
}

/**
 * Utility to extract CSRF token from cookies
 */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
