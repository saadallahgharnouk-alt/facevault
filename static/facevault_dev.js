async function jsonResponse(response) {
    const payload = await response.json().catch(() => null);
    if (!response.ok || !payload) {
        throw new Error(payload?.error || "The request failed. Please try again.");
    }
    return payload;
}

function appendLine(list, text) {
    const item = document.createElement("li");
    item.textContent = text;
    list.append(item);
}

const chatForm = document.querySelector("#chat-form");
if (chatForm) {
    const messages = document.querySelector("#chat-messages");
    const welcome = document.querySelector("#chat-welcome");
    const status = document.querySelector("#chat-status");
    const pending = document.querySelector("#chat-pending");
    const assistantName = chatForm.dataset.assistantName;
    const input = document.querySelector("#chat-input");
    const newChat = document.querySelector("#new-chat");
    const send = chatForm.querySelector('button[type="submit"]');
    const labels = {
        general: assistantName, policy: "HR policy", sql: "Attendance records", unsupported: "Attendance help",
    };
    // Only ordinary conversation is sent back as context. Policy and attendance answers stay in the display.
    let generalHistory = [];

    function addResponseText(message, content, formatted) {
        // Build text nodes even when the model sends Markdown or HTML.
        const blocks = formatted ? content.split(/\x60{3}[\w.+-]*[ \t]*\r?\n([\s\S]*?)\x60{3}/g) : [content];
        blocks.forEach((block, index) => {
            if (index % 2) {
                const pre = document.createElement("pre");
                const code = document.createElement("code");
                code.textContent = block.replace(/\r?\n$/, "");
                pre.append(code);
                message.append(pre);
                return;
            }
            const paragraph = document.createElement("p");
            if (formatted) {
                if (!block.trim()) return;
                const parts = block.trim().split(/(\x60[^\x60\r\n]+\x60|\*\*[^*\r\n]+\*\*)/g);
                parts.forEach((part, index) => {
                    if (index % 2) {
                        const inlineCode = part.charCodeAt(0) === 96;
                        const element = document.createElement(inlineCode ? "code" : "strong");
                        const margin = inlineCode ? 1 : 2;
                        element.textContent = part.slice(margin, -margin);
                        paragraph.append(element);
                    } else {
                        paragraph.append(part);
                    }
                });
            } else {
                paragraph.textContent = block;
            }
            message.append(paragraph);
        });
    }

    function addMessage(kind, label, content, sources = [], formatted = false) {
        const message = document.createElement("li");
        message.className = "message " + kind;
        const heading = document.createElement("h3");
        heading.textContent = label;
        message.append(heading);
        addResponseText(message, content, formatted);
        if (sources.length) {
            const list = document.createElement("ul");
            list.className = "chat-sources";
            for (const source of sources) {
                const detail = source.source || source.range;
                appendLine(list, source.title + (detail ? " | " + detail : ""));
            }
            message.append(list);
        }
        if (kind === "assistant" && navigator.clipboard) {
            const copy = document.createElement("button");
            copy.type = "button";
            copy.className = "copy-answer";
            copy.textContent = "Copy answer";
            copy.addEventListener("click", async () => {
                try {
                    await navigator.clipboard.writeText(content);
                    copy.textContent = "Copied";
                } catch {
                    copy.textContent = "Copy unavailable";
                }
                setTimeout(() => { copy.textContent = "Copy answer"; }, 1800);
            });
            message.append(copy);
        }
        messages.append(message);
        messages.scrollTop = messages.scrollHeight;
    }

    chatForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const question = input.value.trim();
        if (!question || send.disabled) return;

        const csrf = new FormData(chatForm).get("csrf");
        addMessage("user", "You", question);
        welcome.hidden = true;
        input.value = "";
        pending.hidden = false;
        status.textContent = assistantName + " is thinking...";
        send.disabled = true;
        newChat.disabled = true;
        const waitNotice = setTimeout(() => {
            status.textContent = assistantName + " is still working. The first policy question can take longer while the local model loads.";
        }, 5000);
        try {
            const result = await jsonResponse(await fetch(chatForm.action, {
                method: "POST",
                headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
                body: JSON.stringify({question, history: generalHistory}),
            }));
            addMessage("assistant", labels[result.mode] || "Assistant", result.answer, result.sources,
                result.mode === "general");
            if (result.mode === "general") {
                generalHistory = [...generalHistory,
                    {role: "user", content: question},
                    {role: "assistant", content: result.answer.slice(0, 1200)},
                ].slice(-6);
            }
        } catch (error) {
            addMessage("failure", "Request error", error.message);
            if (!input.value) input.value = question;
        } finally {
            clearTimeout(waitNotice);
            pending.hidden = true;
            status.textContent = "";
            send.disabled = false;
            newChat.disabled = false;
        }
    });

    for (const button of welcome.querySelectorAll("[data-prompt]")) {
        button.addEventListener("click", () => {
            input.value = button.dataset.prompt;
            chatForm.requestSubmit();
        });
    }
    input.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
            event.preventDefault();
            chatForm.requestSubmit();
        }
    });
    newChat.addEventListener("click", () => {
        generalHistory = [];
        messages.replaceChildren();
        welcome.hidden = false;
        input.value = "";
        input.focus();
    });
    input.disabled = false;
    send.disabled = false;
}

