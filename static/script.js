const coffeeGrid = document.getElementById("coffee-grid");
const leaderboardList = document.getElementById("leaderboard-list");
const totalVotesEl = document.getElementById("total-votes");
const loadingState = document.getElementById("loading-state");
const leaderboardLoading = document.getElementById("leaderboard-loading");
const statusBanner = document.getElementById("status-banner");

const pendingVotes = new Set();

const FALLBACK_IMAGE =
    "data:image/svg+xml;utf8," +
    encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 260">' +
            '<rect width="400" height="260" fill="#e5d2bf"/>' +
            '<text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" ' +
            'fill="#5c3624" font-family="Georgia, serif" font-size="24">Freshly Brewed</text>' +
        "</svg>"
    );

function showBanner(message, type = "error") {
    statusBanner.textContent = message;
    statusBanner.className = `status-banner ${type}`;
}

function clearBanner() {
    statusBanner.textContent = "";
    statusBanner.className = "status-banner hidden";
}

function formatVotes(count) {
    return `${count} ${count === 1 ? "vote" : "votes"}`;
}

function createCoffeeCard(coffee) {
    const card = document.createElement("article");
    card.className = "coffee-card";
    card.dataset.coffeeId = String(coffee.id);

    const imageWrap = document.createElement("div");
    imageWrap.className = "coffee-image-wrap";

    const img = document.createElement("img");
    img.className = "coffee-image";
    img.src = coffee.image_url || FALLBACK_IMAGE;
    img.alt = coffee.name;
    img.loading = "lazy";
    img.addEventListener("error", () => {
        img.src = FALLBACK_IMAGE;
    });
    imageWrap.appendChild(img);

    const body = document.createElement("div");
    body.className = "coffee-body";

    const titleRow = document.createElement("div");
    titleRow.className = "coffee-title-row";

    const nameEl = document.createElement("h3");
    nameEl.className = "coffee-name";
    nameEl.textContent = coffee.name;

    const voteBadge = document.createElement("span");
    voteBadge.className = "vote-badge";
    voteBadge.id = `vote-count-${coffee.id}`;
    voteBadge.textContent = formatVotes(coffee.votes);

    titleRow.append(nameEl, voteBadge);

    const descriptionEl = document.createElement("p");
    descriptionEl.className = "coffee-description";
    descriptionEl.textContent = coffee.description || "";

    const voteBtn = document.createElement("button");
    voteBtn.type = "button";
    voteBtn.className = "vote-btn";
    voteBtn.dataset.coffeeId = String(coffee.id);
    voteBtn.textContent = `Vote for ${coffee.name}`;
    voteBtn.addEventListener("click", () => handleVote(coffee.id, coffee.name, voteBtn));

    body.append(titleRow, descriptionEl, voteBtn);
    card.append(imageWrap, body);
    return card;
}

function renderCoffees(coffees, totalVotes) {
    coffeeGrid.innerHTML = "";
    coffees.forEach((coffee) => {
        coffeeGrid.appendChild(createCoffeeCard(coffee));
    });
    totalVotesEl.textContent = String(totalVotes);
}

function renderLeaderboard(leaderboard, totalVotes) {
    leaderboardList.innerHTML = "";
    const maxVotes = leaderboard.length > 0 ? Math.max(...leaderboard.map((item) => item.votes), 0) : 0;

    leaderboard.forEach((item, index) => {
        const rank = index + 1;
        const li = document.createElement("li");
        li.className = "leaderboard-item";

        const rankPill = document.createElement("span");
        rankPill.className = `rank-pill ${rank <= 3 ? `top-${rank}` : ""}`.trim();
        rankPill.textContent = String(rank);

        const info = document.createElement("div");
        info.className = "leaderboard-info";

        const name = document.createElement("span");
        name.className = "leaderboard-name";
        name.textContent = item.name;

        const track = document.createElement("div");
        track.className = "progress-track";

        const fill = document.createElement("div");
        fill.className = "progress-fill";
        const widthPct = maxVotes > 0 ? Math.round((item.votes / maxVotes) * 100) : 0;
        fill.style.width = `${widthPct}%`;

        track.appendChild(fill);
        info.append(name, track);

        const votesEl = document.createElement("span");
        votesEl.className = "leaderboard-votes";
        votesEl.textContent = formatVotes(item.votes);

        li.append(rankPill, info, votesEl);
        leaderboardList.appendChild(li);
    });

    totalVotesEl.textContent = String(totalVotes);
}

async function fetchCoffees() {
    const response = await fetch("/api/coffees");
    if (!response.ok) {
        throw new Error("Failed to load coffee items.");
    }
    return response.json();
}

async function fetchLeaderboard() {
    leaderboardLoading.classList.remove("hidden");
    try {
        const response = await fetch("/api/leaderboard");
        if (!response.ok) {
            throw new Error("Failed to load leaderboard.");
        }
        const data = await response.json();
        renderLeaderboard(data.leaderboard, data.total_votes);
    } finally {
        leaderboardLoading.classList.add("hidden");
    }
}

async function handleVote(coffeeId, coffeeName, button) {
    if (pendingVotes.has(coffeeId)) {
        return;
    }

    pendingVotes.add(coffeeId);
    const originalLabel = button.textContent;
    button.disabled = true;
    button.textContent = "Submitting vote...";
    clearBanner();

    try {
        const response = await fetch(`/api/coffees/${coffeeId}/vote`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
        });

        const payload = await response.json();
        if (!response.ok) {
            throw new Error(payload.error || "Unable to record your vote.");
        }

        const updatedCoffee = payload.coffee;
        const badge = document.getElementById(`vote-count-${coffeeId}`);
        if (badge && updatedCoffee) {
            badge.textContent = formatVotes(updatedCoffee.votes);
        }

        await fetchLeaderboard();
        showBanner(`Thank you! Your vote for ${coffeeName} was recorded.`, "success");
    } catch (error) {
        showBanner(error.message || "An unexpected error occurred while voting.", "error");
    } finally {
        pendingVotes.delete(coffeeId);
        button.disabled = false;
        button.textContent = originalLabel;
    }
}

async function initApp() {
    loadingState.classList.remove("hidden");
    clearBanner();

    try {
        const [coffeeData, leaderboardData] = await Promise.all([
            fetchCoffees(),
            fetch("/api/leaderboard").then((res) => {
                if (!res.ok) {
                    throw new Error("Failed to load leaderboard.");
                }
                return res.json();
            }),
        ]);

        renderCoffees(coffeeData.coffees, coffeeData.total_votes);
        renderLeaderboard(leaderboardData.leaderboard, leaderboardData.total_votes);
    } catch (error) {
        showBanner(error.message || "Could not load coffee data. Please try again.", "error");
    } finally {
        loadingState.classList.add("hidden");
    }
}

document.addEventListener("DOMContentLoaded", initApp);
