/**
 * PDF Intelligence - Frontend JavaScript
 */

const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('file-input');
const uploadProgress = document.getElementById('upload-progress');
const summarySection = document.getElementById('summary-section');
const summaryFilename = document.getElementById('summary-filename');
const summaryContent = document.getElementById('summary-content');
const chatSection = document.getElementById('chat-section');
const chatMessages = document.getElementById('chat-messages');
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const ollamaStatus = document.getElementById('ollama-status');
if (ollamaStatus) {
    ollamaStatus.textContent = 'Ready';
    ollamaStatus.className = 'status-badge connected';
}

// Upload handling
dropzone.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file && file.name.toLowerCase().endsWith('.pdf')) {
        uploadFile(file);
    } else {
        showError(dropzone, 'Please select a PDF file.');
    }
});

dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('dragover');
});

dropzone.addEventListener('dragleave', () => {
    dropzone.classList.remove('dragover');
});

dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file && file.name.toLowerCase().endsWith('.pdf')) {
        uploadFile(file);
    } else {
        showError(dropzone, 'Please drop a PDF file.');
    }
});

function showError(container, msg) {
    const existing = container.querySelector('.error-message');
    if (existing) existing.remove();
    const err = document.createElement('div');
    err.className = 'error-message';
    err.textContent = msg;
    container.appendChild(err);
    setTimeout(() => err.remove(), 5000);
}

const STAGES = ['parsing', 'chunking', 'embedding', 'indexing', 'ready'];

function updateProgressStages(current) {
    const container = document.getElementById('progress-stages');
    if (!container) return;
    const currentIdx = STAGES.indexOf(current);
    if (currentIdx < 0) return;
    container.querySelectorAll('.stage').forEach((el) => {
        const stage = el.dataset.stage;
        el.classList.remove('active', 'done');
        const idx = STAGES.indexOf(stage);
        if (idx < currentIdx) el.classList.add('done');
        else if (idx === currentIdx) el.classList.add('active');
    });
}

async function uploadFile(file) {
    dropzone.style.display = 'none';
    uploadProgress.classList.remove('hidden');
    updateProgressStages('parsing');

    let stageInterval = setInterval(() => {
        const container = document.getElementById('progress-stages');
        if (!container) return;
        const active = container.querySelector('.stage.active');
        const next = active ? active.nextElementSibling : container.querySelector('.stage');
        if (active) active.classList.remove('active'), active.classList.add('done');
        if (next && next.dataset.stage !== 'ready') next.classList.add('active');
    }, 3000);

    const formData = new FormData();
    formData.append('file', file);

    try {
        const res = await fetch('/upload', { method: 'POST', body: formData });
        const data = await res.json();

        clearInterval(stageInterval);
        updateProgressStages('ready');

        if (!res.ok) {
            const msg = data.error || data.detail || (typeof data.detail === 'string' ? data.detail : 'Upload failed');
            throw new Error(msg);
        }

        summaryFilename.textContent = data.filename;
        summaryContent.textContent = data.summary;
        summarySection.classList.remove('hidden');
        chatSection.classList.remove('hidden');
        chatMessages.innerHTML = '';

        const cached = data.cached ? ' (cached)' : '';
        addMessage('system', `Document loaded: ${data.chunks} chunks${cached}`);
    } catch (e) {
        clearInterval(stageInterval);
        showError(uploadProgress, e.message || 'Upload failed.');
        dropzone.style.display = 'block';
        uploadProgress.classList.add('hidden');
    } finally {
        clearInterval(stageInterval);
        dropzone.style.display = 'block';
        uploadProgress.classList.add('hidden');
        fileInput.value = '';
        document.getElementById('progress-stages')?.querySelectorAll('.stage').forEach(el => {
            el.classList.remove('active', 'done');
        });
    }
}

// Chat
function addMessage(role, content) {
    const msg = document.createElement('div');
    msg.className = 'message ' + role;
    const label = role === 'user' ? 'You' : 'Document';
    msg.innerHTML = `<span class="message-label">${label}</span><div class="message-content">${escapeHtml(content)}</div>`;
    chatMessages.appendChild(msg);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML.replace(/\n/g, '<br>');
}

chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const question = chatInput.value.trim();
    if (!question) return;

    addMessage('user', question);
    chatInput.value = '';
    sendBtn.disabled = true;
    sendBtn.querySelector('.btn-text').classList.add('hidden');
    sendBtn.querySelector('.btn-loading').classList.remove('hidden');

    try {
        const formData = new FormData();
        formData.append('question', question);

        const res = await fetch('/query', {
            method: 'POST',
            body: formData,
        });

        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.answer || 'Query failed');
        }

        addMessage('assistant', data.answer);
    } catch (e) {
        addMessage('assistant', e.message || 'An error occurred. Please try again.');
    } finally {
        sendBtn.disabled = false;
        sendBtn.querySelector('.btn-text').classList.remove('hidden');
        sendBtn.querySelector('.btn-loading').classList.add('hidden');
    }
});
