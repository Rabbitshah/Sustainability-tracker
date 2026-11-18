import { Component, type ErrorInfo, type ReactNode } from "react";

type State = { failed: boolean };

// React only catches render errors in class components.
export default class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Render error", error, info.componentStack);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="flex min-h-screen flex-col items-center justify-center gap-4 bg-zinc-50 p-8 text-center">
        <h1 className="text-2xl font-bold text-zinc-900">Something went wrong</h1>
        <p className="text-zinc-500">The page hit an unexpected error. Reloading usually fixes it.</p>
        <button
          onClick={() => window.location.reload()}
          className="rounded-xl bg-green-500 px-5 py-2.5 font-semibold text-white hover:bg-green-600"
        >
          Reload
        </button>
      </div>
    );
  }
}
