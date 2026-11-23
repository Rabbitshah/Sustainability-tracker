import { useMemo, useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, FileDown } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  ResponsiveContainer,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  emissionsApi,
  categoriesApi,
  type CategoryInfo,
  type EmissionRecord,
} from "../services/emissions";
import { localIsoDate } from "../services/localDate";
import { describeLoadError } from "../services/errors";
import LoadError from "../components/ui/LoadError";
import WakingNotice from "../components/ui/WakingNotice";
import { useSlowLoading } from "../services/useSlowLoading";
import { formatDecimal, formatKg } from "../services/format";

const COLORS = ["#22c55e", "#16a34a", "#15803d", "#86efac", "#3b82f6", "#f59e0b"];
const PREVIEW_ROWS = 10;

const formatDate = (isoDate: string) =>
  new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, {
    month: "short",
    day: "2-digit",
    year: "numeric",
  });

export default function Reports() {
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const slow = useSlowLoading(loading);
  const [logs, setLogs] = useState<EmissionRecord[]>([]);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);

  const loadData = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [emissions, categoryList] = await Promise.all([
        emissionsApi.list(),
        categoriesApi.list(),
      ]);
      emissions.sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id);
      setLogs(emissions);
      setCategories(categoryList);
      setSelectedKeys(categoryList.map((c) => c.key)); // all selected by default
    } catch (error) {
      console.error("Failed to load report data", error);
      setLoadError(describeLoadError(error));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const labelFor = useCallback(
    (key: string) => categories.find((c) => c.key === key)?.label ?? key,
    [categories],
  );

  const filteredLogs = useMemo(
    () => logs.filter((log) => selectedKeys.includes(log.category)),
    [logs, selectedKeys],
  );

  const toggleCategory = (key: string) => {
    setSelectedKeys((previous) => {
      if (!previous.includes(key)) return [...previous, key];
      const next = previous.filter((k) => k !== key);
      return next.length === 0 ? previous : next; // keep at least one selected
    });
  };

  const period = useMemo(() => {
    if (filteredLogs.length === 0) return null;
    const newest = filteredLogs[0].date;
    const oldest = filteredLogs[filteredLogs.length - 1].date;
    return `${formatDate(oldest)} - ${formatDate(newest)}`;
  }, [filteredLogs]);

  const totalKg = useMemo(
    () => filteredLogs.reduce((sum, log) => sum + log.co2e_impact, 0),
    [filteredLogs],
  );

  const split = useMemo(() => {
    const byKey = new Map<string, number>();
    filteredLogs.forEach((log) =>
      byKey.set(log.category, (byKey.get(log.category) ?? 0) + log.co2e_impact),
    );
    return Array.from(byKey.entries())
      .map(([key, value]) => ({ category: labelFor(key), value }))
      .sort((a, b) => b.value - a.value);
  }, [filteredLogs, labelFor]);

  const monthly = useMemo(() => {
    const byMonth = new Map<string, number>();
    filteredLogs.forEach((log) => {
      const month = log.date.slice(0, 7);
      byMonth.set(month, (byMonth.get(month) ?? 0) + log.co2e_impact);
    });
    return Array.from(byMonth.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([label, value]) => ({ label, value: Number(formatDecimal(value, 2)) }));
  }, [filteredLogs]);

  // CSV uses the same columns the CSV importer accepts (date, category key, value, unit) plus co2e_kg.
  const handleExportCsv = () => {
    const header = "date,category,value,unit,co2e_kg\n";
    const rows = filteredLogs
      .map((l) => `${l.date},${l.category},${l.value},${l.unit},${l.co2e_impact}`)
      .join("\n");
    const url = window.URL.createObjectURL(
      new Blob([header + rows + "\n"], { type: "text/csv;charset=utf-8" }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `sustainability-report-${localIsoDate()}.csv`;
    anchor.click();
    window.URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-zinc-50 p-8">
        <div className="h-12 w-12 animate-spin rounded-full border-b-2 border-green-500" />
        {slow && <WakingNotice />}
      </div>
    );
  }

  if (loadError) {
    return <LoadError message={loadError} onRetry={loadData} />;
  }

  if (logs.length === 0) {
    return (
      <div className="min-h-screen bg-zinc-50 p-6 lg:p-8">
        <h1 className="text-4xl font-bold tracking-tight text-zinc-900">Reports</h1>
        <div className="mt-6 rounded-2xl border border-dashed border-zinc-300 bg-white p-10 text-center">
          <p className="text-lg font-semibold text-zinc-900">No entries yet</p>
          <p className="mt-1 text-sm text-zinc-500">
            Log some activity and your report will appear here.
          </p>
          <Link
            to="/logs"
            className="mt-4 inline-block rounded-xl bg-green-500 px-5 py-2.5 text-sm font-semibold text-white hover:bg-green-600"
          >
            Log activity
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-zinc-50 p-6 lg:p-8">
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[260px_1fr] xl:grid-rows-[auto_1fr]">
        {/* Phone order: title, filters, results. Desktop: filters left, title + results right. */}
        <aside className="order-2 space-y-4 xl:order-none xl:col-start-1 xl:row-span-2 xl:row-start-1">
          <div className="rounded-2xl border border-zinc-200 bg-white p-4">
            <p className="text-xs font-semibold tracking-[0.14em] text-zinc-500 uppercase">
              Period
            </p>
            <div className="mt-3 flex items-center justify-between gap-2 rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2 text-sm text-zinc-700">
              <span>{period ?? "No records"}</span>
              <CalendarDays size={14} className="shrink-0 text-zinc-400" />
            </div>

            <p className="mt-4 text-xs font-semibold tracking-[0.14em] text-zinc-500 uppercase">
              Categories
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {categories.map((c) => {
                const active = selectedKeys.includes(c.key);
                return (
                  <button
                    key={c.key}
                    onClick={() => toggleCategory(c.key)}
                    aria-pressed={active}
                    className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                      active
                        ? "bg-green-500 text-white"
                        : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200"
                    }`}
                  >
                    {c.label}
                  </button>
                );
              })}
            </div>
          </div>
        </aside>

        <section className="contents">
          <div className="order-1 flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-zinc-200 bg-white px-5 py-4 xl:order-none xl:col-start-2 xl:row-start-1">
            <div>
              <h1 className="text-4xl font-bold tracking-tight text-zinc-900">
                Reports
              </h1>
              <p className="text-sm text-zinc-500">
                Totals and splits computed from your logged entries.
              </p>
            </div>
            <button
              onClick={handleExportCsv}
              disabled={filteredLogs.length === 0}
              className="inline-flex items-center gap-2 rounded-xl border border-zinc-200 bg-white px-4 py-2 text-sm font-semibold text-zinc-700 transition hover:bg-zinc-100 disabled:opacity-60"
            >
              <FileDown size={16} />
              Export CSV
            </button>
          </div>

          {filteredLogs.length === 0 ? (
            <p className="order-3 rounded-2xl border border-zinc-200 bg-white p-6 text-sm text-zinc-500 xl:order-none xl:col-start-2 xl:row-start-2">
              No records for the current filters.
            </p>
          ) : (
            <div className="order-3 space-y-5 rounded-2xl border border-zinc-200 bg-white p-5 xl:order-none xl:col-start-2 xl:row-start-2">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-xl bg-zinc-50 p-4">
                  <p className="text-xs text-zinc-500">Total emissions</p>
                  <p className="text-4xl font-bold text-zinc-900">
                    {formatKg(totalKg)}
                    <span className="ml-1 text-base font-medium text-zinc-500">
                      kg CO2e
                    </span>
                  </p>
                </div>
                <div className="rounded-xl bg-zinc-50 p-4">
                  <p className="text-xs text-zinc-500">Entries</p>
                  <p className="text-4xl font-bold text-zinc-900">
                    {filteredLogs.length}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.3fr_1fr]">
                <div>
                  <p className="mb-2 text-sm font-semibold text-zinc-800">
                    Emissions by month
                  </p>
                  <div className="h-48 rounded-xl bg-zinc-50 p-3">
                    <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 320, height: 200 }}>
                      <BarChart data={monthly}>
                        <XAxis dataKey="label" fontSize={10} tickLine={false} axisLine={false} />
                        <Tooltip
                          formatter={(value) => [
                            `${formatKg(Number(value ?? 0))} kg CO2e`,
                            "Total",
                          ]}
                        />
                        <Bar dataKey="value" fill="#22c55e" radius={[4, 4, 0, 0]} maxBarSize={48} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div>
                  <p className="mb-2 text-sm font-semibold text-zinc-800">
                    Category split
                  </p>
                  <div className="grid grid-cols-1 items-center gap-3 rounded-xl bg-zinc-50 p-3 sm:grid-cols-[120px_1fr]">
                    <div className="h-28">
                      <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 320, height: 200 }}>
                        <PieChart>
                          <Pie
                            data={split}
                            dataKey="value"
                            nameKey="category"
                            innerRadius={28}
                            outerRadius={52}
                            stroke="none"
                          >
                            {split.map((_, index) => (
                              <Cell key={index} fill={COLORS[index % COLORS.length]} />
                            ))}
                          </Pie>
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <ul className="space-y-1 text-sm">
                      {split.map((item, index) => (
                        <li key={item.category} className="flex items-center justify-between gap-2">
                          <span className="flex min-w-0 items-center gap-2 text-zinc-700">
                            <span
                              className="h-2.5 w-2.5 shrink-0 rounded-full"
                              style={{ backgroundColor: COLORS[index % COLORS.length] }}
                            />
                            {item.category}
                          </span>
                          <span className="shrink-0 font-semibold whitespace-nowrap text-zinc-900">
                            {formatKg(item.value)} kg
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>

              <div>
                <p className="mb-2 text-sm font-semibold text-zinc-800">
                  Entries (newest first)
                </p>
                <div className="overflow-x-auto">
                <table className="w-full min-w-[460px] text-left whitespace-nowrap">
                  <thead className="border-b border-zinc-100 text-xs text-zinc-500">
                    <tr>
                      <th className="py-2 font-medium">Date</th>
                      <th className="py-2 font-medium">Category</th>
                      <th className="py-2 font-medium">Amount</th>
                      <th className="py-2 text-right font-medium">CO2e</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-100">
                    {filteredLogs.slice(0, PREVIEW_ROWS).map((log) => (
                      <tr key={log.id}>
                        <td className="py-3 text-sm text-zinc-700">{formatDate(log.date)}</td>
                        <td className="py-3 text-sm text-zinc-900">{labelFor(log.category)}</td>
                        <td className="py-3 text-sm text-zinc-700">
                          {log.value} {log.unit}
                        </td>
                        <td className="py-3 text-right text-sm font-semibold text-zinc-900">
                          {formatKg(log.co2e_impact)} kg
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                </div>
                {filteredLogs.length > PREVIEW_ROWS && (
                  <p className="mt-2 text-xs text-zinc-500">
                    Showing {PREVIEW_ROWS} of {filteredLogs.length} entries. The CSV has all of them.
                  </p>
                )}
              </div>

              <p className="border-t border-zinc-100 pt-3 text-xs text-zinc-500">
                Generated {new Date().toLocaleString()}. CO2e is an estimate (quantity x category factor). Totals are calculated from unrounded values.
              </p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
