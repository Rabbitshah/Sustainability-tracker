import { Leaf } from "lucide-react";

// The one logo: used in the sidebar, phone header, Landing, Signup and Login.
export default function Logo() {
  return (
    <span className="inline-flex items-center gap-2">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-green-500 text-white">
        <Leaf size={18} aria-hidden="true" />
      </span>
      <span className="text-lg font-semibold text-zinc-900">EcoTracker</span>
    </span>
  );
}
