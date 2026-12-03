for (const picker of document.querySelectorAll("[data-place-field]")) {
    const field = document.getElementById(picker.dataset.placeField);
    picker.closest(".place-options").hidden = false;
    picker.addEventListener("change", () => {
        if (picker.value && !field.value.trim().startsWith(picker.value)) {
            field.value = picker.value;
        }
        picker.value = "";
        field.focus();
    });
}
