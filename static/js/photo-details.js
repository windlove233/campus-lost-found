const dialog = document.getElementById("photo-details");

if (dialog?.showModal) {
    const title = document.getElementById("detail-title");
    const image = dialog.querySelector(".detail-image");
    const info = dialog.querySelector(".detail-info");
    for (const card of document.querySelectorAll(".card")) {
        card.addEventListener("click", (event) => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            event.preventDefault();
            title.textContent = card.querySelector("h3").textContent;
            image.src = card.href;
            image.alt = card.querySelector("img").alt;
            info.replaceChildren(...Array.from(card.querySelectorAll(".card-copy p"), (line) => line.cloneNode(true)));
            dialog.showModal();
        });
    }
}
