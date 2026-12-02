import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import api from "../../api/axios";
import { useTheme } from "../../context/ThemeContext";

let configPromise;
let scriptPromise;

export function getAuthConfig() {
  if (!configPromise) {
    configPromise = api.get("/auth/config").then((r) => r.data).catch(() => {
      configPromise = undefined;
      return { recaptcha_site_key: import.meta.env.VITE_RECAPTCHA_SITE_KEY || "" };
    });
  }
  return configPromise;
}

function loadScript() {
  if (window.grecaptcha?.render) return Promise.resolve(window.grecaptcha);
  if (!scriptPromise) {
    scriptPromise = new Promise((resolve, reject) => {
      window.__albusRecaptchaReady = () => resolve(window.grecaptcha);
      const s = document.createElement("script");
      s.src = "https://www.google.com/recaptcha/api.js?onload=__albusRecaptchaReady&render=explicit";
      s.async = true;
      s.defer = true;
      s.onerror = () => { scriptPromise = undefined; reject(new Error("reCAPTCHA failed to load")); };
      document.head.appendChild(s);
    });
  }
  return scriptPromise;
}

/** Google reCAPTCHA v2 "I'm not a robot" checkbox. Calls onChange(token | null). */
const Recaptcha = forwardRef(function Recaptcha({ onChange }, ref) {
  const box = useRef(null);
  const widget = useRef(null);
  const cb = useRef(onChange);
  const { theme } = useTheme();
  const [failed, setFailed] = useState(false);
  cb.current = onChange;

  useImperativeHandle(ref, () => ({
    reset() {
      if (widget.current != null) window.grecaptcha?.reset(widget.current);
      cb.current?.(null);
    },
  }));

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const { recaptcha_site_key: key } = await getAuthConfig();
        if (!key) { cb.current?.("disabled"); return; }
        const g = await loadScript();
        if (!alive || !box.current || widget.current != null) return;
        widget.current = g.render(box.current, {
          sitekey: key,
          theme: theme === "dark" ? "dark" : "light",
          callback: (t) => cb.current?.(t),
          "expired-callback": () => cb.current?.(null),
          "error-callback": () => cb.current?.(null),
        });
      } catch {
        if (alive) setFailed(true);
      }
    })();
    return () => { alive = false; };
  }, [theme]);

  return (
    <div className="min-h-[78px]">
      <div ref={box} />
      {failed && <p className="text-xs text-danger">Couldn&apos;t load the human check. Disable blockers and refresh.</p>}
    </div>
  );
});

export default Recaptcha;
