document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.flash').forEach((item) => {
    window.setTimeout(() => item.classList.add('flash-hide'), 5500);
    window.setTimeout(() => item.remove(), 5900);
  });
});
