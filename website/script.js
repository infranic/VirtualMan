(function () {
  const root = document.documentElement;
  const pageLang = root.lang && root.lang.toLowerCase().startsWith("en") ? "en" : "zh";
  const text = {
    zh: {
      themeLight: "切换到浅色主题",
      themeDark: "切换到深色主题",
      menuOpen: "打开菜单",
      menuClose: "关闭菜单",
      copied: "已复制",
      copyFailed: "复制失败",
      demoDefault: "默认版本",
      demoCn: "中文版本",
      audioOn: "关闭视频声音",
      audioOff: "开启视频声音",
      play: "播放视频",
      pause: "暂停视频",
      architecture: {
        input: {
          kicker: "输入素材",
          title: "输入素材先进入任务配置。",
          body: "VirtualMan 不提供人像或声音素材，只处理用户提供的参考视频、文案或语音。",
          input: "参考视频、文案或音频",
          output: "可提交的任务素材"
        },
        skill: {
          kicker: "Agent Skill",
          title: "Agent Skill 负责请求编排，不承载模型实现。",
          body: "它将输入素材转换为 Provider 请求，并管理提交、轮询、下载与本地校验。",
          input: "参考视频、文案或音频",
          output: "任务 ID、视频和任务记录"
        },
        contract: {
          kicker: "Provider API",
          title: "Provider API 定义后端适配边界。",
          body: "Agent Skill 只依赖提交、查询和下载接口；Duix 或其他数字人服务都可以在这一层适配。",
          input: "生成请求",
          output: "任务状态和结果地址"
        },
        gateway: {
          kicker: "默认 Gateway",
          title: "duix-gateway 是默认 Provider 实现。",
          body: "它负责鉴权、端口预检、任务代理和结果访问，并对外保持统一的 Provider API。",
          input: "Provider API 请求",
          output: "任务代理和结果下载"
        },
        backend: {
          kicker: "数字人后端",
          title: "数字人后端负责实际渲染。",
          body: "TTS、ASR 和 Duix.Avatar 处理声音、口型和画面；这些运行时实现不会写入 Agent Skill。",
          input: "文本或音频、人物素材",
          output: "带音视频流的 MP4"
        },
      manifest: {
          kicker: "任务记录",
          title: "每次出片都留下一份记录。",
          body: "任务记录保存任务 ID、provider 响应、输入哈希和检查结果，普通使用者不需要手动处理。",
          input: "视频文件和检查结果",
          output: "MP4 + 任务记录"
      }
      }
    },
    en: {
      themeLight: "Switch to light theme",
      themeDark: "Switch to dark theme",
      menuOpen: "Open menu",
      menuClose: "Close menu",
      copied: "Copied",
      copyFailed: "Copy failed",
      demoDefault: "Default version",
      demoCn: "Chinese version",
      audioOn: "Mute video",
      audioOff: "Unmute video",
      play: "Play video",
      pause: "Pause video",
      architecture: {
        input: {
          kicker: "Input media",
          title: "Input media enters the job configuration first.",
          body: "VirtualMan does not ship face or voice assets. It works with reference video, scripts, or speech audio provided by the user.",
          input: "Reference video, script, or audio",
          output: "Prepared job payload"
        },
        skill: {
          kicker: "Agent Skill",
          title: "The Agent Skill orchestrates requests, not model runtime.",
          body: "It converts input media into Provider requests and manages submit, polling, download, and local validation.",
          input: "Reference video, script, or audio",
          output: "Job ID, video file, and task record"
        },
        contract: {
          kicker: "Provider API",
          title: "The Provider API defines the backend boundary.",
          body: "The Skill only depends on submit, status, and download endpoints. Duix or any compatible digital-human service can be adapted behind this layer.",
          input: "Generation request",
          output: "Job status and result URL"
        },
        gateway: {
          kicker: "Default Gateway",
          title: "duix-gateway is the default Provider implementation.",
          body: "It handles authentication, port checks, job proxying, and result access while exposing the same Provider API.",
          input: "Provider API request",
          output: "Proxied job and result download"
        },
        backend: {
          kicker: "Digital-human backend",
          title: "The backend performs the actual rendering.",
          body: "TTS, ASR, and Duix.Avatar process voice, lip sync, and frames. These runtime details stay outside the Agent Skill.",
          input: "Text or audio, reference media",
          output: "MP4 with audio and video streams"
        },
      manifest: {
          kicker: "Task record",
          title: "Every render leaves a traceable record.",
          body: "The task record stores the job ID, provider response, input hashes, and validation summary. Most users do not need to handle it manually.",
          input: "Video file and validation result",
          output: "MP4 + task record"
      }
      }
    }
  }[pageLang];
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
      button.setAttribute("aria-label", isDark ? text.themeLight : text.themeDark);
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

  const workflowStage = document.querySelector(".workflow-stage[data-flow-current]");
  if (workflowStage) {
    const workflowAutoTargets = ["inputs", "submit", "poll", "validate", "result"];
    const workflowShouldReduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const workflowTargets = workflowStage.querySelectorAll("[data-flow-target]");
    let workflowAutoIndex = Math.max(
      0,
      workflowAutoTargets.indexOf(workflowStage.dataset.flowCurrent || "inputs")
    );
    let workflowAutoTimer = 0;
    let workflowResumeTimer = 0;

    function setWorkflowTarget(target) {
      const autoIndex = workflowAutoTargets.indexOf(target);
      if (autoIndex >= 0) workflowAutoIndex = autoIndex;
      workflowStage.dataset.flowCurrent = target;
      workflowTargets.forEach((item) => {
        item.classList.toggle("is-active", item.dataset.flowTarget === target);
      });
    }

    function stopWorkflowAuto() {
      window.clearInterval(workflowAutoTimer);
      workflowAutoTimer = 0;
      workflowStage.dataset.flowAutoplay = "paused";
    }

    function startWorkflowAuto() {
      if (workflowShouldReduceMotion || workflowAutoTimer) return;
      workflowStage.dataset.flowAutoplay = "running";
      workflowAutoTimer = window.setInterval(() => {
        workflowAutoIndex = (workflowAutoIndex + 1) % workflowAutoTargets.length;
        setWorkflowTarget(workflowAutoTargets[workflowAutoIndex]);
      }, 2400);
    }

    function pauseWorkflowAutoTemporarily(delay = 5000) {
      stopWorkflowAuto();
      window.clearTimeout(workflowResumeTimer);
      if (!workflowShouldReduceMotion) {
        workflowResumeTimer = window.setTimeout(startWorkflowAuto, delay);
      }
    }

    workflowStage.addEventListener("pointerenter", stopWorkflowAuto);
    workflowStage.addEventListener("pointerleave", startWorkflowAuto);
    workflowStage.addEventListener("focusin", stopWorkflowAuto);
    workflowStage.addEventListener("focusout", () => {
      window.setTimeout(() => {
        if (!workflowStage.contains(document.activeElement)) startWorkflowAuto();
      }, 0);
    });
    workflowTargets.forEach((item) => {
      item.addEventListener("click", () => {
        setWorkflowTarget(item.dataset.flowTarget || "inputs");
        pauseWorkflowAutoTemporarily();
      });
    });
    setWorkflowTarget(workflowStage.dataset.flowCurrent || "inputs");
    startWorkflowAuto();
  }

  const architectureLab = document.querySelector(".architecture-lab");
  if (architectureLab) {
    const architectureDetails = text.architecture;
    const architectureTargets = architectureLab.querySelectorAll("[data-arch-target]");
    const detailKicker = document.getElementById("arch-detail-kicker");
    const detailTitle = document.getElementById("arch-detail-title");
    const detailBody = document.getElementById("arch-detail-body");
    const detailInput = document.getElementById("arch-detail-input");
    const detailOutput = document.getElementById("arch-detail-output");
    const architectureAutoTargets = ["skill", "contract", "gateway", "backend", "manifest"];
    const shouldReduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let architectureAutoIndex = Math.max(
      0,
      architectureAutoTargets.indexOf(architectureLab.dataset.archCurrent || "skill")
    );
    let architectureAutoTimer = 0;
    let architectureResumeTimer = 0;

    function setArchitectureTarget(target) {
      const detail = architectureDetails[target] || architectureDetails.skill;
      const relatedTarget = target === "backend" ? "gateway" : target;
      const autoIndex = architectureAutoTargets.indexOf(target);
      if (autoIndex >= 0) architectureAutoIndex = autoIndex;
      architectureLab.dataset.archCurrent = target;
      architectureTargets.forEach((item) => {
        const isActive = item.dataset.archTarget === target || item.dataset.archTarget === relatedTarget;
        item.classList.toggle("is-active", isActive);
        if (item.getAttribute("role") === "tab") {
          item.setAttribute("aria-selected", String(item.dataset.archTarget === relatedTarget));
        }
      });
      if (detailKicker) detailKicker.textContent = detail.kicker;
      if (detailTitle) detailTitle.textContent = detail.title;
      if (detailBody) detailBody.textContent = detail.body;
      if (detailInput) detailInput.textContent = detail.input;
      if (detailOutput) detailOutput.textContent = detail.output;
    }

    function stopArchitectureAuto() {
      window.clearInterval(architectureAutoTimer);
      architectureAutoTimer = 0;
      architectureLab.dataset.archAutoplay = "paused";
    }

    function startArchitectureAuto() {
      if (shouldReduceMotion || architectureAutoTimer) return;
      architectureLab.dataset.archAutoplay = "running";
      architectureAutoTimer = window.setInterval(() => {
        architectureAutoIndex = (architectureAutoIndex + 1) % architectureAutoTargets.length;
        setArchitectureTarget(architectureAutoTargets[architectureAutoIndex]);
      }, 3000);
    }

    function pauseArchitectureAutoTemporarily(delay = 7000) {
      stopArchitectureAuto();
      window.clearTimeout(architectureResumeTimer);
      if (!shouldReduceMotion) {
        architectureResumeTimer = window.setTimeout(startArchitectureAuto, delay);
      }
    }

    architectureTargets.forEach((item) => {
      item.addEventListener("click", () => {
        setArchitectureTarget(item.dataset.archTarget || "skill");
        pauseArchitectureAutoTemporarily();
      });
    });
    architectureLab.querySelectorAll('[role="tab"]').forEach((tab) => {
      tab.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          setArchitectureTarget(tab.dataset.archTarget || "skill");
          pauseArchitectureAutoTemporarily();
        }
      });
    });
    architectureLab.addEventListener("pointerenter", stopArchitectureAuto);
    architectureLab.addEventListener("pointerleave", startArchitectureAuto);
    architectureLab.addEventListener("focusin", stopArchitectureAuto);
    architectureLab.addEventListener("focusout", () => {
      window.setTimeout(() => {
        if (!architectureLab.contains(document.activeElement)) startArchitectureAuto();
      }, 0);
    });
    setArchitectureTarget(architectureLab.dataset.archCurrent || "skill");
    startArchitectureAuto();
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
      const card = button.closest("[data-command-card]");
      let code = "";
      if (card) {
        const directCode = Array.from(card.children).find((child) => child.matches && child.matches("code"));
        const codeElement = directCode || card.querySelector("code");
        code = codeElement ? codeElement.innerText : "";
      }
      const original = button.textContent;
      try {
        await copyText(code);
        button.classList.add("copied");
        button.textContent = text.copied;
      } catch (error) {
        button.textContent = text.copyFailed;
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
      hamburger.setAttribute("aria-label", open ? text.menuClose : text.menuOpen);
    });
    mobileMenu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        mobileMenu.classList.remove("open");
        hamburger.setAttribute("aria-expanded", "false");
        hamburger.setAttribute("aria-label", text.menuOpen);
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
      label: text.demoDefault,
      src: "assets/demo-digital-human.mp4",
      poster: "assets/demo-digital-human-poster.jpg"
    },
    cn: {
      label: text.demoCn,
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
    demoAudioToggle.setAttribute("aria-label", isMuted ? text.audioOff : text.audioOn);
    demoAudioToggle.title = isMuted ? text.audioOff : text.audioOn;
    demoCard.classList.toggle("is-audio-on", !isMuted);
  }

  function setDemoPlayback(isPaused) {
    if (!demoCard || !demoPlayToggle) {
      return;
    }
    demoCard.classList.toggle("is-paused", isPaused);
    demoPlayToggle.setAttribute("aria-label", isPaused ? text.play : text.pause);
    demoPlayToggle.title = isPaused ? text.play : text.pause;
  }

  function setDemoProgress() {
    if (!demoVideo || !demoProgress || !Number.isFinite(demoVideo.duration) || demoVideo.duration <= 0) {
      return;
    }
    const progress = Math.min(1000, Math.max(0, (demoVideo.currentTime / demoVideo.duration) * 1000));
    demoProgress.value = String(progress);
    demoProgress.style.setProperty("--demo-progress", `${progress / 10}%`);
    demoProgress.setAttribute(
      "aria-valuetext",
      `${formatDemoTime(demoVideo.currentTime)} / ${formatDemoTime(demoVideo.duration)}`
    );
  }

  function formatDemoTime(seconds) {
    const rounded = Math.max(0, Math.floor(seconds));
    const minutes = Math.floor(rounded / 60);
    const remainder = String(rounded % 60).padStart(2, "0");
    return `${minutes}:${remainder}`;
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
      demoProgress.setAttribute(
        "aria-valuetext",
        `${formatDemoTime(demoVideo.currentTime)} / ${formatDemoTime(demoVideo.duration)}`
      );
    });
  }

  demoVersionButtons.forEach((button) => {
    button.addEventListener("click", () => {
      setDemoVariant(button.dataset.demoVariant || "default");
    });
  });
}());
