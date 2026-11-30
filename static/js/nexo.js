// nexo. — utilidades de interfaz
document.addEventListener("DOMContentLoaded", () => {
  // Bajar al final del chat
  const chat = document.querySelector(".chat");
  if (chat) chat.scrollTop = chat.scrollHeight;

  // Contador de caracteres para campos con maxlength
  document.querySelectorAll("textarea[maxlength]").forEach((el) => {
    const counter = document.createElement("div");
    counter.className = "form-text text-end";
    const update = () => (counter.textContent = `${el.value.length}/${el.maxLength}`);
    el.after(counter);
    el.addEventListener("input", update);
    update();
  });

  // Confirmación para acciones destructivas
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("click", (e) => {
      if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
  });

  // Vista previa de imágenes antes de subir
  document.querySelectorAll('input[type="file"][accept^="image"]').forEach((input) => {
    input.addEventListener("change", () => {
      const file = input.files[0];
      if (!file) return;
      let img = input.parentElement.querySelector("img.preview");
      if (!img) {
        img = document.createElement("img");
        img.className = "preview rounded mt-2";
        img.style.maxHeight = "140px";
        input.parentElement.appendChild(img);
      }
      img.src = URL.createObjectURL(file);
    });
  });

  // Copiar al portapapeles (bandeja simulada)
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        const old = btn.innerHTML;
        btn.innerHTML = '<i class="bi bi-check2"></i> Copiado';
        setTimeout(() => (btn.innerHTML = old), 1500);
      } catch (e) { /* sin permisos de portapapeles */ }
    });
  });
});
