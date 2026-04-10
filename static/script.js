let currentChat = null;

/* ===== INIT ===== */
window.onload = () => {
    loadChats();
};

/* ===== LOAD CHAT LIST ===== */
async function loadChats() {
    const res = await fetch("/api/chats");
    const chats = await res.json();

    const history = document.getElementById("chatHistory");
    history.innerHTML = "";

    const keys = Object.keys(chats);

    // Auto create chat if none exists
    if (keys.length === 0) {
        await createNewChat();
        return;
    }

    keys.forEach(id => {
        const div = document.createElement("p");
        div.innerText = id;

        div.onclick = () => loadMessages(id);

        history.appendChild(div);
    });

    // Load first chat by default
    currentChat = keys[0];
    loadMessages(currentChat);
}

/* ===== CREATE NEW CHAT ===== */
async function createNewChat() {
    const res = await fetch("/api/chats", {
        method: "POST"
    });

    const data = await res.json();

    currentChat = data.chat_id;

    await loadChats();
}

/* ===== LOAD MESSAGES ===== */
async function loadMessages(chatId) {
    currentChat = chatId;

    const res = await fetch("/api/chats");
    const chats = await res.json();

    const container = document.getElementById("chatContainer");
    container.innerHTML = "";

    if (!chats[chatId]) return;

    chats[chatId].forEach(msg => {
        appendMessage(msg.content, msg.role);
    });
}

/* ===== SEND MESSAGE ===== */
async function sendMessage() {
    const input = document.getElementById("userInput");

    if (!input.value.trim()) return;

    const userText = input.value;

    appendMessage(userText, "user");
    input.value = "";

    // Loading message
    const loading = document.createElement("div");
    loading.className = "message ai";
    loading.innerText = "Thinking...";
    document.getElementById("chatContainer").appendChild(loading);

    try {
        const res = await fetch("/api/message", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                chat_id: currentChat,
                message: userText
            })
        });

        const data = await res.json();

        loading.remove();

        appendMessage(data.response, "ai");

        // 🔥 IMPORTANT: update chat_id if backend creates new one
        if (data.chat_id) {
            currentChat = data.chat_id;
            loadChats(); // refresh sidebar
        }

    } catch (err) {
        loading.remove();
        appendMessage("⚠️ Error connecting to server", "ai");
        console.error(err);
    }
}

/* ===== UI APPEND ===== */
function appendMessage(text, type) {
    const chat = document.getElementById("chatContainer");

    const msg = document.createElement("div");
    msg.className = "message " + type;
    msg.innerText = text;

    chat.appendChild(msg);
    chat.scrollTop = chat.scrollHeight;
}
