import { useCallback, useEffect, useState } from "react";
import {
  emissionsApi,
  categoriesApi,
  type CategoryInfo,
  type EmissionRecord,
} from "../services/emissions";
import { localIsoDate } from "../services/localDate";
import { formatKg } from "../services/format";
import WakingNotice from "../components/ui/WakingNotice";
import { useSlowLoading } from "../services/useSlowLoading";

const todayIso = () => localIsoDate();

// Same limit as the server (core/serializers.py MAX_VALUE).
const MAX_QUANTITY = 1_000_000;

const formatDate = (isoDate: string) =>
  new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

// DRF 400 bodies look like {field: ["msg"]} or {detail: "msg"}.
const readServerErrors = (error: unknown): Record<string, string> => {
  const data = (error as { response?: { data?: unknown } }).response?.data;
  if (!data || typeof data !== "object") {
    return { general: "Could not reach the server. Please try again." };
  }
  const out: Record<string, string> = {};
  for (const [field, msgs] of Object.entries(data)) {
    out[field === "detail" ? "general" : field] = [msgs].flat().join(" ");
  }
  return out;
};

export default function Logs() {
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [categoriesState, setCategoriesState] = useState<
    "loading" | "ready" | "error"
  >("loading");
  const [selectedKey, setSelectedKey] = useState("");
  const [quantity, setQuantity] = useState("");
  const [date, setDate] = useState(todayIso());
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);

  const [recent, setRecent] = useState<EmissionRecord[]>([]);
  const [recentState, setRecentState] = useState<"loading" | "ready" | "error">(
    "loading",
  );

  const loadCategories = useCallback(async () => {
    setCategoriesState("loading");
    try {
      const list = await categoriesApi.list();
      setCategories(list);
      setSelectedKey((current) => current || list[0]?.key || "");
      setCategoriesState("ready");
    } catch {
      setCategoriesState("error");
    }
  }, []);

  const loadRecent = useCallback(async () => {
    setRecentState("loading");
    try {
      const rows = await emissionsApi.list();
      rows.sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id);
      setRecent(rows.slice(0, 10));
      setRecentState("ready");
    } catch {
      setRecentState("error");
    }
  }, []);

  useEffect(() => {
    loadCategories();
    loadRecent();
  }, [loadCategories, loadRecent]);

  const slow = useSlowLoading(
    categoriesState === "loading" || recentState === "loading",
  );

  const selected = categories.find((c) => c.key === selectedKey);
  const amount = Number(quantity);
  const preview =
    selected && quantity.trim() !== "" && Number.isFinite(amount) && amount > 0
      ? formatKg(amount * selected.factor)
      : null;

  const labelFor = (key: string) =>
    categories.find((c) => c.key === key)?.label ?? key;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(null);

    const found: Record<string, string> = {};
    if (quantity.trim() === "" || !Number.isFinite(amount)) {
      found.value = "Enter a quantity.";
    } else if (amount <= 0) {
      found.value = "Quantity must be greater than 0.";
    } else if (amount > MAX_QUANTITY) {
      found.value = "Quantity must not exceed 1,000,000.";
    }
    if (!date) found.date = "Choose a date.";
    if (Object.keys(found).length > 0 || !selected) {
      setErrors(found);
      return;
    }

    setErrors({});
    setSaving(true);
    try {
      const record = await emissionsApi.create({
        category: selected.key,
        value: amount,
        date,
      });
      setSaved(
        `Saved ${record.value} ${record.unit} of ${selected.label}: ${formatKg(record.co2e_impact)} kg CO2e.`,
      );
      setQuantity("");
      await loadRecent();
    } catch (error) {
      setErrors(readServerErrors(error));
    } finally {
      setSaving(false);
    }
  };

  const inputClass = (field: string) =>
    `w-full rounded-xl border bg-zinc-50 px-3 py-2 text-sm outline-none focus:border-green-500 ${
      errors[field] ? "border-red-400" : "border-zinc-200"
    }`;

  return (
    <div className="min-h-screen bg-zinc-50 p-6 transition-colors duration-300 lg:p-8">
      <header className="mb-6">
        <h1 className="text-4xl font-bold tracking-tight text-zinc-900">
          Log activity
        </h1>
        <p className="text-zinc-500">
          Enter how much you did. We multiply it by the category factor to
          estimate CO2e.
        </p>
        {slow && <WakingNotice />}
      </header>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[1fr_360px]">
        <main className="space-y-5">
          {categoriesState === "loading" && (
            <p className="text-sm text-zinc-500">Loading categories...</p>
          )}
          {categoriesState === "error" && (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              Could not load categories.{" "}
              <button onClick={loadCategories} className="font-semibold underline">
                Retry
              </button>
            </div>
          )}

          {categoriesState === "ready" && (
            <form
              onSubmit={handleSubmit}
              noValidate
              className="space-y-5 rounded-2xl border border-zinc-200 bg-white p-5"
            >
              <fieldset>
                <legend className="mb-2 text-sm font-medium text-zinc-700">
                  Category
                </legend>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {categories.map((c) => (
                    <button
                      type="button"
                      key={c.key}
                      onClick={() => setSelectedKey(c.key)}
                      aria-pressed={c.key === selectedKey}
                      className={`flex h-full flex-col gap-1 rounded-xl border p-4 text-left transition ${
                        c.key === selectedKey
                          ? "border-green-500 bg-green-50"
                          : "border-zinc-200 hover:bg-zinc-50"
                      }`}
                    >
                      <p className="font-semibold text-zinc-900">{c.label}</p>
                      <p className="text-xs text-zinc-500">
                        {c.factor} kg CO2e per {c.unit}
                      </p>
                      <p className="mt-auto pt-2 text-xs break-words text-zinc-400">
                        Source: {c.source}
                      </p>
                    </button>
                  ))}
                </div>
                {selected && (
                  <p className="mt-2 text-xs text-zinc-500">
                    <a
                      href={selected.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-medium underline"
                    >
                      Open source for {selected.label}
                    </a>
                  </p>
                )}
              </fieldset>

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <label htmlFor="quantity" className="mb-1 block text-sm font-medium text-zinc-700">
                    Quantity {selected && <span className="text-zinc-400">({selected.unit})</span>}
                  </label>
                  <div className="flex items-center gap-2">
                    <input
                      id="quantity"
                      name="quantity"
                      type="number"
                      inputMode="decimal"
                      step="any"
                      value={quantity}
                      onChange={(e) => setQuantity(e.target.value)}
                      aria-invalid={Boolean(errors.value)}
                      className={inputClass("value")}
                      placeholder="e.g. 15"
                    />
                    <span className="w-12 text-sm font-medium text-zinc-500">
                      {selected?.unit}
                    </span>
                  </div>
                  {errors.value && (
                    <p role="alert" className="mt-1 text-sm text-red-600">{errors.value}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="date" className="mb-1 block text-sm font-medium text-zinc-700">
                    Date
                  </label>
                  <input
                    id="date"
                    name="date"
                    type="date"
                    max={todayIso()}
                    value={date}
                    onChange={(e) => setDate(e.target.value)}
                    aria-invalid={Boolean(errors.date)}
                    className={inputClass("date")}
                  />
                  {errors.date && (
                    <p role="alert" className="mt-1 text-sm text-red-600">{errors.date}</p>
                  )}
                </div>
              </div>

              {(errors.category || errors.unit || errors.general) && (
                <p role="alert" className="text-sm text-red-600">
                  {errors.category || errors.unit || errors.general}
                </p>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm text-zinc-600">
                  {preview ? (
                    <>
                      ≈ <span className="font-semibold text-zinc-900">{preview} kg CO2e</span>{" "}
                      (estimate)
                    </>
                  ) : (
                    "Enter a quantity to see the estimate."
                  )}
                </p>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-green-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-green-600 disabled:opacity-60"
                >
                  {saving ? "Saving..." : "Save entry"}
                </button>
              </div>

              {saved && (
                <p role="status" className="rounded-xl bg-green-50 p-3 text-sm text-green-800">
                  {saved}
                </p>
              )}
            </form>
          )}
        </main>

        <aside className="rounded-2xl border border-zinc-200 bg-white p-4">
          <h2 className="mb-3 text-xs font-semibold tracking-[0.14em] text-zinc-500 uppercase">
            Recent logs
          </h2>
          {recentState === "loading" && (
            <p className="text-sm text-zinc-500">Loading...</p>
          )}
          {recentState === "error" && (
            <p role="alert" className="text-sm text-red-700">
              Could not load your logs.{" "}
              <button onClick={loadRecent} className="font-semibold underline">
                Retry
              </button>
            </p>
          )}
          {recentState === "ready" && recent.length === 0 && (
            <p className="text-sm text-zinc-500">No entries yet.</p>
          )}
          {recentState === "ready" && recent.length > 0 && (
            <ul className="divide-y divide-zinc-100">
              {recent.map((log) => (
                <li key={log.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <div>
                    <p className="font-medium text-zinc-900">
                      {labelFor(log.category)}
                    </p>
                    <p className="text-xs text-zinc-500">
                      {formatDate(log.date)} · {log.value} {log.unit}
                    </p>
                  </div>
                  <span className="font-semibold text-zinc-900">
                    {formatKg(log.co2e_impact)} kg
                  </span>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </div>
    </div>
  );
}
