const SCANNER_URL = 'http://localhost:8502';

document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    initLogout();
    initScanner();
});

async function checkAuth() {
    const loadingOverlay = document.getElementById('loading-overlay');
    
    try {
        const response = await fetch('/api/user', {
            credentials: 'include'
        });

        if (!response.ok) {
            window.location.href = '/auth';
            return;
        }

        const user = await response.json();
        updateUserInfo(user);
        await loadScans();
        
    } catch (error) {
        console.error('Auth check failed:', error);
        window.location.href = '/auth';
    } finally {
        if (loadingOverlay) {
            loadingOverlay.style.display = 'none';
        }
    }
}

function updateUserInfo(user) {
    const avatarEl = document.getElementById('user-avatar');
    const nameEl = document.getElementById('user-name');
    const emailEl = document.getElementById('user-email');

    if (avatarEl && user.username) {
        avatarEl.textContent = user.username.charAt(0).toUpperCase();
    }
    if (nameEl) {
        nameEl.textContent = user.username || 'User';
    }
    if (emailEl) {
        emailEl.textContent = user.email || '';
    }
}

async function loadScans() {
    try {
        const response = await fetch('/api/scans', {
            credentials: 'include'
        });

        if (!response.ok) {
            throw new Error('Failed to load scans');
        }

        const scans = await response.json();
        updateStats(scans);
        renderScansTable(scans);

    } catch (error) {
        console.error('Failed to load scans:', error);
    }
}

function updateStats(scans) {
    const totalScansEl = document.getElementById('total-scans');
    const cleanFilesEl = document.getElementById('clean-files');
    const threatsEl = document.getElementById('threats-detected');
    const protectionEl = document.getElementById('protection-rate');

    const total = scans.length;
    const clean = scans.filter(s => s.status === 'clean').length;
    const threats = scans.filter(s => s.status === 'infected' || s.status === 'suspicious').length;
    const protectionRate = total > 0 ? Math.round((clean / total) * 100) : 100;

    if (totalScansEl) totalScansEl.textContent = total;
    if (cleanFilesEl) cleanFilesEl.textContent = clean;
    if (threatsEl) threatsEl.textContent = threats;
    if (protectionEl) protectionEl.textContent = protectionRate + '%';
}

function renderScansTable(scans) {
    const tbody = document.getElementById('scans-body');
    if (!tbody) return;

    if (scans.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5">
                    <div class="empty-state">
                        <div class="empty-icon">📋</div>
                        <p>No scans yet. Launch the scanner to analyze files.</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = scans.map(scan => `
        <tr data-testid="row-scan-${scan.id}">
            <td>${escapeHtml(scan.file_name)}</td>
            <td><span class="status-badge status-${scan.status}">${capitalizeFirst(scan.status)}</span></td>
            <td><span class="threat-badge threat-${scan.threat_level || 'low'}">${capitalizeFirst(scan.threat_level || 'N/A')}</span></td>
            <td>${escapeHtml(scan.details || 'No details')}</td>
            <td>${formatDate(scan.scanned_at)}</td>
        </tr>
    `).join('');
}

function initLogout() {
    const logoutBtn = document.getElementById('logout-btn');
    if (!logoutBtn) return;

    logoutBtn.addEventListener('click', async () => {
        try {
            await fetch('/api/logout', {
                method: 'POST',
                credentials: 'include'
            });
            window.location.href = '/auth';
        } catch (error) {
            console.error('Logout failed:', error);
            window.location.href = '/auth';
        }
    });
}

function initScanner() {
    const scannerBtn = document.getElementById('launch-scanner');
    if (!scannerBtn) return;

    scannerBtn.addEventListener('click', () => {
        window.open(SCANNER_URL, '_blank');
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function capitalizeFirst(str) {
    if (!str) return '';
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function formatDate(dateStr) {
    if (!dateStr) return 'N/A';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}
