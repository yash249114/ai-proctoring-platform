import { Link } from "react-router-dom";
import Logo from "../components/ui/Logo";

const options = [
  ["Company", "Create exams, send them to candidates and read the results.", "/company/login"],
  ["Student", "Your Albus ID, exams you've been sent, results and profile.", "/student/login"],
  ["Admin", "Verify companies and check platform health.", "/albus/login"],
];

export default function LoginSelector() {
  return (
    <div className="flex min-h-screen flex-col bg-surface">
      <header className="flex items-center justify-between border-b border-border px-6 py-4 sm:px-10">
        <Logo />
        <Link to="/" className="text-sm text-foreground-muted hover:text-foreground">Back to site</Link>
      </header>
      <main className="mx-auto w-full max-w-2xl flex-1 px-6 py-16">
        <h1 className="text-3xl text-foreground sm:text-4xl">Sign in</h1>
        <p className="mt-2 text-foreground-muted">Pick the account you have.</p>
        <ul className="mt-8 divide-y divide-border border-y border-border">
          {options.map(([t, d, to]) => (
            <li key={t}>
              <Link to={to} className="group flex items-baseline justify-between gap-6 py-5 hover:bg-surface-overlay/60">
                <span>
                  <span className="block font-display text-xl font-semibold text-foreground group-hover:text-accent">{t}</span>
                  <span className="mt-1 block text-sm text-foreground-muted">{d}</span>
                </span>
                <span className="text-sm text-foreground-subtle group-hover:text-accent" aria-hidden="true">&rarr;</span>
              </Link>
            </li>
          ))}
        </ul>
        <p className="mt-8 text-sm text-foreground-muted">
          No account yet? <Link to="/student/register" className="text-foreground underline underline-offset-4">Register as a student</Link> or{" "}
          <Link to="/company/register" className="text-foreground underline underline-offset-4">set up a company</Link>.
        </p>
      </main>
    </div>
  );
}
