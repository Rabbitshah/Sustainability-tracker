import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-zinc-50 p-8 text-center">
      <p className="text-5xl font-bold text-zinc-900">404</p>
      <h1 className="text-xl font-semibold text-zinc-900">Page not found</h1>
      <p className="text-zinc-500">That page does not exist.</p>
      <Link
        to="/dashboard"
        className="mt-2 rounded-xl bg-green-500 px-5 py-2.5 font-semibold text-white hover:bg-green-600"
      >
        Back to Dashboard
      </Link>
    </div>
  );
}
