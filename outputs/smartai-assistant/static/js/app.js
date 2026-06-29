const root = document.documentElement;
const savedTheme = localStorage.getItem("smartai-theme");

if (savedTheme) {
  root.dataset.theme = savedTheme;
} else if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
  root.dataset.theme = "dark";
}

window.addEventListener("load", () => {
  document.getElementById("loadingScreen")?.classList.add("hide");
});

document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
  button.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    localStorage.setItem("smartai-theme", next);
  });
});

const navToggle = document.querySelector("[data-nav-toggle]");
const navLinks = document.getElementById("navLinks");
if (navToggle && navLinks) {
  navToggle.addEventListener("click", () => {
    navLinks.classList.toggle("open");
    document.getElementById("navActions")?.classList.toggle("open");
    navToggle.setAttribute("aria-expanded", String(navLinks.classList.contains("open")));
  });
}

const siteNav = document.getElementById("siteNav");
if (siteNav) {
  window.addEventListener(
    "scroll",
    () => {
      siteNav.classList.toggle("scrolled", window.scrollY > 16);
    },
    { passive: true }
  );
}

document.querySelectorAll(".nav-links a").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-links a").forEach((item) => item.classList.remove("active"));
    link.classList.add("active");
    navLinks?.classList.remove("open");
    document.getElementById("navActions")?.classList.remove("open");
    navToggle?.setAttribute("aria-expanded", "false");
  });
});

const sideLinks = Array.from(document.querySelectorAll(".side-nav a"));
const exactSideLink = sideLinks.find((link) => {
  const linkUrl = new URL(link.href, window.location.origin);
  return linkUrl.pathname === window.location.pathname && linkUrl.search === window.location.search && !linkUrl.hash;
});
const fallbackSideLink = sideLinks.find((link) => {
  const linkUrl = new URL(link.href, window.location.origin);
  return linkUrl.pathname === window.location.pathname && !linkUrl.search && !linkUrl.hash;
});
(exactSideLink || fallbackSideLink)?.classList.add("active");

document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    const search = document.querySelector(".global-search input") || document.getElementById("conversationSearch");
    search?.focus();
  }
});

document.querySelectorAll("[data-sidebar-toggle]").forEach((button) => {
  button.addEventListener("click", () => {
    document.getElementById("appSidebar")?.classList.toggle("open");
  });
});

async function signOutFirebaseIfPossible() {
  const config = window.firebaseConfig || {};
  if (!(config.apiKey && config.authDomain && config.projectId && config.appId)) return;
  try {
    const appModule = await import("https://www.gstatic.com/firebasejs/10.12.4/firebase-app.js");
    const authModule = await import("https://www.gstatic.com/firebasejs/10.12.4/firebase-auth.js");
    const app = appModule.getApps().length ? appModule.getApps()[0] : appModule.initializeApp(config);
    await authModule.signOut(authModule.getAuth(app));
  } catch (error) {
    console.warn("Firebase sign-out skipped", error);
  }
}

document.querySelectorAll("[data-logout]").forEach((button) => {
  button.addEventListener("click", async () => {
    button.disabled = true;
    await signOutFirebaseIfPossible();
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.href = "/";
  });
});

const reveals = document.querySelectorAll(".reveal");
if (reveals.length) {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12 }
  );
  reveals.forEach((item) => observer.observe(item));
}

document.querySelectorAll("[data-count]").forEach((counter) => {
  const target = Number(counter.dataset.count || 0);
  let value = 0;
  const step = Math.max(1, Math.ceil(target / 45));
  const timer = setInterval(() => {
    value += step;
    if (value >= target) {
      value = target;
      clearInterval(timer);
    }
    counter.textContent = `${value}${target === 100 ? "%" : "+"}`;
  }, 28);
});

const modal = document.getElementById("smartModal");
document.querySelectorAll("[data-modal-title]").forEach((button) => {
  button.addEventListener("click", () => {
    document.getElementById("modalTitle").textContent = button.dataset.modalTitle || "";
    document.getElementById("modalBody").textContent = button.dataset.modalBody || "";
    modal?.showModal();
  });
});

document.querySelector("[data-modal-close]")?.addEventListener("click", () => {
  modal?.close();
});

const greetingTarget = document.querySelector("[data-greeting]");
if (greetingTarget) {
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good Morning" : hour < 17 ? "Good Afternoon" : "Good Evening";
  greetingTarget.textContent = greetingTarget.textContent.replace("Good Day", greeting);
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return response.json();
}

const profileForm = document.getElementById("profileForm");
if (profileForm) {
  profileForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(profileForm).entries());
    const result = await postJson("/api/profile", data);
    toast(result.message, result.success);
  });
}

const settingsForm = document.getElementById("settingsForm");
if (settingsForm) {
  settingsForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(settingsForm).entries());
    data.notifications = Boolean(settingsForm.elements.notifications.checked);
    const result = await postJson("/api/settings", data);
    if (data.theme) {
      root.dataset.theme = data.theme === "system" ? "" : data.theme;
      localStorage.setItem("smartai-theme", data.theme);
    }
    toast(result.message, result.success);
  });
}

function toast(message, success = true) {
  const existing = document.querySelector(".toast");
  existing?.remove();
  const element = document.createElement("div");
  element.className = `toast ${success ? "success" : "error"}`;
  element.textContent = message;
  Object.assign(element.style, {
    position: "fixed",
    right: "18px",
    bottom: "18px",
    zIndex: 60,
    padding: "14px 16px",
    borderRadius: "8px",
    background: success ? "var(--success)" : "var(--danger)",
    color: "white",
    fontWeight: "800",
    boxShadow: "var(--shadow)",
  });
  document.body.appendChild(element);
  setTimeout(() => element.remove(), 3200);
}

window.smartai = { postJson, toast };
