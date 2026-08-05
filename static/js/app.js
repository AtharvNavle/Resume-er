/* ========================================
   resume-er — Web App JavaScript
   ======================================== */

class ResumeErApp {
    constructor() {
        this.jdText = '';
        this.companyName = '';
        this.roleTitle = '';
        this.focusAreas = [];
        this.isGenerating = false;
        this.history = [];
        
        this.initElements();
        this.bindEvents();
        this.loadStatus();
        this.loadHistory();
    }
    
    initElements() {
        // Input elements
        this.jdFileInput = document.getElementById('jd-file');
        this.jdFileName = document.getElementById('jd-file-name');
        this.jdTextarea = document.getElementById('jd-text');
        this.jdCharCount = document.getElementById('jd-char-count');
        this.companyInput = document.getElementById('company-name');
        this.roleInput = document.getElementById('role-title');
        this.focusChips = document.getElementById('focus-chips');
        this.customFocusInput = document.getElementById('custom-focus');
        this.generateBtn = document.getElementById('generate-btn');
        this.btnText = this.generateBtn.querySelector('.btn-text');
        this.btnLoading = this.generateBtn.querySelector('.btn-loading');
        
        // Result elements
        this.resultSection = document.getElementById('result-section');
        this.resultContent = document.getElementById('result-content');
        
        // History elements
        this.historyList = document.getElementById('history-list');
        this.refreshHistoryBtn = document.getElementById('refresh-history');
        
        // Status
        this.statusBadge = document.getElementById('status-badge');
        
        // Settings modal
        this.settingsModal = document.getElementById('settings-modal');
        this.openSettingsBtn = document.getElementById('open-settings');
        this.closeSettingsBtn = document.getElementById('close-settings');
        this.ollamaHostInput = document.getElementById('ollama-host');
        this.ollamaModelInput = document.getElementById('ollama-model');
        this.testOllamaBtn = document.getElementById('test-ollama');
        this.pdflatexPathInput = document.getElementById('pdflatex-path');
        this.masterResumeFile = document.getElementById('master-resume-file');
        this.parseMasterBtn = document.getElementById('parse-master');
        
        // Toast container
        this.toastContainer = document.getElementById('toast-container');
    }
    
