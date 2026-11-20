import { Link } from "react-router-dom";
import {
  BarChart3,
  FileText,
  Leaf,
  Lightbulb,
  ListChecks,
  Scale,
} from "lucide-react";

// Every claim here must be true of the shipped app. No numbers, no integrations, no AI.
const featureCards = [
  {
    title: "Log activities",
    description:
      "Log electricity, petrol, car travel, household waste and mains water. Enter a quantity and see the estimate before you save.",
    icon: <ListChecks size={18} />,
    iconClass: "bg-green-100 text-green-600",
  },
  {
    title: "Sourced factors",
    description:
      "Emissions are calculated with published conversion factors. Each category shows its source, with a link, on the Log page.",
    icon: <Scale size={18} />,
    iconClass: "bg-blue-100 text-blue-600",
  },
  {
    title: "Dashboard",
    description:
      "See today, this month and all-time totals, a recent trend and a split by category, all from your own entries.",
    icon: <BarChart3 size={18} />,
    iconClass: "bg-amber-100 text-amber-600",
  },
  {
    title: "Reports and CSV export",
    description:
      "Filter your entries by period and category, see totals, and export the result as a CSV file.",
    icon: <FileText size={18} />,
    iconClass: "bg-purple-100 text-purple-600",
  },
  {
    title: "Rule-based insight",
    description:
      "A short, simple note based on your own numbers. It follows fixed rules, so it only compares months when there is enough data.",
    icon: <Lightbulb size={18} />,
    iconClass: "bg-emerald-100 text-emerald-600",
  },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-zinc-100 text-zinc-900">
      <header className="border-b border-zinc-200 bg-zinc-100/95 backdrop-blur">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-3 px-6 py-4">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-zinc-900 text-white">
              <Leaf size={15} />
            </div>
            <span className="text-sm font-semibold">EcoTracker</span>
          </div>

          <div className="flex items-center gap-2">
            <Link
              to="/signup"
              className="rounded-md bg-green-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-green-600"
            >
              Sign up
            </Link>
            <Link
              to="/login"
              className="rounded-md border border-zinc-300 bg-white px-4 py-2 text-xs font-medium text-zinc-700 transition hover:bg-zinc-50"
            >
              Log in
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="mx-auto w-full max-w-6xl px-6 py-14 md:py-20">
          <div className="max-w-3xl">
            <h1 className="text-4xl font-bold leading-tight tracking-tight text-zinc-900 md:text-6xl">
              Track your impact. <span className="text-green-500">Reduce</span>{" "}
              your footprint.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-zinc-600">
              A personal carbon tracker. Log what you use, see the estimated
              CO2e, and understand where it comes from.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                to="/signup"
                className="rounded-lg bg-green-500 px-5 py-3 text-sm font-semibold text-white transition hover:bg-green-600"
              >
                Sign up
              </Link>
              <Link
                to="/login"
                className="rounded-lg border border-green-200 bg-white px-5 py-3 text-sm font-medium text-zinc-700 transition hover:bg-zinc-50"
              >
                Log in
              </Link>
            </div>
          </div>
        </section>

        <section id="features" className="mx-auto w-full max-w-6xl px-6 pb-20">
          <h2 className="text-3xl font-bold leading-tight tracking-tight text-zinc-900 md:text-4xl">
            What it does
          </h2>

          <div className="mt-8 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {featureCards.map((feature) => (
              <article
                key={feature.title}
                className="rounded-2xl border border-zinc-200 bg-white p-6"
              >
                <div
                  className={`mb-5 flex h-10 w-10 items-center justify-center rounded-lg ${feature.iconClass}`}
                >
                  {feature.icon}
                </div>
                <h3 className="text-xl font-semibold text-zinc-900">
                  {feature.title}
                </h3>
                <p className="mt-3 text-sm leading-relaxed text-zinc-600">
                  {feature.description}
                </p>
              </article>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-zinc-200 bg-zinc-100">
        <div className="mx-auto w-full max-w-6xl px-6 py-6 text-xs text-zinc-500">
          <p>EcoTracker. CO2e figures are estimates (quantity x category factor).</p>
        </div>
      </footer>
    </div>
  );
}
