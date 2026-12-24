
"use strict";

// ==========================================
// APPLICATION STATE
// ==========================================

const $ = (id) => document.getElementById(id);

let token = localStorage.getItem("twiggy_token") || "";
let profile = null;
let cart = { items: [], total: 0 };
let currentOrderId = null;
let currentOrderStatus = null;
let busy = false;
let toolCount = 0;
let toastTimer;
let pendingPreview = false;

const money = (value) =>
    new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    }).format(Number(value) || 0);


// ==========================================
// COMMON API REQUEST
// ==========================================

async function api(path, method = "GET", body = null) {

    const headers = {
        "Content-Type": "application/json"
    };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    const options = {
        method,
        headers
    };

    if (body !== null) {
        options.body = JSON.stringify(body);
    }

    const response = await fetch(path, options);

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {

        const detail = data.detail;

        const message = Array.isArray(detail)
            ? detail.map(item => item.msg).join(", ")
            : detail || "Request failed. Please try again.";

        const error = new Error(message);

        error.status = response.status;

        throw error;
    }

    return data;
}


// ==========================================
// SAFE HTML ELEMENT CREATION
// ==========================================

function element(tag, className, text) {

    const node = document.createElement(tag);

    if (className) {
        node.className = className;
    }

    if (text !== undefined) {
        node.textContent = text;
    }

    return node;
}


// ==========================================
// NOTIFICATIONS
// ==========================================

function notify(message, isError = false) {

    const toast = $("toast");

    toast.textContent = message;

    toast.classList.toggle("error", isError);

    toast.hidden = false;

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        toast.hidden = true;
    }, 4000);
}


// ==========================================
// BUSY STATE
// ==========================================

function setBusy(value) {

    busy = value;

    const disabled = busy || !profile;

    $("sendButton").disabled = disabled;
    $("messageInput").disabled = disabled;

    $("profileButton").disabled = busy;

    $("checkoutButton").disabled =
        disabled || !cart.items.length;

    $("clearCartButton").disabled =
        disabled || !cart.items.length;

    $("confirmOrderButton").disabled = disabled;
    $("rejectOrderButton").disabled = disabled;

    document.querySelectorAll(
        ".quantity-button, .remove-button, .prompt-button"
    ).forEach(button => {
        button.disabled = disabled;
    });

    $("refreshOrderButton").disabled =
        disabled || !currentOrderId;

    $("advanceOrderButton").disabled =
        disabled ||
        !currentOrderId ||
        ["DELIVERED", "CANCELLED"].includes(currentOrderStatus);

    $("cancelOrderButton").disabled =
        disabled ||
        !["PLACED", "ACCEPTED"].includes(currentOrderStatus);
}


// ==========================================
// CONNECTION STATUS
// ==========================================

async function checkHealth() {

    const status = $("connectionStatus");

    try {

        await api("/health");

        status.textContent = "Backend online";

        status.className = "connection-status online";

    } catch {

        status.textContent = "Backend offline";

        status.className = "connection-status offline";
    }
}


// ==========================================
// PROFILE MANAGEMENT
// ==========================================

function renderProfile() {

    if (!profile) {
        return;
    }

    const dietNames = {
        veg: "Vegetarian",
        jain: "Jain",
        eggetarian: "Eggetarian",
        nonveg: "Non-vegetarian"
    };

    $("activeCity").textContent = profile.city;

    $("activeDiet").textContent =
        dietNames[profile.diet] || profile.diet;

    $("activeAllergens").textContent =
        profile.allergens.length
            ? profile.allergens.join(", ")
            : "None";

    $("activeBudget").textContent = money(profile.budget);
}


function openProfile() {

    if (busy) {
        return;
    }

    $("profileError").textContent = "";

    if (profile) {

        $("city").value = profile.city;
        $("diet").value = profile.diet;
        $("budget").value = profile.budget;
        $("address").value = profile.address || "";

        document.querySelectorAll(
            'input[name="allergen"]'
        ).forEach(input => {

            input.checked =
                profile.allergens.includes(input.value);
        });
    }

    $("closeProfile").hidden = !profile;

    if (!$("profileDialog").open) {
        $("profileDialog").showModal();
    }
}


