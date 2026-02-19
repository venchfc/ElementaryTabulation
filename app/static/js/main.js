document.addEventListener("DOMContentLoaded", () => {
    const cards = document.querySelectorAll(".contestant-card");
    const contestantField = document.querySelector("input[name='contestant_id']");
    const selectedContestantLabel = document.querySelector("[data-selected-contestant]");
    const scoreForm = document.querySelector("form[data-score-form]");
    const scoreInput = scoreForm ? scoreForm.querySelector("input[name='value']") : null;
    const toastEl = document.getElementById("appToast");
    const toastBody = toastEl ? toastEl.querySelector(".toast-body") : null;
    const toast = toastEl ? bootstrap.Toast.getOrCreateInstance(toastEl) : null;

    const showToast = (message, category = "info") => {
        if (!toastEl || !toastBody || !toast) return;
        toastEl.classList.remove("text-bg-success", "text-bg-danger", "text-bg-warning", "text-bg-info");
        const categoryMap = {
            success: "text-bg-success",
            danger: "text-bg-danger",
            warning: "text-bg-warning",
            info: "text-bg-info",
        };
        toastEl.classList.add(categoryMap[category] || "text-bg-info");
        toastBody.textContent = message;
        toast.show();
    };

    cards.forEach((card) => {
        card.addEventListener("click", () => {
            const contestantId = card.dataset.contestantId;
            const contestantName = card.dataset.contestantName || "";
            const contestantNumber = card.dataset.contestantNumber || "";
            if (contestantField) {
                contestantField.value = contestantId;
            }
            if (selectedContestantLabel) {
                selectedContestantLabel.textContent = contestantName && contestantNumber
                    ? `#${contestantNumber} ${contestantName}`
                    : "None";
            }
        });
    });

    if (scoreForm && scoreInput) {
        scoreForm.addEventListener("submit", (event) => {
            const value = parseFloat(scoreInput.value);
            if (!Number.isFinite(value) || value < 0 || value > 10) {
                event.preventDefault();
                showToast("Score must be between 0 and 10.", "warning");
            }
        });
    }

    const flashMessages = document.querySelectorAll(".toast-data");
    flashMessages.forEach((messageEl, index) => {
        const message = messageEl.dataset.toastMessage;
        const category = messageEl.dataset.toastCategory || "info";
        setTimeout(() => {
            showToast(message, category);
        }, 250 * index);
    });
});
