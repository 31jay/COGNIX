document.addEventListener('DOMContentLoaded', async () => {
    const fallaciesList = document.getElementById('fallacies-list');
    const toulminList = document.getElementById('toulmin-list');
    const detailsPanel = document.getElementById('details-panel');
    const detailsContent = document.getElementById('details-content');
    const closeDetailsBtn = document.getElementById('close-details');
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');
    const chatMessages = document.getElementById('chat-messages');
    const tabBtns = document.querySelectorAll('.tab-btn');

    let fallaciesData = [];
    let toulminData = [];

    // Load Data
    fallaciesData = await DataLoader.loadFallacies();
    toulminData = await DataLoader.loadToulmin();

    // Render Lists
    renderFallaciesList();
    renderToulminList();

    // Tab Switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            const tab = btn.dataset.tab;
            if (tab === 'fallacies') {
                fallaciesList.classList.remove('hidden');
                toulminList.classList.add('hidden');
            } else {
                fallaciesList.classList.add('hidden');
                toulminList.classList.remove('hidden');
            }
        });
    });

    // Close Details Panel
    closeDetailsBtn.addEventListener('click', () => {
        detailsPanel.classList.add('hidden');
    });

    // Chat Interaction
    function addMessage(text, type) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${type}`;
        msgDiv.innerHTML = `
            <div class="message-content">
                <p>${text}</p>
            </div>
        `;
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function handleSend() {
        const text = chatInput.value.trim();
        if (!text) return;

        addMessage(text, 'user');
        chatInput.value = '';

        // Mock response
        setTimeout(() => {
            const responses = [
                "That sounds like a hasty generalization. Have you considered more examples?",
                "Can you back that claim with data? According to the Toulmin model, data is crucial.",
                "Interesting point. However, be careful not to attack the person instead of the argument (Ad Hominem).",
                "Let's break that down. What is your warrant for this claim?"
            ];
            const randomResponse = responses[Math.floor(Math.random() * responses.length)];
            addMessage(randomResponse, 'system');
        }, 1000);
    }

    sendBtn.addEventListener('click', handleSend);
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handleSend();
    });

    // Render Functions
    function renderFallaciesList() {
        fallaciesList.innerHTML = '';
        fallaciesData.forEach(item => {
            const el = document.createElement('div');
            el.className = 'list-group-item';
            el.innerHTML = `
                <h4>${item.name}</h4>
                <p>${item.alias}</p>
            `;
            el.addEventListener('click', () => showFallacyDetails(item));
            fallaciesList.appendChild(el);
        });
    }

    function renderToulminList() {
        toulminList.innerHTML = '';
        toulminData.forEach(item => {
            const el = document.createElement('div');
            el.className = 'list-group-item';
            el.innerHTML = `
                <h4>${item.factor}</h4>
                <p>${item.definition}</p>
            `;
            el.addEventListener('click', () => showToulminDetails(item));
            toulminList.appendChild(el);
        });
    }

    function showFallacyDetails(item) {
        let examplesHtml = '';
        if (item.examples && item.examples.length > 0) {
            examplesHtml = '<div class="detail-section"><div class="detail-label">Examples</div>';
            item.examples.forEach(ex => {
                examplesHtml += `<p><strong>Scenario:</strong> ${ex.scenario}</p>`;
                if (ex.explanation) {
                    examplesHtml += `<p><em>${ex.explanation}</em></p>`;
                }
                examplesHtml += '<br>';
            });
            examplesHtml += '</div>';
        }

        detailsContent.innerHTML = `
            <h2 class="detail-title">${item.name}</h2>
            <div class="detail-section">
                <div class="detail-label">Alias</div>
                <p>${item.alias}</p>
            </div>
            <div class="detail-section">
                <div class="detail-label">Description</div>
                <p>${item.description}</p>
            </div>
            ${examplesHtml}
        `;
        detailsPanel.classList.remove('hidden');
    }

    function showToulminDetails(item) {
        let metricsHtml = '';
        if (item.measurable_metrics) {
            metricsHtml = '<div class="detail-section"><div class="detail-label">Metrics</div><ul>';
            for (const [key, value] of Object.entries(item.measurable_metrics)) {
                metricsHtml += `<li><strong>${key.replace(/_/g, ' ')}:</strong> ${value}</li>`;
            }
            metricsHtml += '</ul></div>';
        }

        detailsContent.innerHTML = `
            <h2 class="detail-title">${item.factor}</h2>
            <div class="detail-section">
                <div class="detail-label">Definition</div>
                <p>${item.definition}</p>
            </div>
            <div class="detail-section">
                <div class="detail-label">Why it's needed</div>
                <p>${item.need}</p>
            </div>
            <div class="detail-section">
                <div class="detail-label">Strong Qualifier</div>
                <p>${item.strong_qualifier}</p>
            </div>
            ${metricsHtml}
        `;
        detailsPanel.classList.remove('hidden');
    }
});
