const form = document.getElementById("lesson-form");
const urlInput = document.getElementById("video-url");
const submitBtn = document.getElementById("submit-btn");
const btnText = document.getElementById("btn-text");
const status = document.getElementById("status");

function setStatus(message, type) {
  status.className = "status" + (type ? " " + type : "");
  status.innerHTML = "";

  if (type === "loading") {
    const spinner = document.createElement("div");
    spinner.className = "spinner";
    status.appendChild(spinner);
  }

  const text = document.createElement("span");
  text.textContent = message;
  status.appendChild(text);
}

function extractFilename(disposition) {
  if (!disposition) return "transcript.md";
  const match = disposition.match(/filename="?([^"]+)"?/);
  return match ? match[1] : "transcript.md";
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const url = urlInput.value.trim();
  if (!url) return;

  submitBtn.disabled = true;
  btnText.textContent = "Working...";
  setStatus("Fetching title and transcript...", "loading");

  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.error || "Something went wrong.");
    }

    const disposition = response.headers.get("Content-Disposition");
    const filename = extractFilename(disposition);
    const blob = await response.blob();

    const downloadUrl = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = downloadUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(downloadUrl);

    setStatus(`Downloaded ${filename}`, "success");
    urlInput.value = "";
  } catch (err) {
    setStatus(err.message, "error");
  } finally {
    submitBtn.disabled = false;
    btnText.textContent = "Extract & Download";
  }
});