async function loadProfile() {

    profile = await api("/api/me");

    renderProfile();
}


$("profileForm").addEventListener("submit", async (event) => {

    event.preventDefault();

    $("profileError").textContent = "";

    const newProfile = {

        city: $("city").value,

        diet: $("diet").value,

        allergens: Array.from(
            document.querySelectorAll(
                'input[name="allergen"]:checked'
            )
        ).map(input => input.value),

        budget: Number($("budget").value),

        address: $("address").value.trim()
    };

    if (!newProfile.address || newProfile.budget <= 0) {

        $("profileError").textContent =
            "Please enter a valid address and budget.";

        return;
    }

    if (profile && cart.items.length) {

        const approved = window.confirm(
            "Changing your profile starts a new session " +
            "with an empty cart. Continue?"
        );

        if (!approved) {
            return;
        }
    }

    $("profileSubmit").disabled = true;

    try {

        const result = await api(
            "/api/eval/token",
            "POST",
            newProfile
        );

        if (!result.token) {
            throw new Error("Authentication token missing.");
        }

        token = result.token;

        localStorage.setItem("twiggy_token", token);

        localStorage.removeItem("twiggy_order_id");

        currentOrderId = null;
        currentOrderStatus = null;

        $("orderPanel").hidden = true;

        hideConfirmation();

        await loadProfile();

        await refreshCart();

        resetConversation();

        $("profileDialog").close();

        notify("Your Genie profile is ready!");

    } catch (error) {

        $("profileError").textContent = error.message;

    } finally {

        $("profileSubmit").disabled = false;

        setBusy(false);
    }
});


$("profileButton").addEventListener("click", openProfile);


$("closeProfile").addEventListener("click", () => {

    if (profile) {
        $("profileDialog").close();
    }
});


$("profileDialog").addEventListener("cancel", (event) => {

    if (!profile) {
        event.preventDefault();
    }
});


// ==========================================
// CHAT MESSAGES
// ==========================================

function appendMessage(role, text, isError = false) {

    const article = element(
        "article",
        `message ${role}-message`
    );

    if (isError) {
        article.classList.add("error-message-bubble");
    }

    const avatar = element(
        "div",
        "message-avatar",
        role === "user" ? "U" : "G"
    );

    const content = element("div", "message-content");

    const author = element(
        "span",
        "message-author",
        role === "user" ? "You" : "Genie"
    );

    const paragraph = element("p", "", text);

    content.append(author, paragraph);

    article.append(avatar, content);

    $("chatMessages").appendChild(article);

    $("chatMessages").scrollTop =
        $("chatMessages").scrollHeight;

    return paragraph;
}


function resetConversation() {

    $("chatMessages").replaceChildren();

    $("toolActivity").replaceChildren();

    toolCount = 0;

    $("toolCount").textContent = "0 calls";

    appendMessage(
        "assistant",
        `Hey! I'm Genie, your personal food assistant.\n\n` +
        `I'll help you find food in ${profile.city} ` +
        `within your ${money(profile.budget)} budget. ` +
        `What are you craving today?`
    );

    const prompts = element("div", "suggested-prompts");

    const suggestions = [
        ["Explore restaurants",
         "Find South Indian restaurants in my city"],

        ["Budget-friendly meal",
         "Suggest a meal within my budget"],

        ["Something spicy",
         "Find something spicy that matches my diet"],

        ["View my cart",
         "Show my cart"]
    ];

    suggestions.forEach(([label, prompt]) => {

        const button = element(
            "button",
            "prompt-button",
            label
        );

        button.dataset.prompt = prompt;

        prompts.appendChild(button);
    });

    $("chatMessages").appendChild(prompts);
}


