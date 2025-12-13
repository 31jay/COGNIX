document.addEventListener('DOMContentLoaded', () => {
    // Handle "Start Chatting" button on home page
    const startChatBtn = document.getElementById('start-chat-btn');
    if (startChatBtn) {
        startChatBtn.addEventListener('click', () => {
            window.location.href = 'chat.html';
        });
    }
});
