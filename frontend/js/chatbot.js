/* FinMate AI floating chat widget (uses AppAPI and css/chatbot.css). */
(function () {
    const api = window.AppAPI;
    if (!api?.getToken()) return;

    const widget = document.createElement("div");
    widget.id = "finmate-widget";
    widget.innerHTML = `
        <button id="finmate-toggle" type="button">💬 FinMate AI</button>
        <div id="finmate-chat-window">
            <div id="finmate-header">
                <div>
                    <h3>FinMate AI</h3>
                    <small>Personal Finance Assistant</small>
                </div>
                <button id="finmate-close" type="button" aria-label="Close">×</button>
            </div>
            <div id="finmate-messages">
                <div class="finmate-message finmate-bot-message">
                    Hello! I'm FinMate. How can I help you manage your expenses?
                </div>
            </div>
            <form id="finmate-chat-form">
                <input id="finmate-input" type="text" placeholder="Ask FinMate anything..." autocomplete="off" required>
                <button id="finmate-send" type="submit">Send</button>
            </form>
        </div>
    `;
    document.body.appendChild(widget);

    const toggleBtn = document.getElementById("finmate-toggle");
    const closeBtn = document.getElementById("finmate-close");
    const chatWindow = document.getElementById("finmate-chat-window");
    const messagesBox = document.getElementById("finmate-messages");
    const form = document.getElementById("finmate-chat-form");
    const input = document.getElementById("finmate-input");
    const sendBtn = document.getElementById("finmate-send");

    toggleBtn.addEventListener("click", () => {
        chatWindow.classList.add("active");
        toggleBtn.style.display = "none";
        input.focus();
    });
    closeBtn.addEventListener("click", () => {
        chatWindow.classList.remove("active");
        toggleBtn.style.display = "block";
    });

    function addMessage(text, sender) {
        const el = document.createElement("div");
        el.className = `finmate-message ${
            sender === "user" ? "finmate-user-message" : "finmate-bot-message"
        }`;
        el.textContent = text;
        messagesBox.appendChild(el);
        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    function showDeleteConfirmation(pending) {
        document.getElementById("finmate-delete-confirm")?.remove();
        const box = document.createElement("div");
        box.id = "finmate-delete-confirm";
        box.className = "finmate-message finmate-bot-message finmate-confirm-box";

        const label = document.createElement("div");
        label.textContent = `Confirm delete: ${pending.title} (${api.formatPKR(pending.amount)})?`;

        const actions = document.createElement("div");
        actions.className = "finmate-confirm-actions";

        const yesBtn = document.createElement("button");
        yesBtn.type = "button";
        yesBtn.className = "finmate-confirm-yes";
        yesBtn.textContent = "Confirm Delete";

        const noBtn = document.createElement("button");
        noBtn.type = "button";
        noBtn.className = "finmate-confirm-no";
        noBtn.textContent = "Cancel";

        async function respond(confirmed) {
            yesBtn.disabled = true;
            noBtn.disabled = true;
            try {
                const data = await api.apiRequest("/chat/confirm-delete", {
                    method: "POST",
                    body: { confirmed },
                });
                box.remove();
                addMessage(data.message, "bot");
                if (confirmed && typeof window.loadExpenses === "function") {
                    await window.loadExpenses();
                }
            } catch (error) {
                box.remove();
                addMessage(`Sorry, something went wrong: ${error.message}`, "bot");
            }
        }

        yesBtn.addEventListener("click", () => respond(true));
        noBtn.addEventListener("click", () => respond(false));
        actions.append(yesBtn, noBtn);
        box.append(label, actions);
        messagesBox.appendChild(box);
        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const message = input.value.trim();
        if (!message) return;

        addMessage(message, "user");
        input.value = "";
        sendBtn.disabled = true;
        sendBtn.textContent = "Sending...";

        try {
            const result = await api.apiRequest("/chat/", {
                method: "POST",
                body: { message },
            });
            addMessage(result.reply, "bot");
            if (result.pending_deletion) {
                showDeleteConfirmation(result.pending_deletion);
            }
        } catch (error) {
            addMessage(`Sorry, something went wrong: ${error.message}`, "bot");
        } finally {
            sendBtn.disabled = false;
            sendBtn.textContent = "Send";
            input.focus();
        }
    });
})();
