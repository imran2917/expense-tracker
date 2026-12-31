
// --------------------------------------------------
// 1. Create FinMate Chatbot Interface
// --------------------------------------------------

const token = localStorage.getItem("access_token");

// Show chatbot only to logged-in users

if (token) {

    // Chatbot styling

    const chatbotStyle = document.createElement("style");

    chatbotStyle.textContent = `

        #finmate-widget {
            position: fixed;
            right: 20px;
            bottom: 20px;
            z-index: 9999;
            font-family: Arial, sans-serif;
        }

        #finmate-toggle {
            background: #2563eb;
            color: white;
            border: none;
            padding: 14px 22px;
            border-radius: 30px;
            cursor: pointer;
            font-size: 15px;
            box-shadow: 0 4px 12px #0002;
        }

        #finmate-chat-window {
            display: none;
            flex-direction: column;
            position: absolute;
            right: 0;
            bottom: 65px;
            width: 380px;
            height: 550px;
            background: white;
            border-radius: 14px;
            box-shadow: 0 5px 25px #0003;
            overflow: hidden;
        }

        #finmate-chat-window.active {
            display: flex;
        }

        #finmate-header {
            background: #2563eb;
            color: white;
            padding: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        #finmate-header h3 {
            margin: 0;
            font-size: 17px;
        }

        #finmate-header small {
            display: block;
            margin-top: 4px;
        }

        #finmate-close {
            background: transparent;
            color: white;
            border: none;
            font-size: 25px;
            cursor: pointer;
        }

        #finmate-messages {
            flex: 1;
            min-height: 0;
            overflow-y: auto;
            padding: 16px;
            background: #f8fafc;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .finmate-message {
            max-width: 85%;
            padding: 11px 14px;
            border-radius: 12px;
            font-size: 14px;
            line-height: 1.5;
            overflow-wrap: anywhere;
            white-space: pre-wrap;
        }

        .finmate-bot-message {
            background: #e5e7eb;
            color: #172033;
            align-self: flex-start;
        }

        .finmate-user-message {
            background: #2563eb;
            color: white;
            align-self: flex-end;
        }

        #finmate-chat-form {
            display: flex;
            padding: 12px;
            gap: 8px;
            border-top: 1px solid #eee;
            background: white;
        }

        #finmate-input {
            flex: 1;
            min-width: 0;
            padding: 11px;
            border: 1px solid #ddd;
            border-radius: 20px;
            outline: none;
        }

        #finmate-send {
            background: #2563eb;
            color: white;
            border: none;
            padding: 10px 16px;
            border-radius: 20px;
            cursor: pointer;
        }

        #finmate-send:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }

        /* Mobile layout */

        @media (max-width: 600px) {

            #finmate-widget {
                right: 12px;
                bottom: 12px;
            }

            #finmate-chat-window.active {
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                width: 100%;
                height: 100%;
                height: 100dvh;
                border-radius: 0;
                z-index: 10000;
            }
        }
    `;

    document.head.appendChild(chatbotStyle);


    // Create chatbot HTML

    const chatbot = document.createElement("div");

    chatbot.id = "finmate-widget";

    chatbot.innerHTML = `
        <button id="finmate-toggle">
            💬 FinMate AI
        </button>

        <div id="finmate-chat-window">

            <div id="finmate-header">
                <div>
                    <h3>FinMate AI</h3>
                    <small>Personal Finance Assistant</small>
                </div>

                <button id="finmate-close">×</button>
            </div>

            <div id="finmate-messages">
                <div class="finmate-message finmate-bot-message">
                    Hello! I'm FinMate. How can I help you manage your expenses?
                </div>
            </div>

            <form id="finmate-chat-form">

                <input
                    type="text"
                    id="finmate-input"
                    placeholder="Ask FinMate anything..."
                    autocomplete="off"
                    required
                >

                <button type="submit" id="finmate-send">
                    Send
                </button>

            </form>

        </div>
    `;

    document.body.appendChild(chatbot);


    // Open and close chatbot

    const toggleButton = document.getElementById("finmate-toggle");

    const closeButton = document.getElementById("finmate-close");

    const chatWindow = document.getElementById("finmate-chat-window");


    toggleButton.addEventListener("click", function () {

        chatWindow.classList.add("active");
        toggleButton.style.display = "none";

    });


    closeButton.addEventListener("click", function () {

        chatWindow.classList.remove("active");
        toggleButton.style.display = "block";

    });


    // --------------------------------------------------
    // Display chat messages
    // --------------------------------------------------

    const messagesBox = document.getElementById("finmate-messages");


    function addChatMessage(message, sender) {

        const messageElement = document.createElement("div");

        messageElement.classList.add("finmate-message");

        if (sender === "user") {

            messageElement.classList.add("finmate-user-message");

        } else {

            messageElement.classList.add("finmate-bot-message");

        }

        messageElement.textContent = message;

        messagesBox.appendChild(messageElement);

        messagesBox.scrollTop = messagesBox.scrollHeight;
    }


    function showDeleteConfirmation(pending) {

        const existing = document.getElementById("finmate-delete-confirm");
        if (existing) {
            existing.remove();
        }

        const box = document.createElement("div");
        box.id = "finmate-delete-confirm";
        box.className = "finmate-message finmate-bot-message";
        box.style.display = "flex";
        box.style.flexDirection = "column";
        box.style.gap = "8px";

        const text = document.createElement("div");
        text.textContent = `Confirm delete: ${pending.title} (Rs. ${Number(pending.amount).toLocaleString()})?`;

        const btnRow = document.createElement("div");
        btnRow.style.display = "flex";
        btnRow.style.gap = "8px";

        const confirmBtn = document.createElement("button");
        confirmBtn.type = "button";
        confirmBtn.textContent = "Confirm Delete";
        confirmBtn.style.cssText = "background:#dc2626;color:#fff;border:none;padding:6px 12px;border-radius:6px;cursor:pointer;";

        const cancelBtn = document.createElement("button");
        cancelBtn.type = "button";
        cancelBtn.textContent = "Cancel";
        cancelBtn.style.cssText = "background:#6b7280;color:#fff;border:none;padding:6px 12px;border-radius:6px;cursor:pointer;";

        async function sendConfirmation(confirmed) {
            confirmBtn.disabled = true;
            cancelBtn.disabled = true;

            try {
                const res = await fetch("http://127.0.0.1:8000/chat/confirm-delete", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": "Bearer " + token
                    },
                    body: JSON.stringify({ confirmed })
                });

                const data = await res.json();
                box.remove();

                if (!res.ok) {
                    throw new Error(data.detail || "Unable to process confirmation.");
                }

                addChatMessage(data.message, "bot");

                if (confirmed && typeof loadExpenses === "function") {
                    await loadExpenses();
                }
            } catch (error) {
                box.remove();
                addChatMessage("Sorry, something went wrong: " + error.message, "bot");
            }
        }

        confirmBtn.addEventListener("click", () => sendConfirmation(true));
        cancelBtn.addEventListener("click", () => sendConfirmation(false));

        btnRow.appendChild(confirmBtn);
        btnRow.appendChild(cancelBtn);
        box.appendChild(text);
        box.appendChild(btnRow);
        messagesBox.appendChild(box);
        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    // --------------------------------------------------
    // Send messages to FinMate AI
    // --------------------------------------------------

    const chatbotForm = document.getElementById("finmate-chat-form");

    const chatbotInput = document.getElementById("finmate-input");

    const sendButton = document.getElementById("finmate-send");


    chatbotForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const message = chatbotInput.value.trim();

        if (!message) {
            return;
        }

        // Display user message

        addChatMessage(message, "user");

        chatbotInput.value = "";

        sendButton.disabled = true;
        sendButton.textContent = "Sending...";


        try {

            // Send message to FastAPI

            const response = await fetch(
                "http://127.0.0.1:8000/chat/",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": "Bearer " + token
                    },

                    body: JSON.stringify({
                        message: message
                    })
                }
            );


            const result = await response.json();

            // Check backend response

            if (!response.ok) {
                throw new Error(
                    result.detail || "Message could not be processed."
                );
            }

            // Display AI response

            addChatMessage(result.reply, "bot");

            if (result.pending_deletion) {
                showDeleteConfirmation(result.pending_deletion);
            }

        }

        catch (error) {

            console.error("FinMate Error:", error);

            addChatMessage(
                "Sorry, something went wrong: " + error.message,
                "bot"
            );

        }

        finally {

            sendButton.disabled = false;

            sendButton.textContent = "Send";

            chatbotInput.focus();

        }

    });

}