const motionHero = document.querySelector("[data-motion-hero]");
if (motionHero) {
    const motion = matchMedia("(prefers-reduced-motion: no-preference)");
    const properties = ["--spot-x", "--spot-y", "--visual-x", "--visual-y"];
    let frame = 0;

    function resetHero() {
        cancelAnimationFrame(frame);
        for (const property of properties) motionHero.style.removeProperty(property);
    }

    motionHero.addEventListener("pointermove", (event) => {
        if (!motion.matches || event.pointerType !== "mouse") return;
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => {
            const bounds = motionHero.getBoundingClientRect();
            const x = (event.clientX - bounds.left) / bounds.width;
            const y = (event.clientY - bounds.top) / bounds.height;
            motionHero.style.setProperty("--spot-x", (x * 100) + "%");
            motionHero.style.setProperty("--spot-y", (y * 100) + "%");
            motionHero.style.setProperty("--visual-x", ((x - 0.5) * 17) + "px");
            motionHero.style.setProperty("--visual-y", ((y - 0.5) * 13) + "px");
        });
    }, {passive: true});
    motionHero.addEventListener("pointerleave", resetHero);
    motion.addEventListener("change", resetHero);
}

const trend = document.querySelector("[data-trend]");
if (trend) {
    const buttons = trend.querySelectorAll("[data-trend-range]");
    const panels = trend.querySelectorAll("[data-chart]");
    for (const button of buttons) {
        button.addEventListener("click", () => {
            for (const option of buttons) {
                option.setAttribute("aria-pressed", String(option === button));
            }
            for (const panel of panels) {
                panel.hidden = panel.dataset.chart !== button.dataset.trendRange;
            }
        });
    }
}

const attendanceForm = document.querySelector("#attendance-form");
if (attendanceForm) {
    const video = document.querySelector("#attendance-video");
    const status = document.querySelector("#attendance-status");
    const period = document.querySelector("#history-period");
    const summary = document.querySelector("#history-summary");
    const history = document.querySelector("#history-list");
    const startButton = document.querySelector("#start-camera");
    let stream = null;

    async function refreshHistory() {
        try {
            const url = new URL(attendanceForm.action);
            url.searchParams.set("period", period.value);
            const result = await jsonResponse(await fetch(url));
            summary.textContent = result.summary.total_events + " events since " + result.start +
                (result.truncated ? " (showing 100)" : "");
            history.replaceChildren();
            for (const item of result.events) {
                const demo = item.origin === "demo" || item.origin === "seed";
                appendLine(history, item.work_date + " · " + item.kind + " · employee " + item.employee_number +
                    (demo ? " · Demo" : ""));
            }
        } catch (error) {
            history.replaceChildren();
            summary.textContent = error.message;
        }
    }

    startButton.addEventListener("click", async () => {
        if (stream) {
            stream.getTracks().forEach((track) => track.stop());
            stream = null;
            video.hidden = true;
            startButton.textContent = "Start camera";
            return;
        }
        try {
            stream = await navigator.mediaDevices.getUserMedia({video: true, audio: false});
            video.srcObject = stream;
            video.hidden = false;
            startButton.textContent = "Stop camera";
        } catch {
            status.textContent = "Camera unavailable. Pick a photo instead.";
        }
    });

    attendanceForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const fields = new FormData(attendanceForm);
        const button = attendanceForm.querySelector("button[type=submit]");
        button.disabled = true;
        status.textContent = "Checking the image…";
        try {
            if (!fields.get("photo")?.size && stream && video.videoWidth) {
                const canvas = document.createElement("canvas");
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                canvas.getContext("2d").drawImage(video, 0, 0);
                const image = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
                if (image) fields.set("photo", image, "camera.jpg");
            }
            const result = await jsonResponse(await fetch(attendanceForm.action, {
                method: "POST", body: fields,
            }));
            status.textContent = "Recorded " + result.event.kind + " for " + result.event.work_date + ".";
            await refreshHistory();
        } catch (error) {
            status.textContent = error.message;
        } finally {
            button.disabled = false;
        }
    });
    period.addEventListener("change", refreshHistory);
    document.querySelector("#refresh-history").addEventListener("click", refreshHistory);
    window.addEventListener("pagehide", () => stream?.getTracks().forEach((track) => track.stop()));
    refreshHistory();
}
