function copyText(text) {
    if (!text) {
        return;
    }

    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () {
            showTemporaryNotice("Link copied to clipboard.");
        }).catch(function () {
            fallbackCopyText(text);
        });
        return;
    }

    fallbackCopyText(text);
}

function fallbackCopyText(text) {
    const input = document.createElement("textarea");
    input.value = text;
    input.setAttribute("readonly", "readonly");
    input.style.position = "fixed";
    input.style.left = "-9999px";
    document.body.appendChild(input);
    input.select();
    document.execCommand("copy");
    document.body.removeChild(input);
    showTemporaryNotice("Link copied to clipboard.");
}

function showTemporaryNotice(message) {
    let notice = document.querySelector(".copy-notice");
    if (!notice) {
        notice = document.createElement("div");
        notice.className = "copy-notice";
        document.body.appendChild(notice);
    }
    notice.textContent = message;
    notice.classList.add("visible");
    window.setTimeout(function () {
        notice.classList.remove("visible");
    }, 1800);
}
