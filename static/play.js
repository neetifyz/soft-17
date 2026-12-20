async function sendAction(action) {
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";
    const response = await fetch("/play", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
        body: JSON.stringify({ action: action })
    });

    if (response.redirected) { window.location.href = response.url; return; }
    if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        document.getElementById("status").innerText = errData.error || "Unable to complete action.";
        return;
    }

    const data = await response.json();
    if (typeof data.balance === "number") {
        const balanceEl = document.getElementById("navbar-balance")
        if (balanceEl) {
            balanceEl.innerText = `Balance: $${data.balance.toLocaleString()}`;
        }
    }
    document.getElementById("status").innerText = data.status;
    document.getElementById("player-score").innerText = data.player_score;
    document.getElementById("dealer-score").innerText = data.dealer_score;

    const playerCardsEl = document.getElementById("player-cards");
    playerCardsEl.replaceChildren(...data.player_hand.map(current_card => {
        const card = document.createElement("div");
        card.className = "card-c";
        card.textContent = current_card;
        return card;
    }))

    const dealerCardsEl = document.getElementById("dealer-cards");
    dealerCardsEl.replaceChildren(...data.dealer_hand.map(current_card => {
        const card = document.createElement("div");
        card.className = "card-c";
        card.textContent = current_card;
        return card;
    }))
    
    if (data.result !== "N") {
        document.getElementById("hit-btn").disabled = true;
        document.getElementById("stand-btn").disabled = true;
        document.getElementById("new-game-btn").disabled = false;
    };
};

document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("hit-btn").addEventListener("click", () => sendAction("hit"));
    document.getElementById("stand-btn").addEventListener("click", () => sendAction("stand"));
    document.getElementById("new-game-btn").addEventListener("click", () => { window.location.href = "/bet"; });
    sendAction("init");
});