    bindEvents() {
        // JD file upload
        this.jdFileInput.addEventListener('change', (e) => this.handleJdFileUpload(e));
        this.jdTextarea.addEventListener('input', () => this.updateCharCount());
        
        // Form inputs
        this.companyInput.addEventListener('input', () => this.updateGenerateButton());
        this.roleInput.addEventListener('input', () => this.updateGenerateButton());
        this.customFocusInput.addEventListener('input', () => this.updateFocusAreas());
        
        // Focus chips
        this.focusChips.querySelectorAll('input[type="checkbox"]').forEach(cb => {
            cb.addEventListener('change', () => this.updateFocusAreas());
        });
        
        // Generate button
        this.generateBtn.addEventListener('click', () => this.generateResume());
        
        // History refresh
        this.refreshHistoryBtn.addEventListener('click', () => this.loadHistory());
        
        // Settings modal
        this.openSettingsBtn.addEventListener('click', (e) => {
            e.preventDefault();
            this.openSettings();
        });
        this.closeSettingsBtn.addEventListener('click', () => this.closeSettings());
        this.settingsModal.querySelector('.modal-backdrop').addEventListener('click', () => this.closeSettings());
        
        // Settings actions
        this.testOllamaBtn.addEventListener('click', () => this.testOllama());
        this.masterResumeFile.addEventListener('change', (e) => this.handleMasterResumeUpload(e));
        this.parseMasterBtn.addEventListener('click', () => this.parseMasterResume());
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') this.closeSettings();
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !this.isGenerating) {
                e.preventDefault();
                this.generateResume();
            }
        });
    }
    
    // ========================================
    // Status & Health Checks
    // ========================================
    
    async loadStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            
            this.updateStatusBadge(data);
        } catch (err) {
            this.statusBadge.textContent = 'Offline';
            this.statusBadge.className = 'badge badge--error';
        }
    }
    
    updateStatusBadge(data) {
        if (data.ollama_connected && data.pdflatex_available && data.master_resume_loaded) {
            this.statusBadge.textContent = 'Ready';
            this.statusBadge.className = 'badge badge--success';
            this.generateBtn.disabled = false;
        } else {
            let issues = [];
            if (!data.ollama_connected) issues.push('Ollama');
            if (!data.pdflatex_available) issues.push('pdflatex');
            if (!data.master_resume_loaded) issues.push('Resume');
            
            this.statusBadge.textContent = `Missing: ${issues.join(', ')}`;
            this.statusBadge.className = 'badge badge--error';
            this.generateBtn.disabled = true;
        }
    }
    
    // ========================================
    // JD Handling
    // ========================================
    
    handleJdFileUpload(event) {
        const file = event.target.files[0];
        if (!file) return;
        
        if (!file.name.endsWith('.txt') && !file.name.endsWith('.md')) {
            this.showToast('Please upload a .txt or .md file', 'error');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = (e) => {
            this.jdText = e.target.result;
            this.jdTextarea.value = this.jdText;
            this.jdFileName.textContent = file.name;
            this.updateCharCount();
            this.updateGenerateButton();
        };
        reader.readAsText(file);
    }
    
    updateCharCount() {
        this.jdText = this.jdTextarea.value;
        const count = this.jdText.length;
        this.jdCharCount.textContent = count.toLocaleString();
        
        if (count < 100) {
            this.jdCharCount.className = 'char-count error';
        } else if (count < 500) {
            this.jdCharCount.className = 'char-count warning';
        } else {
            this.jdCharCount.className = 'char-count';
        }
        
        this.updateGenerateButton();
    }
    
    // ========================================
    // Focus Areas
    // ========================================
    
    updateFocusAreas() {
        this.focusAreas = [];
        
        // Chip checkboxes
        this.focusChips.querySelectorAll('input[type="checkbox"]:checked').forEach(cb => {
            this.focusAreas.push(cb.value);
        });
        
        // Custom focus
        const custom = this.customFocusInput.value.trim();
        if (custom) {
            custom.split(',').map(s => s.trim()).filter(Boolean).forEach(f => {
                if (!this.focusAreas.includes(f)) {
                    this.focusAreas.push(f);
                }
            });
        }
        
        this.updateGenerateButton();
    }
    
    // ========================================
    // Generate Button
    // ========================================
    
    updateGenerateButton() {
        const hasJd = this.jdText.trim().length >= 100;
        const hasCompany = this.companyInput.value.trim().length > 0;
        const hasRole = this.roleInput.value.trim().length > 0;
        
        this.generateBtn.disabled = !(hasJd && hasCompany && hasRole) || this.isGenerating;
    }
    
    // ========================================
    // Generate Resume
    // ========================================
    
    async generateResume() {
        if (this.isGenerating) return;
        
        this.isGenerating = true;
        this.setGeneratingState(true);
        
        try {
            const response = await fetch('/api/tailor', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    jd_text: this.jdText,
                    company_name: this.companyInput.value.trim(),
                    role_title: this.roleInput.value.trim(),
                    focus_areas: this.focusAreas
                })
            });
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || 'Generation failed');
            }
            
            this.showResult(data);
            this.loadHistory();
            this.showToast('Resume generated successfully!', 'success');
            
        } catch (err) {
            console.error(err);
            this.showToast(err.message || 'Failed to generate resume', 'error');
        } finally {
            this.isGenerating = false;
            this.setGeneratingState(false);
            this.updateGenerateButton();
        }
    }
    
    setGeneratingState(generating) {
        this.generateBtn.disabled = generating || this.generateBtn.disabled;
        this.btnText.hidden = generating;
        this.btnLoading.hidden = !generating;
    }
    
    showResult(data) {
        this.resultSection.hidden = false;
        
        const pdfName = data.pdf_path.split('/').pop().split('\\').pop();
        
        this.resultContent.innerHTML = `
            <div class="result-success animate-slide-up">
                <div class="result-icon">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                </div>
                <div class="result-text">
                    <h3>Resume Ready</h3>
                    <p>Your tailored resume for <strong>${this.escapeHtml(this.companyInput.value)}</strong> — <strong>${this.escapeHtml(this.roleInput.value)}</strong></p>
                </div>
            </div>
            <div class="result-changes animate-slide-up" style="animation-delay: 100ms">
                <h4>Changes Made</h4>
                <ul>
                    ${data.changes_summary.map(c => `<li>${this.escapeHtml(c)}</li>`).join('')}
                </ul>
            </div>
            <div class="result-actions animate-slide-up" style="animation-delay: 200ms">
                <a href="/api/download/${pdfName}" class="btn btn--primary" download>
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                        <polyline points="7 10 12 15 17 10"></polyline>
                        <line x1="12" y1="15" x2="12" y2="3"></line>
                    </svg>
                    Download PDF
                </a>
                <button class="btn btn--secondary" onclick="app.copyResult()">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                    </svg>
                    Copy LaTeX
                </button>
            </div>
        `;
        
        // Store LaTeX for copy
        this.lastLatex = data.resume_data ? JSON.stringify(data.resume_data, null, 2) : '';
        
        // Scroll to result
        this.resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    
    copyResult() {
        if (this.lastLatex) {
            navigator.clipboard.writeText(this.lastLatex);
            this.showToast('LaTeX copied to clipboard', 'success');
        }
    }
    
    // ========================================
    // History
    // ========================================
    
    async loadHistory() {
        try {
            const res = await fetch('/api/history');
            const data = await res.json();
            this.history = data.history || [];
            this.renderHistory();
        } catch (err) {
            console.error('Failed to load history:', err);
        }
    }
    
    renderHistory() {
        if (this.history.length === 0) {
            this.historyList.innerHTML = `
                <div class="history-empty">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="margin-bottom: 16px; opacity: 0.3;">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                        <line x1="16" y1="13" x2="8" y2="13"></line>
                        <line x1="16" y1="17" x2="8" y2="17"></line>
                        <polyline points="10 9 9 9 8 9"></polyline>
                    </svg>
                    <p>No generations yet</p>
                    <p style="font-size: 0.875rem; margin-top: 8px;">Create your first tailored resume!</p>
                </div>
            `;
            return;
        }
        
        this.historyList.innerHTML = this.history
            .slice()
            .reverse()
            .slice(0, 20)
            .map(item => `
                <div class="history-item animate-fade-in">
                    <div class="history-info">
                        <div class="history-title">
                            <span class="history-company">${this.escapeHtml(item.company_name || '—')}</span>
                            <span class="history-role">${this.escapeHtml(item.role_title || '—')}</span>
                        </div>
                        <div class="history-meta">
                            <span class="history-date">${this.formatDate(item.created_at)}</span>
                            ${item.pdf_path ? '<span class="history-pdf">✓ PDF</span>' : '<span style="color: var(--color-warning)">⚠ No PDF</span>'}
                        </div>
                    </div>
                    <div class="history-actions">
                        ${item.pdf_path ? `
                            <a href="/api/download/${item.id}.pdf" class="btn btn--ghost btn--sm" download>
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                                    <polyline points="7 10 12 15 17 10"></polyline>
                                    <line x1="12" y1="15" x2="12" y2="3"></line>
                                </svg>
                                Download
                            </a>
                        ` : ''}
                    </div>
                </div>
            `).join('');
    }
    
    formatDate(dateStr) {
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }
    
    // ========================================
    // Settings Modal
    // ========================================
    
    openSettings() {
        this.settingsModal.hidden = false;
        document.body.style.overflow = 'hidden';
        
        // Load current settings
        this.ollamaHostInput.value = localStorage.getItem('ollama_host') || 'http://localhost:11434';
        this.ollamaModelInput.value = localStorage.getItem('ollama_model') || 'qwen2.5:14b';
        this.pdflatexPathInput.value = localStorage.getItem('pdflatex_path') || 'pdflatex';
    }
    
    closeSettings() {
        this.settingsModal.hidden = true;
        document.body.style.overflow = '';
    }
    
    async testOllama() {
        const host = this.ollamaHostInput.value.trim();
        const model = this.ollamaModelInput.value.trim();
        
        if (!host || !model) {
            this.showToast('Please fill in both host and model', 'error');
            return;
        }
        
        this.testOllamaBtn.disabled = true;
        this.testOllamaBtn.innerHTML = `
            <svg class="spinner" width="16" height="16" viewBox="0 0 24 24">
                <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" fill="none" stroke-dasharray="30 60" stroke-linecap="round"></circle>
            </svg>
            Testing...
        `;
        
        try {
            localStorage.setItem('ollama_host', host);
            localStorage.setItem('ollama_model', model);
            
            // We can't easily test from frontend without backend endpoint
            // Just save and tell user to check status
            this.showToast('Settings saved. Status will update on next check.', 'success');
            this.loadStatus();
        } catch (err) {
            this.showToast('Failed to save settings', 'error');
        } finally {
            this.testOllamaBtn.disabled = false;
            this.testOllamaBtn.textContent = 'Test Connection';
        }
    }
    
    handleMasterResumeUpload(event) {
        const file = event.target.files[0];
        if (file) {
            this.parseMasterBtn.disabled = false;
            this.parseMasterBtn.textContent = `Parse: ${file.name}`;
        }
    }
    
    async parseMasterResume() {
        const file = this.masterResumeFile.files[0];
        if (!file) return;
        
        this.parseMasterBtn.disabled = true;
        this.parseMasterBtn.textContent = 'Parsing...';
        
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const res = await fetch('/api/upload-master-resume', {
                method: 'POST',
                body: formData
            });
            
            const data = await res.json();
            
            if (!res.ok) throw new Error(data.detail || 'Upload failed');
            
            this.showToast('Master resume parsed and loaded!', 'success');
            this.loadStatus();
            this.closeSettings();
        } catch (err) {
            this.showToast(err.message || 'Failed to parse resume', 'error');
        } finally {
            this.parseMasterBtn.disabled = false;
            this.parseMasterBtn.textContent = 'Parse & Load';
        }
    }
    
    // ========================================
    // Toast Notifications
    // ========================================
    
    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast--${type}`;
        
        const icons = {
            success: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"></polyline></svg>',
            error: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>',
            info: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>'
        };
        
        toast.innerHTML = `
            <div class="toast-icon" style="color: var(--color-${type === 'error' ? 'error' : type === 'success' ? 'success' : 'info'})">
                ${icons[type]}
            </div>
            <div class="toast-message">${this.escapeHtml(message)}</div>
            <button class="toast-close" onclick="this.parentElement.remove()">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </button>
        `;
        
        this.toastContainer.appendChild(toast);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (toast.parentElement) {
                toast.style.animation = 'toastIn 0.2s ease reverse';
                setTimeout(() => toast.remove(), 200);
            }
        }, 5000);
    }
    
    // ========================================
    // Utilities
    // ========================================
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // ========================================
    // Settings Modal
    // ========================================
    
    openSettings() {
        this.settingsModal.hidden = false;
        document.body.style.overflow = 'hidden';
        
        // Load current settings
        this.ollamaHostInput.value = localStorage.getItem('ollama_host') || 'http://localhost:11434';
        this.ollamaModelInput.value = localStorage.getItem('ollama_model') || 'qwen2.5:14b';
        this.pdflatexPathInput.value = localStorage.getItem('pdflatex_path') || 'pdflatex';
    }
    
    closeSettings() {
        this.settingsModal.hidden = true;
        document.body.style.overflow = '';
    }
    
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new ResumeErApp();
});

// Handle page visibility for status refresh
document.addEventListener('visibilitychange', () => {
    if (!document.hidden && window.app) {
        window.app.loadStatus();
    }
});