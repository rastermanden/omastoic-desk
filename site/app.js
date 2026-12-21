(() => {
  const form = document.getElementById("waitlist-form");
  const statusEl = document.getElementById("waitlist-status");
  if (!form || !statusEl) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    statusEl.textContent = "Submitting reservation...";
    const payload = {
      email: document.getElementById("email").value.trim(),
      edition: document.getElementById("edition").value,
      notes: document.getElementById("notes").value.trim(),
      company_website: document.getElementById("company_website").value,
    };
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Unable to submit.");
      statusEl.textContent = "You are on the Batch 01 waitlist. No payment has been taken.";
      form.reset();
    } catch (err) {
      statusEl.textContent = err.message;
    }
  });
})();
