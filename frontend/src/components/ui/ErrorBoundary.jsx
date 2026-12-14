import { Component } from "react";
import { AlertTriangle, RotateCw } from "lucide-react";

const CHUNK_RE = /Failed to fetch dynamically imported module|Importing a module script failed|ChunkLoadError|Loading chunk [\w-]+ failed/i;

export const isChunkError = (e) => CHUNK_RE.test(`${e?.name || ""} ${e?.message || ""}`);

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught:", error, errorInfo);
    // A new deploy removes old JS chunks; reload once to pick up the fresh build.
    if (isChunkError(error) && !sessionStorage.getItem("albus:chunk-reload")) {
      sessionStorage.setItem("albus:chunk-reload", "1");
      window.location.reload();
    }
  }

  componentDidUpdate(prev) {
    if (this.state.hasError && prev.resetKey !== this.props.resetKey) this.setState({ hasError: false, error: null });
  }

  render() {
    if (!this.state.hasError) return this.props.children;
    if (this.props.fallback) return this.props.fallback;
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface px-4">
        <div className="card w-full max-w-md p-10 text-center animate-scale-in">
          <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-danger-muted text-danger">
            <AlertTriangle size={22} />
          </div>
          <h2 className="text-lg font-semibold text-foreground">Something went wrong</h2>
          <p className="mt-2 text-sm text-foreground-muted">
            {isChunkError(this.state.error) ? "A new version of ALBUS is available. Reload to continue." : this.state.error?.message || "An unexpected error occurred"}
          </p>
          <button
            onClick={() => {
              this.setState({ hasError: false, error: null });
              window.location.reload();
            }}
            className="btn-primary mt-6"
          >
            <RotateCw size={15} /> Try Again
          </button>
        </div>
      </div>
    );
  }
}
