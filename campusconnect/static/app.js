document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') document.body.classList.remove('nav-open');
});

document.querySelectorAll('input[type="file"]').forEach((input) => {
  input.addEventListener('change', () => {
    const file = input.files && input.files[0];
    if (!file) return;
    if (file.size > 3 * 1024 * 1024) {
      input.value = '';
      window.alert('Please choose an image smaller than 3 MB.');
    }
  });
});
