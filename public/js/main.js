document.addEventListener('DOMContentLoaded', () => {
    // Handle "Start Chatting" button on home page
    const startChatBtn = document.getElementById('start-chat-btn');
    if (startChatBtn) {
        startChatBtn.addEventListener('click', () => {
            if (Auth.check()) {
                window.location.href = 'chat.html';
            } else {
                window.location.href = 'login.html';
            }
        });
    }
});
