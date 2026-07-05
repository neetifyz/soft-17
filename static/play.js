async function sendAction(endpoint) {
    
}

function hit() {
    sendAction("hit");
};

function stand() {
    sendAction("stand")
};

function new_game() {
    sendAction("new_game");
};

window.onload = function() {
    sendAction("load_game");
}