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
  const demoPlayToggle = document.getElementById("demo-play-toggle");
  const demoProgress = document.getElementById("demo-progress");
  const demoAudioToggle = document.getElementById("demo-audio-toggle");
  const demoVersionLabel = document.getElementById("demo-version-label");
  const demoVersionButtons = document.querySelectorAll("[data-demo-variant]");
  const demoVariants = {
    default: {
      label: "默认版本",
      src: "assets/demo-digital-human.mp4",
      poster: "assets/demo-digital-human-poster.jpg"
    },
    cn: {
      label: "中文版本",
      src: "assets/demo-digital-human-cn.mp4",
      poster: "assets/demo-digital-human-cn-poster.jpg"
    }
  };

  function setDemoAudio(isMuted) {
    if (!demoCard || !demoVideo || !demoAudioToggle) {
      return;
    }
    demoVideo.muted = isMuted;
    demoAudioToggle.setAttribute("aria-pressed", String(!isMuted));
    demoAudioToggle.setAttribute("aria-label", isMuted ? "开启视频声音" : "关闭视频声音");
    demoAudioToggle.title = isMuted ? "开启视频声音" : "关闭视频声音";
    demoCard.classList.toggle("is-audio-on", !isMuted);
  }

  function setDemoPlayback(isPaused) {
    if (!demoCard || !demoPlayToggle) {
      return;
    }
    demoCard.classList.toggle("is-paused", isPaused);
    demoPlayToggle.setAttribute("aria-label", isPaused ? "播放视频" : "暂停视频");
    demoPlayToggle.title = isPaused ? "播放视频" : "暂停视频";
  }

  function setDemoProgress() {
    if (!demoVideo || !demoProgress || !Number.isFinite(demoVideo.duration) || demoVideo.duration <= 0) {
      return;
    }
    const progress = Math.min(1000, Math.max(0, (demoVideo.currentTime / demoVideo.duration) * 1000));
    demoProgress.value = String(progress);
    demoProgress.style.setProperty("--demo-progress", `${progress / 10}%`);
  }

  async function setDemoVariant(variantName) {
    const variant = demoVariants[variantName] || demoVariants.default;
    if (!demoVideo || !demoVersionLabel) {
      return;
    }

    const wasMuted = demoVideo.muted;
    const wasPaused = demoVideo.paused;
    const source = demoVideo.querySelector("source");

    if (source && source.getAttribute("src") !== variant.src) {
      source.setAttribute("src", variant.src);
      demoVideo.poster = variant.poster;
      demoVideo.load();
      setDemoProgress();
    }

    demoVersionLabel.textContent = variant.label;
    demoVersionButtons.forEach((button) => {
      const isActive = button.dataset.demoVariant === variantName;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-pressed", String(isActive));
    });
    setDemoAudio(wasMuted);

    if (!wasPaused) {
      try {
        await demoVideo.play();
        setDemoPlayback(false);
      } catch (error) {
        setDemoAudio(true);
        setDemoPlayback(true);
      }
    } else {
      setDemoPlayback(true);
    }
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

  if (demoVideo && demoPlayToggle) {
    setDemoPlayback(demoVideo.paused);
    demoPlayToggle.addEventListener("click", async () => {
      if (demoVideo.paused) {
        try {
          await demoVideo.play();
        } catch (error) {
          setDemoAudio(true);
        }
      } else {
        demoVideo.pause();
      }
    });
    demoVideo.addEventListener("play", () => setDemoPlayback(false));
    demoVideo.addEventListener("pause", () => setDemoPlayback(true));
  }

  if (demoVideo && demoProgress) {
    demoVideo.addEventListener("loadedmetadata", setDemoProgress);
    demoVideo.addEventListener("timeupdate", setDemoProgress);
    demoProgress.addEventListener("input", () => {
      if (!Number.isFinite(demoVideo.duration) || demoVideo.duration <= 0) {
        return;
      }
      const progress = Number(demoProgress.value);
      demoVideo.currentTime = (progress / 1000) * demoVideo.duration;
      demoProgress.style.setProperty("--demo-progress", `${progress / 10}%`);
    });
  }

  demoVersionButtons.forEach((button) => {
    button.addEventListener("click", () => {
      setDemoVariant(button.dataset.demoVariant || "default");
    });
  });
}());