// ==========================================
// MCP TOOL ACTIVITY
// ==========================================

function renderToolCalls(calls) {

    if (!Array.isArray(calls) || !calls.length) {
        return;
    }

    if (toolCount === 0) {
        $("toolActivity").replaceChildren();
    }

    calls.forEach(call => {

        toolCount++;

        const entry = element("div", "tool-entry");

        const header = element("div", "tool-entry-header");

        const name = element(
            "span",
            "tool-name",
            call.tool
        );

        const status = element(
            "span",
            call.success ? "tool-success" : "tool-failure",
            call.success ? "Success" : "Rejected"
        );

        header.append(name, status);

        const args = { ...(call.arguments || {}) };

        delete args.confirmation_id;
        delete args.token;
        delete args.api_key;

        const argumentsText = element(
            "pre",
            "tool-arguments",
            JSON.stringify(args, null, 2)
        );

        entry.append(header, argumentsText);

        $("toolActivity").prepend(entry);
    });

    $("toolCount").textContent = `${toolCount} calls`;

    while ($("toolActivity").children.length > 50) {

        $("toolActivity").lastElementChild.remove();
    }
}


// ==========================================
// CART RENDERING
// ==========================================

function renderCart() {

    const container = $("cartItems");

    container.replaceChildren();

    if (!cart.items.length) {

        const empty = element("div", "empty-state");

        empty.append(

            element("div", "empty-icon", "🛒"),

            element("h3", "", "Your cart is empty"),

            element(
                "p",
                "",
                "Ask Genie to find something delicious."
            )
        );

        container.appendChild(empty);
    }

    cart.items.forEach(item => {

        const row = element("div", "cart-item");

        const header = element("div", "cart-item-header");

        const details = element("div");

        details.append(

            element(
                "div",
                "cart-item-name",
                item.dish_name
            ),

            element(
                "div",
                "cart-item-restaurant",
                item.restaurant_name || ""
            )
        );

        const price = element(
            "div",
            "cart-item-price",
            money(item.price * item.quantity)
        );

        header.append(details, price);

        const actions = element("div", "cart-item-actions");

        const quantityControls = element(
            "div",
            "quantity-controls"
        );

        const minus = element(
            "button",
            "quantity-button",
            "-"
        );

        minus.setAttribute(
            "aria-label",
            `Decrease quantity of ${item.dish_name}`
        );

        minus.addEventListener("click", () => {

            updateQuantity(
                item.dish_id,
                item.quantity - 1
            );
        });

        const quantity = element(
            "span",
            "quantity-value",
            item.quantity
        );

        const plus = element(
            "button",
            "quantity-button",
            "+"
        );

        plus.setAttribute(
            "aria-label",
            `Increase quantity of ${item.dish_name}`
        );

        plus.addEventListener("click", () => {

            updateQuantity(
                item.dish_id,
                item.quantity + 1
            );
        });

        quantityControls.append(minus, quantity, plus);

        const remove = element(
            "button",
            "remove-button",
            "Remove"
        );

        remove.addEventListener("click", () => {

            removeItem(item.dish_id);
        });

        actions.append(quantityControls, remove);

        row.append(header, actions);

        container.appendChild(row);
    });

    const count = cart.items.reduce(
        (total, item) => total + Number(item.quantity),
        0
    );

    $("cartCount").textContent = `${count} items`;

    $("cartTotal").textContent = money(cart.total);

    renderBudget();

    setBusy(busy);
}


// ==========================================
// BUDGET DISPLAY
// ==========================================

function renderBudget() {

    const budget = Number(profile?.budget || 0);

    const total = Number(cart.total || 0);

    const percentage = budget > 0
        ? Math.round((total / budget) * 100)
        : 0;

    $("budgetPercentage").textContent =
        `${percentage}%`;

    $("budgetProgress").value =
        Math.min(100, percentage);

    $("remainingBudget").textContent =
        `${money(Math.max(0, budget - total))} remaining`;
}


