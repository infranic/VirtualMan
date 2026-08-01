(function () {
  const revealItems = document.querySelectorAll('.reveal');
  const reveal = (item) => {
    const delay = item.dataset.revealDelay || 0;
    item.style.transitionDelay = `${delay}ms`;
    item.classList.add('is-visible');
  };

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries, instance) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          reveal(entry.target);
          instance.unobserve(entry.target);
        }
      });
    }, { threshold: 0.14 });
    revealItems.forEach((item) => observer.observe(item));
  } else {
    revealItems.forEach(reveal);
  }

  const copyButton = document.querySelector('.copy-button');
  const command = document.querySelector('#copy-command');
  const feedback = document.querySelector('.copy-feedback');
  if (copyButton && command && feedback) {
    copyButton.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(command.innerText);
        feedback.textContent = 'Copied to clipboard.';
        copyButton.textContent = 'Copied';
        window.setTimeout(() => {
          feedback.textContent = '';
          copyButton.textContent = 'Copy command';
        }, 2400);
      } catch (error) {
        feedback.textContent = 'Select the command and copy it manually.';
      }
    });
  }
}());
