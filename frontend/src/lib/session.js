/**
 * Sign-in state, one per browser tab.
 *
 * Each tab keeps its own session, so signing in as a student in one tab doesn't sign a company
 * out in another. localStorage only remembers the latest sign-in, which a new tab starts from.
 */
const KEYS = ["token", "role", "company_id", "company_name", "student_id", "student_name", "name", "email", "albus_id"];
const READY = "albus_session_ready";

function init() {
  if (sessionStorage.getItem(READY)) return;
  sessionStorage.setItem(READY, "1");
  KEYS.forEach((k) => {
    const v = localStorage.getItem(k);
    if (v != null) sessionStorage.setItem(k, v);
  });
}

const session = {
  get(key) {
    init();
    return sessionStorage.getItem(key);
  },
  save(values) {
    init();
    KEYS.forEach((k) => {
      sessionStorage.removeItem(k);
      localStorage.removeItem(k);
    });
    Object.entries(values).forEach(([k, v]) => {
      if (!v || !KEYS.includes(k)) return;
      sessionStorage.setItem(k, v);
      localStorage.setItem(k, v);
    });
  },
  clear() {
    init();
    // Leave the remembered sign-in alone when it belongs to another tab.
    const mine = localStorage.getItem("token") === sessionStorage.getItem("token");
    KEYS.forEach((k) => {
      sessionStorage.removeItem(k);
      if (mine) localStorage.removeItem(k);
    });
  },
};

export default session;
