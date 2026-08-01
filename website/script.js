(function () {
  const root = document.documentElement;
  const storageKey = "virtualman-theme";
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");
  const themeButtons = [
    document.getElementById("theme-toggle"),
    document.getElementById("theme-toggle-mobile")
  ].filter(Boolean);

  let savedTheme = null;
  try {
    savedTheme = localStorage.getItem(storageKey);
  } catch (error) {
    savedTheme = null;
  }

  function setTheme(theme, persist) {
    const isDark = theme === "dark";
    if (isDark) {
      root.setAttribute("data-theme", "dark");
    } else {
      root.removeAttribute("data-theme");
    }
    themeButtons.forEach((button) => {
      button.setAttribute("aria-pressed", String(isDark));
      button.setAttribute("aria-label", isDark ? "切换到浅色主题" : "切换到深色主题");
    });
    if (persist) {
      try {
        localStorage.setItem(storageKey, theme);
      } catch (error) {
        /* Ignore storage failures in private browsing contexts. */
      }
    }
  }

  setTheme(savedTheme || (systemDark.matches ? "dark" : "light"), false);

  themeButtons.forEach((button) => {
    button.addEventListener("click", () => {
      setTheme(root.hasAttribute("data-theme") ? "light" : "dark", true);
    });
  });

  if (!savedTheme && systemDark.addEventListener) {
    systemDark.addEventListener("change", (event) => {
      setTheme(event.matches ? "dark" : "light", false);
    });
  }

  const revealItems = document.querySelectorAll(".reveal");
  function reveal(item) {
    const delay = item.dataset.revealDelay || 0;
    item.style.transitionDelay = `${delay}ms`;
    item.classList.add("in");
  }

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) {
    revealItems.forEach(reveal);
  } else {
    const observer = new IntersectionObserver((entries, instance) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          reveal(entry.target);
          instance.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    revealItems.forEach((item) => observer.observe(item));
  }

  async function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    const textArea = document.createElement("textarea");
    textArea.value = text;
    textArea.style.position = "fixed";
    textArea.style.opacity = "0";
    document.body.appendChild(textArea);
    textArea.select();
    document.execCommand("copy");
    textArea.remove();
  }

  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
      const card = button.closest(".code-card");
      const code = card ? card.querySelector("code").innerText : "";
      const original = button.textContent;
      try {
        await copyText(code);
        button.classList.add("copied");
        button.textContent = "已复制";
      } catch (error) {
        button.textContent = "复制失败";
      }
      window.setTimeout(() => {
        button.classList.remove("copied");
        button.textContent = original;
      }, 1600);
    });
  });

  const hamburger = document.getElementById("hamburger");
  const mobileMenu = document.getElementById("mobile-menu");
  if (hamburger && mobileMenu) {
    hamburger.addEventListener("click", () => {
      const open = mobileMenu.classList.toggle("open");
      hamburger.setAttribute("aria-expanded", open ? "true" : "false");
      hamburger.setAttribute("aria-label", open ? "关闭菜单" : "打开菜单");
    });
    mobileMenu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        mobileMenu.classList.remove("open");
        hamburger.setAttribute("aria-expanded", "false");
        hamburger.setAttribute("aria-label", "打开菜单");
      });
    });
  }

  const demoCard = document.querySelector(".demo-card");
  const demoVideo = document.getElementById("demo-video");
  const demoAudioToggle = document.getElementById("demo-audio-toggle");
  const demoAudioState = document.getElementById("demo-audio-state");

  function setDemoAudio(isMuted) {
    if (!demoCard || !demoVideo || !demoAudioToggle || !demoAudioState) {
      return;
    }
    demoVideo.muted = isMuted;
    demoAudioToggle.setAttribute("aria-pressed", String(!isMuted));
    demoAudioToggle.setAttribute("aria-label", isMuted ? "开启视频声音" : "关闭视频声音");
    demoAudioToggle.title = isMuted ? "开启视频声音" : "关闭视频声音";
    demoCard.classList.toggle("is-audio-on", !isMuted);
    demoAudioState.textContent = isMuted ? "静音播放" : "有声播放";
  }

  if (demoVideo && demoAudioToggle) {
    setDemoAudio(true);
    demoAudioToggle.addEventListener("click", async () => {
      const nextMuted = !demoVideo.muted;
      setDemoAudio(nextMuted);
      if (!nextMuted) {
        try {
          await demoVideo.play();
        } catch (error) {
          setDemoAudio(true);
        }
      }
    });
  }
}());
