const config = window.firebaseConfig || {};
const form = document.getElementById("authForm");
const message = document.getElementById("formMessage");
const googleButton = document.querySelector("[data-google-login]");

let firebaseRuntime = null;
let restoringSession = false;

function hasFirebaseConfig() {
  return Boolean(config.apiKey && config.authDomain && config.projectId && config.appId);
}

function friendlyAuthError(error) {
  const code = error?.code || "";
  const text = error?.message || "Authentication failed. Please try again.";
  const messages = {
    "auth/account-exists-with-different-credential": "This email already uses another sign-in method.",
    "auth/email-already-in-use": "An account already exists with this email.",
    "auth/invalid-credential": "The email or password is incorrect.",
    "auth/invalid-email": "Enter a valid email address.",
    "auth/network-request-failed": "Network error. Check your connection and try again.",
    "auth/popup-blocked": "The Google popup was blocked. Allow popups and try again.",
    "auth/popup-closed-by-user": "Google sign-in was cancelled.",
    "auth/too-many-requests": "Too many attempts. Please wait a moment and try again.",
    "auth/unauthorized-domain": "This domain is not authorized in Firebase Authentication settings.",
    "auth/user-disabled": "This account has been disabled.",
    "auth/user-not-found": "No account exists with this email.",
    "auth/weak-password": "Use a stronger password with at least 6 characters.",
    "auth/wrong-password": "The password is incorrect.",
  };
  return messages[code] || text.replace(/^Firebase:\s*/i, "");
}

function setMessage(text, success = false) {
  if (!message) return;
  message.textContent = text;
  message.classList.toggle("success", success);
  message.classList.toggle("error", Boolean(text) && !success);
}

function setButtonState(button, state) {
  if (!button) return;
  button.classList.remove("loading", "success", "error");
  if (state) button.classList.add(state);
  button.disabled = state === "loading" || state === "disabled";
  button.setAttribute("aria-busy", String(state === "loading"));
}

async function loadFirebase() {
  if (firebaseRuntime) return firebaseRuntime;
  if (!hasFirebaseConfig()) {
    throw new Error("Firebase is not configured. Add your Firebase values to .env.");
  }

  const appModule = await import("https://www.gstatic.com/firebasejs/10.12.4/firebase-app.js");
  const authModule = await import("https://www.gstatic.com/firebasejs/10.12.4/firebase-auth.js");
  const app = appModule.getApps().length ? appModule.getApps()[0] : appModule.initializeApp(config);
  const auth = authModule.getAuth(app);
  await authModule.setPersistence(auth, authModule.browserLocalPersistence);

  firebaseRuntime = { auth, authModule };
  return firebaseRuntime;
}

async function createBackendSessionFromUser(user, role) {
  if (!user) throw new Error("Invalid Firebase user.");
  const idToken = await user.getIdToken(true);
  const response = await fetch("/api/auth/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ idToken, role }),
  });
  const result = await response.json();
  if (!result.success) {
    throw new Error(result.message || "Could not create SmartAI session.");
  }
  return result;
}

async function finishAuth(user, role, successMessage = "Authentication successful.") {
  await createBackendSessionFromUser(user, role);
  setMessage(successMessage, true);
  window.location.href = "/dashboard";
}

async function restoreExistingSession() {
  if (!form || !hasFirebaseConfig()) return;
  try {
    const { auth, authModule } = await loadFirebase();
    authModule.onAuthStateChanged(auth, async (user) => {
      if (!user || restoringSession) return;
      restoringSession = true;
      setMessage("Restoring your SmartAI session...", true);
      try {
        await createBackendSessionFromUser(user);
        window.location.href = "/dashboard";
      } catch (error) {
        console.warn("Session restore failed", error);
        setMessage("");
      } finally {
        restoringSession = false;
      }
    });
  } catch (error) {
    console.warn("Firebase session restore skipped", error);
  }
}

form?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submitButton = form.querySelector("button[type='submit']");
  const mode = form.dataset.mode;
  const data = Object.fromEntries(new FormData(form).entries());

  try {
    setMessage("");
    setButtonState(submitButton, "loading");
    const { auth, authModule } = await loadFirebase();

    if (mode === "forgot") {
      await authModule.sendPasswordResetEmail(auth, data.email);
      setButtonState(submitButton, "success");
      setMessage("Password reset email sent. Check your inbox.", true);
      return;
    }

    if (mode === "signup") {
      if (data.password !== data.confirm_password) {
        throw new Error("Passwords do not match.");
      }
      const credential = await authModule.createUserWithEmailAndPassword(auth, data.email, data.password);
      await authModule.updateProfile(credential.user, { displayName: data.name });
      await authModule.sendEmailVerification(credential.user);
      await finishAuth(credential.user, data.role, "Account created. Verification email sent.");
      return;
    }

    const credential = await authModule.signInWithEmailAndPassword(auth, data.email, data.password);
    await finishAuth(credential.user, null, "Welcome back.");
  } catch (error) {
    setButtonState(submitButton, "error");
    setMessage(friendlyAuthError(error));
  } finally {
    if (submitButton?.classList.contains("loading")) setButtonState(submitButton, "");
  }
});

googleButton?.addEventListener("click", async () => {
  try {
    setMessage("");
    setButtonState(googleButton, "loading");
    const { auth, authModule } = await loadFirebase();
    const provider = new authModule.GoogleAuthProvider();
    provider.addScope("email");
    provider.addScope("profile");
    provider.setCustomParameters({ prompt: "select_account" });
    const credential = await authModule.signInWithPopup(auth, provider);
    await finishAuth(credential.user, null, "Google sign-in successful.");
  } catch (error) {
    setButtonState(googleButton, "error");
    setMessage(friendlyAuthError(error));
  } finally {
    if (googleButton?.classList.contains("loading")) setButtonState(googleButton, "");
  }
});

document.querySelectorAll("[data-password-toggle]").forEach((button) => {
  button.addEventListener("click", () => {
    const input = button.closest(".password-field")?.querySelector("input");
    if (!input) return;
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    button.textContent = show ? "Hide" : "Show";
    button.setAttribute("aria-label", show ? "Hide password" : "Show password");
  });
});

if (!hasFirebaseConfig()) {
  setMessage("Firebase is not configured for client auth. Update .env with your Firebase project values.");
  document.querySelectorAll("button[data-google-login], button[type='submit']").forEach((button) => {
    setButtonState(button, "disabled");
  });
} else {
  restoreExistingSession();
}
