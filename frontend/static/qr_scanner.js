(function () {
    const statusBox = document.getElementById("scannerStatus");
    const video = document.getElementById("qrVideo");
    const startButton = document.getElementById("startScanButton");
    const stopButton = document.getElementById("stopScanButton");
    let stream = null;
    let detector = null;
    let scanning = false;

    function setStatus(message, kind) {
        statusBox.textContent = message;
        statusBox.className = "alert " + (kind || "info");
    }

    function stopScanner() {
        scanning = false;
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }
        video.srcObject = null;
    }

    function openAttendanceValue(value) {
        const trimmed = String(value || "").trim();
        let target = "";
        try {
            const parsed = new URL(trimmed, window.location.origin);
            if (parsed.origin === window.location.origin && parsed.pathname.startsWith("/a/")) {
                target = parsed.pathname;
            }
        } catch (error) {
            if (trimmed.startsWith("/a/")) {
                target = trimmed;
            }
        }

        if (!target) {
            setStatus("QR code was read, but it does not contain a valid attendance link for this system.", "error");
            return;
        }
        stopScanner();
        window.location.href = target;
    }

    async function scanLoop() {
        if (!scanning || !detector) {
            return;
        }
        try {
            const codes = await detector.detect(video);
            if (codes.length > 0) {
                const value = codes[0].rawValue;
                setStatus("QR code detected. Opening attendance link...", "info");
                openAttendanceValue(value);
                return;
            }
        } catch (error) {
            setStatus("Scanning failed: " + error.message, "error");
            stopScanner();
            return;
        }
        window.requestAnimationFrame(scanLoop);
    }

    async function startScanner() {
        if (!window.isSecureContext) {
            setStatus("Camera access is blocked because this page is not a secure context. Use localhost, HTTPS, or the manual form.", "error");
            return;
        }
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            setStatus("This browser does not provide camera access for this page. Use the manual form.", "error");
            return;
        }
        if (!("BarcodeDetector" in window)) {
            setStatus("This browser does not support the built-in QR detector. Use the manual form or scan the lecturer QR with the phone camera app.", "error");
            return;
        }

        try {
            detector = new BarcodeDetector({ formats: ["qr_code"] });
            stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
            video.srcObject = stream;
            await video.play();
            scanning = true;
            setStatus("Camera started. Point it at the attendance QR code.", "info");
            scanLoop();
        } catch (error) {
            setStatus("Camera could not be started: " + error.message + ". Use the manual form.", "error");
            stopScanner();
        }
    }

    startButton.addEventListener("click", startScanner);
    stopButton.addEventListener("click", function () {
        stopScanner();
        setStatus("Scanner stopped.", "info");
    });
    window.addEventListener("beforeunload", stopScanner);
})();
