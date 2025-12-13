const Auth = {
    isAuthenticated: false,

    init() {
        this.isAuthenticated = localStorage.getItem('isAuthenticated') === 'true';
        this.updateUI();
    },

    login() {
        localStorage.setItem('isAuthenticated', 'true');
        this.isAuthenticated = true;
        window.location.href = 'index.html';
    },

    logout() {
        localStorage.removeItem('isAuthenticated');
        this.isAuthenticated = false;
        window.location.href = 'index.html';
    },

    check() {
        return localStorage.getItem('isAuthenticated') === 'true';
    },

    updateUI() {
        const authNav = document.getElementById('auth-nav');
        if (!authNav) return;

        if (this.isAuthenticated) {
            authNav.innerHTML = `
                <a href="chat.html" class="btn btn-primary" style="margin-right: 10px;">Chat</a>
                <button onclick="Auth.logout()" class="btn btn-secondary">Logout</button>
            `;
        } else {
            authNav.innerHTML = `
                <a href="login.html" class="btn btn-primary">Login</a>
            `;
        }
    }
};

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    Auth.init();
});
