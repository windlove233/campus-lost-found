const input = document.getElementById("photo");
const action = document.getElementById("photo-action");
const filename = document.getElementById("photo-name");
const preview = document.getElementById("photo-preview");
let photoUrl;

function updatePreview() {
    if (photoUrl) URL.revokeObjectURL(photoUrl);
    const file = input.files[0];
    action.textContent = file ? "更换照片" : "选择照片";
    filename.textContent = file ? file.name : "尚未选择照片";
    preview.hidden = true;
    if (file) {
        photoUrl = URL.createObjectURL(file);
        preview.src = photoUrl;
    } else {
        photoUrl = undefined;
        preview.removeAttribute("src");
    }
}

input.addEventListener("change", updatePreview);
preview.addEventListener("load", () => { preview.hidden = false; });
updatePreview();
