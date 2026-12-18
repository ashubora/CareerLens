document.querySelectorAll("form").forEach((form) =>
  form.addEventListener("submit", () => {
    const b = form.querySelector('button[type="submit"],button:not([type])');
    if (b && form.action.includes("/analyze")) {
      b.disabled = true;
      b.textContent = "Analyzing…";
    }
  }),
);