async function refreshCart() {

    cart = await api("/api/cart");

    renderCart();
}


// ==========================================
// MANUAL CART OPERATIONS
// No Gemini API calls
// ==========================================

async function cartOperation(path, method, body = null) {

    if (busy || !profile) {
        return;
    }

    setBusy(true);

    $("cartError").textContent = "";

    try {

        cart = await api(path, method, body);

        hideConfirmation();

        renderCart();

        notify("Cart updated successfully.");

    } catch (error) {

        $("cartError").textContent = error.message;

    } finally {

        setBusy(false);
    }
}


async function updateQuantity(dishId, quantity) {

    if (quantity < 0 || quantity > 20) {
        return;
    }

    await cartOperation(
        `/api/cart/items/${encodeURIComponent(dishId)}`,
        "PATCH",
        { quantity }
    );
}


async function removeItem(dishId) {

    await cartOperation(
        `/api/cart/items/${encodeURIComponent(dishId)}`,
        "DELETE"
    );
}


$("clearCartButton").addEventListener("click", async () => {

    if (busy || !cart.items.length) {
        return;
    }

    if (!window.confirm("Remove all items from your cart?")) {
        return;
    }

    await cartOperation(
        "/api/cart/items",
        "DELETE"
    );
});


// ==========================================
// ORDER CONFIRMATION
// ==========================================

function showConfirmation(preview) {

    pendingPreview = true;

    const lines = (preview.items || []).map(item =>

        `${item.dish_name} x ${item.quantity}: ` +
        money(item.price * item.quantity)
    );

    lines.push(`Total: ${money(preview.total)}`);

    lines.push(
        `Delivery address: ` +
        `${preview.delivery_address || "Not provided"}`
    );

    $("confirmationSummary").textContent =
        lines.join("\n");

    $("highValueWarning").hidden =
        !preview.high_value_order;

    $("confirmationPanel").hidden = false;
}


function hideConfirmation() {

    pendingPreview = false;

    $("confirmationPanel").hidden = true;

    $("highValueWarning").hidden = true;

    $("confirmationSummary").textContent = "";
}


$("confirmOrderButton").addEventListener("click", () => {

    if (pendingPreview) {
        sendMessage("yes");
    }
});


$("rejectOrderButton").addEventListener("click", () => {

    if (pendingPreview) {
        sendMessage("no");
    }
});


$("checkoutButton").addEventListener("click", () => {

    sendMessage("Proceed to checkout");
});


// ==========================================
// AI CHAT
// ==========================================


// ==========================================
// STREAMING API REQUEST
// ==========================================

async function streamChat(message, onEvent) {

    const response = await fetch("/api/chat/stream", {

        method: "POST",

        headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
        },

        body: JSON.stringify({ message })
    });

    if (!response.ok) {

        const data = await response.json()
            .catch(() => ({}));

        const detail = data.detail;

        const error = new Error(
            Array.isArray(detail)
                ? detail.map(item => item.msg).join(", ")
                : detail || "Streaming request failed."
        );

        error.status = response.status;

        throw error;
    }

    if (!response.body) {

        throw new Error(
            "Streaming is not supported by this browser."
        );
    }

    const reader = response.body.getReader();

    const decoder = new TextDecoder("utf-8");

    let buffer = "";

    let finalResult = null;

    async function processLine(line) {

        if (!line.trim()) {
            return;
        }

        const event = JSON.parse(line);

        if (event.type === "error") {

            throw new Error(
                event.message || "Genie encountered an error."
            );
        }

        if (event.type === "final") {

            finalResult = event.data;

            return;
        }

        await onEvent(event);
    }

    try {

        while (true) {

            const { value, done } = await reader.read();

            if (done) {

                buffer += decoder.decode();

                if (buffer.trim()) {

                    await processLine(buffer);
                }

                break;
            }

            buffer += decoder.decode(
                value,
                { stream: true }
            );

            const lines = buffer.split("\n");

            buffer = lines.pop();

            for (const line of lines) {

                await processLine(line);
            }
        }

        if (!finalResult) {

            throw new Error(
                "The connection ended before Genie finished. " +
                "Check your cart and order status before retrying."
            );
        }

        return finalResult;

    } finally {

        await reader.cancel().catch(() => {});

        reader.releaseLock();
    }
}


