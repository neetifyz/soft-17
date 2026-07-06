// SOURCE: Artifical Intelligence or AI
async function sendAction(action) {
    const response = await fetch("/play", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: action })
    });

    const data = await response.json();
    document.getElementById("status").innerText = data.status;
    document.getElementById("player-score").innerText = data.player_score;
    document.getElementById("dealer-score").innerText = data.dealer_score;

    document.getElementById("player-cards").innerHTML = data.player_hand.map(current_card => `<div class="card-c">${current_card}</div>`).join("");
    document.getElementById("dealer-cards").innerHTML = data.dealer_hand.map(current_card => `<div class="card-c">${current_card}</div>`).join("");
    
    if (data.result !== "N") {
        document.querySelectorAll(".btn").forEach((button, index) => { button.disabled = (index < 2) });
    };
};
// END

function hit() { sendAction("hit"); };
function stand() { sendAction("stand") };
function new_game() { window.location.href = "/bet"; };

document.addEventListener("DOMContentLoaded", function () { sendAction("init") });