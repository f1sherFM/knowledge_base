"use strict";
// Optional character counter; never persist private drafts in browser storage.
const editor = document.querySelector("[data-note-editor]");
if (editor) {
    const content = editor.querySelector("#id_content");
    const counter = editor.querySelector("[data-editor-count]");
    if (content && counter) {
        const update = () => {
            counter.textContent = `${[...content.value].length.toLocaleString(document.documentElement.lang)} ${counter.dataset.characterLabel}`;
        };
        content.addEventListener("input", update);
        counter.hidden = false;
        update();
    }
}