// ==========================================
// LIVE TOOL ACTIVITY
// ==========================================

function showRunningTool(toolName) {

    const entry = element("div", "tool-entry");

    const header = element("div", "tool-entry-header");

    const name = element(
        "span",
        "tool-name",
        toolName
    );

    const status = element(
        "span",
        "tool-name",
        "Running..."
    );

    header.append(name, status);

    entry.appendChild(header);

    $("toolActivity").prepend(entry);

    return entry;
}


// ==========================================
// STREAMING AI CHAT
// ==========================================

async function sendMessage(rawMessage) {

    const message = rawMessage.trim();

    if (!message || busy) {

        return;
    }

    if (!profile) {

        openProfile();

        return;
    }

    setBusy(true);

    $("messageInput").value = "";

    $("typingIndicator").hidden = false;

    hideConfirmation();

    appendMessage("user", message);

    let assistantParagraph = null;

    let streamedText = "";

    let completedTools = 0;

    const runningTools = new Map();

    function updateAssistant(text) {

        if (!assistantParagraph) {

            assistantParagraph = appendMessage(
                "assistant",
                text
            );

        } else {

            assistantParagraph.textContent = text;
        }

        $("chatMessages").scrollTop =
            $("chatMessages").scrollHeight;
    }

    function removeRunningTool(toolName) {

        const entries = runningTools.get(toolName);

        if (entries && entries.length) {

            entries.shift().remove();

            if (!entries.length) {

                runningTools.delete(toolName);
            }
        }
    }

    function clearRunningTools() {

        for (const entries of runningTools.values()) {

            entries.forEach(entry => entry.remove());
        }

        runningTools.clear();
    }

    try {

        const result = await streamChat(

            message,

            async (event) => {

                switch (event.type) {

                    case "start":

                        $("typingIndicator").hidden = false;

                        break;


                    case "tool_start": {

                        if (
                            toolCount === 0 &&
                            runningTools.size === 0
                        ) {

                            $("toolActivity").replaceChildren();
                        }

                        const entry = showRunningTool(
                            event.tool
                        );

                        if (!runningTools.has(event.tool)) {

                            runningTools.set(event.tool, []);
                        }

                        runningTools.get(event.tool).push(entry);

                        break;
                    }


                    case "tool_end":

                        removeRunningTool(event.tool);

                        renderToolCalls([{
                            tool: event.tool,
                            arguments: event.arguments || {},
                            success: event.success === true
                        }]);

                        completedTools++;

                        break;


                    case "cart_updated":

                        try {

                            await refreshCart();

                        } catch (error) {

                            notify(error.message, true);
                        }

                        break;


                    case "text":

                        $("typingIndicator").hidden = true;

                        streamedText += event.text || "";

                        updateAssistant(streamedText);

                        break;


                    case "heartbeat":

                        // Connection is still active.

                        break;


                    default:

                        break;
                }
            }
        );

        // Display tool calls from non-streaming branches,
        // such as direct order confirmation.

        if (completedTools === 0) {

            renderToolCalls(result.tool_calls);
        }

        // The final backend response is authoritative.
        // Replace provisional Gemini text with it.

        updateAssistant(
            result.reply || "No response received."
        );

        if (
            result.awaiting_confirmation &&
            result.preview
        ) {

            showConfirmation(result.preview);
        }

        if (result.order?.order_id) {

            currentOrderId = result.order.order_id;

            localStorage.setItem(
                "twiggy_order_id",
                currentOrderId
            );

            renderOrder({
                id: currentOrderId,
                status: result.order.status
            });
        }

    } catch (error) {

        if (assistantParagraph) {

            assistantParagraph.textContent =
                "Response interrupted. " + error.message;

            assistantParagraph.closest("article")
                ?.classList.add("error-message-bubble");

        } else {

            appendMessage(
                "assistant",
                error.message,
                true
            );
        }

    } finally {

        clearRunningTools();

        // Refresh even after an error because a tool
        // may already have modified the database.

        try {

            await refreshCart();

            if (currentOrderId) {

                await refreshOrder();
            }

        } catch (error) {

            notify(error.message, true);
        }

        $("typingIndicator").hidden = true;

        setBusy(false);

        $("messageInput").focus();
    }
}


