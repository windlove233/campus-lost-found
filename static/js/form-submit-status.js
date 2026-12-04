for (const form of document.querySelectorAll("form[data-submit-label]")) {
    const status = form.querySelector(".submit-status");
    const button = form.querySelector("button[type=submit]");

    form.addEventListener("submit", (event) => {
        if (button.disabled) {
            event.preventDefault();
            return;
        }
        button.disabled = true;
        status.textContent = form.dataset.submitLabel;
    });

    window.addEventListener("pageshow", () => {
        button.disabled = false;
        status.textContent = "";
    });
}
