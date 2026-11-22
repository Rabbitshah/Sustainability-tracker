import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/ui/Logo";
import { api } from "../services/api";
import { saveTokens } from "../services/auth";
import { isNetworkError } from "../services/errors";
import WakingNotice from "../components/ui/WakingNotice";
import { useSlowLoading } from "../services/useSlowLoading";

const DEMO_EMAIL = "demo@example.com";
// Set at build time on the demo host only. The demo password is public by design; it is not in git.
const DEMO_PASSWORD: string = import.meta.env.VITE_DEMO_PASSWORD ?? "";

export default function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const slow = useSlowLoading(loading);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const response = await api.post("/accounts/login/", {
        username: email,
        password,
      });
      saveTokens(response.data.access, response.data.refresh);
      navigate("/dashboard");
    } catch (err) {
      console.error("Login failed", err);
      const status = (err as { response?: { status?: number } }).response?.status;
      setError(
        status === 401
          ? "Wrong email or password."
          : isNetworkError(err)
            ? "Cannot reach the server. Check that it is running and try again."
            : `Something went wrong (error ${status}). Please try again.`,
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-zinc-100">
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
          <Logo />
        </div>
      </header>

      <div className="relative flex min-h-[calc(100vh-57px)] items-center justify-center overflow-hidden p-4">
        <div className="pointer-events-none absolute inset-0 bg-linear-to-r from-green-100/50 via-transparent to-green-100/40" />

        <div className="relative w-full max-w-xl rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm md:p-8">
          <div className="text-center">
            <h1 className="text-5xl font-bold tracking-tight text-zinc-900">
              Start Your Journey
            </h1>
            <p className="mt-2 text-lg text-zinc-500">
              Track your impact and live more sustainably every day.
            </p>
          </div>

          <div className="mt-5 grid grid-cols-2 rounded-xl border border-zinc-200 bg-zinc-100 p-1 text-sm font-semibold">
            <span className="rounded-lg bg-white py-2 text-center text-zinc-900">
              Login
            </span>
            <Link
              to="/signup"
              className="rounded-lg py-2 text-center text-green-700 transition hover:bg-zinc-200/70"
            >
              Sign Up
            </Link>
          </div>

          {DEMO_PASSWORD && (
            <div className="mt-5 rounded-xl border border-green-200 bg-green-50 p-4 text-sm">
              <p className="font-semibold text-green-800">Demo account</p>
              <p className="mt-1 break-all text-zinc-700">
                Email: <span className="font-mono">{DEMO_EMAIL}</span>
              </p>
              <p className="break-all text-zinc-700">
                Password: <span className="font-mono">{DEMO_PASSWORD}</span>
              </p>
              <button
                type="button"
                onClick={() => {
                  setEmail(DEMO_EMAIL);
                  setPassword(DEMO_PASSWORD);
                }}
                className="mt-3 rounded-lg bg-green-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-green-700"
              >
                Fill in the demo account
              </button>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium text-zinc-700">
                Email Address
              </label>
              <input
                type="email"
                required
                className="w-full rounded-xl border border-zinc-300 bg-zinc-50 px-4 py-2.5 text-zinc-900 outline-none transition focus:border-green-500"
                placeholder="hello@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-sm font-medium text-zinc-700">
                  Password
                </label>
              </div>
              <input
                type="password"
                required
                className="w-full rounded-xl border border-zinc-300 bg-zinc-50 px-4 py-2.5 text-zinc-900 outline-none transition focus:border-green-500"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            {error && (
              <p role="alert" className="text-sm font-medium text-red-600">
                {error}
              </p>
            )}

            <button
              disabled={loading}
              className="w-full rounded-xl bg-green-500 py-3 font-semibold text-white transition hover:bg-green-600 disabled:opacity-70"
            >
              {loading ? "Logging in..." : "Login to Dashboard"}
            </button>
            {slow && <WakingNotice />}
          </form>
        </div>
      </div>
    </div>
  );
}