$("chatForm").addEventListener("submit", (event) => {

    event.preventDefault();

    sendMessage($("messageInput").value);
});


$("messageInput").addEventListener("keydown", (event) => {

    if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.isComposing
    ) {

        event.preventDefault();

        sendMessage($("messageInput").value);
    }
});


$("chatMessages").addEventListener("click", (event) => {

    const button = event.target.closest("[data-prompt]");

    if (button) {

        sendMessage(button.dataset.prompt);
    }
});


// ==========================================
// ORDER TRACKING
// ==========================================

const orderStages = [

    "PLACED",

    "ACCEPTED",

    "PREPARING",

    "OUT_FOR_DELIVERY",

    "DELIVERED"
];


function renderOrder(order) {

    if (!order) {
        return;
    }

    currentOrderStatus = order.status;

    $("orderPanel").hidden = false;

    $("orderId").textContent =
        order.id || order.order_id || currentOrderId;

    $("orderStatus").textContent =
        order.status.replaceAll("_", " ");

    const currentIndex = orderStages.indexOf(order.status);

    document.querySelectorAll(
        "#orderTimeline li"
    ).forEach((item, index) => {

        item.classList.toggle(
            "completed",
            index < currentIndex
        );

        item.classList.toggle(
            "active",
            index === currentIndex
        );
    });

    setBusy(busy);
}


async function refreshOrder() {

    if (!currentOrderId) {
        return;
    }

    const result = await api(
        `/api/orders/${encodeURIComponent(currentOrderId)}`
    );

    renderOrder(result.order);
}


async function orderOperation(action) {

    if (busy || !currentOrderId) {
        return;
    }

    setBusy(true);

    $("orderError").textContent = "";

    try {

        if (action === "refresh") {

            await refreshOrder();

        } else {

            await api(
                `/api/orders/` +
                `${encodeURIComponent(currentOrderId)}/${action}`,
                "POST"
            );

            await refreshOrder();
        }

        notify("Order status updated.");

    } catch (error) {

        $("orderError").textContent = error.message;

    } finally {

        setBusy(false);
    }
}


$("refreshOrderButton").addEventListener("click", () => {

    orderOperation("refresh");
});


$("advanceOrderButton").addEventListener("click", () => {

    orderOperation("advance");
});


$("cancelOrderButton").addEventListener("click", () => {

    if (window.confirm("Do you want to cancel this order?")) {

        orderOperation("cancel");
    }
});


// ==========================================
// APPLICATION STARTUP
// ==========================================

async function initialize() {

    setBusy(true);

    await checkHealth();

    try {

        if (!token) {

            openProfile();

            return;
        }

        await loadProfile();

        await refreshCart();

        currentOrderId =
            localStorage.getItem("twiggy_order_id");

        if (currentOrderId) {

            try {

                await refreshOrder();

            } catch {

                currentOrderId = null;

                localStorage.removeItem("twiggy_order_id");
            }
        }

        resetConversation();

    } catch (error) {

        if (error.status === 401) {

            token = "";

            profile = null;

            localStorage.removeItem("twiggy_token");

            localStorage.removeItem("twiggy_order_id");
        }

        notify(error.message, true);

    } finally {

        setBusy(false);

        if (!profile) {
            openProfile();
        }
    }
}


initialize();
