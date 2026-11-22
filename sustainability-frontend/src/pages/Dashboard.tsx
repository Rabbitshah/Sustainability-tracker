import { useState, useEffect, useCallback, useMemo } from "react";
import { Link } from "react-router-dom";
import { CirclePlus, Cloud, CalendarDays, Sigma, Lightbulb } from "lucide-react";
import TrendChart from "../components/charts/TrendChart";
import CategoryDonut from "../components/charts/CategoryDonut";
import {
  emissionsApi,
  categoriesApi,
  type CategoryInfo,
  type EmissionRecord,
} from "../services/emissions";
import { api } from "../services/api";
import { localIsoDate } from "../services/localDate";
import { describeLoadError } from "../services/errors";
import LoadError from "../components/ui/LoadError";
import WakingNotice from "../components/ui/WakingNotice";
import { useSlowLoading } from "../services/useSlowLoading";
import { formatKg, formatDecimal } from "../services/format";

type AdviceResponse = {
  status?: string;
  message: string;
};

type TotalKpiResponse = {
  total_emissions: number;
};

type CategoryKpiResponse = {
  category: string;
  value: number;
};

// Computed by the server (/kpis/comparison/). `comparable` is false when last month has too few logged days.
type ComparisonResponse = {
  this_month_total: number;
  last_month_days_logged: number;
  comparable: boolean;
  change_pct: number | null;
};

type TrendPoint = {
  label: string;
  value: number;
};

const categoryBadge: Record<string, string> = {
  transport: "bg-blue-100 text-blue-700",
  energy: "bg-amber-100 text-amber-700",
  waste: "bg-emerald-100 text-emerald-700",
};

const formatRelativeDate = (isoDate: string) => {
  const target = new Date(`${isoDate}T00:00:00`);
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const diff = Math.floor(
    (today.getTime() - target.getTime()) / (1000 * 60 * 60 * 24),
  );

  if (diff === 0) return "Today";
  if (diff === 1) return "Yesterday";

  return target.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
};

export default function Dashboard() {
  const [allLogs, setAllLogs] = useState<EmissionRecord[]>([]);
  const [totalEmissions, setTotalEmissions] = useState(0);
  const [categoryDataKpi, setCategoryDataKpi] = useState<CategoryKpiResponse[]>(
    [],
  );
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [advice, setAdvice] = useState<AdviceResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const slow = useSlowLoading(loading);

  const loadDashboardData = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [logs, totalRes, categoryRes, comparisonRes, categoryList, adviceRes] =
        await Promise.all([
          emissionsApi.list(),
          api.get("/kpis/total/"),
          api.get("/kpis/category/"),
          api.get("/kpis/comparison/"),
          categoriesApi.list().catch(() => [] as CategoryInfo[]), // labels only; fall back to keys
          api.get("/kpis/ai_advice/").catch(() => null), // the insight card says so if missing
        ]);
      setCategories(categoryList);
      setAdvice((adviceRes?.data as AdviceResponse) ?? null);

      setAllLogs(
        logs.sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id),
      );
      setTotalEmissions(
        Number((totalRes.data as TotalKpiResponse).total_emissions ?? 0),
      );
      setCategoryDataKpi((categoryRes.data as CategoryKpiResponse[]) ?? []);
      setComparison(comparisonRes.data as ComparisonResponse);
    } catch (err) {
      console.error(err);
      setLoadError(describeLoadError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  const recentLogs = useMemo(() => allLogs.slice(0, 5), [allLogs]);

  const labelFor = useCallback(
    (key: string) =>
      categories.find((c) => c.key === key.toLowerCase())?.label ?? key,
    [categories],
  );

  const categoryData = useMemo(
    () =>
      categoryDataKpi
        .map((item) => ({
          category: labelFor(item.category),
          value: Number(item.value ?? 0),
        }))
        .sort((a, b) => b.value - a.value),
    [categoryDataKpi, labelFor],
  );

  const dailyTotals = useMemo(() => {
    const byDay = new Map<string, number>();
    allLogs.forEach((log) => {
      byDay.set(log.date, (byDay.get(log.date) ?? 0) + log.co2e_impact);
    });
    return byDay;
  }, [allLogs]);

  const { todayTotal, todayCount, trendData } =
    useMemo(() => {
      const now = new Date();

      const built: TrendPoint[] = [];
      for (let offset = 6; offset >= 0; offset -= 1) {
        const day = new Date(now.getFullYear(), now.getMonth(), now.getDate() - offset);
        built.push({
          label: day
            .toLocaleDateString(undefined, { weekday: "short" })
            .toUpperCase(),
          value: dailyTotals.get(localIsoDate(day)) ?? 0, // unrounded, so the weekly total matches the tiles
        });
      }

      return {
        todayTotal: dailyTotals.get(localIsoDate(now)) ?? 0,
        todayCount: allLogs.filter((log) => log.date === localIsoDate(now)).length,
        trendData: built,
      };
    }, [dailyTotals, allLogs]);

  const weeklyTotal = useMemo(
    () => trendData.reduce((sum, point) => sum + point.value, 0),
    [trendData],
  );

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-zinc-50 p-8 transition-colors">
        <div className="h-12 w-12 animate-spin rounded-full border-b-2 border-green-500" />
        {slow && <WakingNotice />}
      </div>
    );
  }

  if (loadError) {
    return <LoadError message={loadError} onRetry={loadDashboardData} />;
  }

  const insightText =
    advice?.message ?? "The insight could not be loaded right now.";
  const hasData = allLogs.length > 0;
  const thisMonth = comparison?.this_month_total ?? 0;
  // The server decides whether a percentage is fair; the page only prints what it is given.
  const monthNote =
    comparison?.comparable && comparison.change_pct !== null
      ? `${formatDecimal(Math.abs(comparison.change_pct), 1)}% ${
          comparison.change_pct >= 0 ? "higher" : "lower"
        } daily average than last month`
      : `Last month has too few logged days (${comparison?.last_month_days_logged ?? 0}) to compare fairly.`;

  return (
    <div className="min-h-screen space-y-6 bg-zinc-50 p-6 text-zinc-900 transition-colors duration-300 lg:p-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-4xl font-bold tracking-tight text-zinc-900 transition-colors">
            Dashboard
          </h1>
          <p className="mt-1 text-zinc-500 transition-colors">
            Your logged activity and its estimated CO2e.
          </p>
        </div>
        {hasData && (
          <Link
            to="/logs"
            className="inline-flex items-center gap-2 rounded-xl bg-green-500 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-green-600"
          >
            <CirclePlus size={16} />
            Log activity
          </Link>
        )}
      </div>

      {hasData ? (
        <>
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="rounded-2xl border border-zinc-200 bg-white p-5">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold tracking-[0.12em] text-slate-500 uppercase">
                  Today
                </p>
                <Cloud size={16} className="text-slate-400" />
              </div>
              <p className="mt-3 text-4xl font-bold tracking-tight text-zinc-900">
                {formatKg(todayTotal)} kg
                <span className="ml-2 text-base font-medium text-slate-400">
                  CO2e
                </span>
              </p>
              <p className="mt-2 text-sm text-zinc-500">
                {todayCount} {todayCount === 1 ? "entry" : "entries"} today
              </p>
            </div>

            <div className="rounded-2xl border border-zinc-200 bg-white p-5">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold tracking-[0.12em] text-slate-500 uppercase">
                  This month
                </p>
                <CalendarDays size={16} className="text-slate-400" />
              </div>
              <p className="mt-3 text-4xl font-bold tracking-tight text-zinc-900">
                {formatKg(thisMonth)} kg
                <span className="ml-2 text-base font-medium text-slate-400">
                  CO2e
                </span>
              </p>
              <p className="mt-2 text-sm text-zinc-500">
                {monthNote}
              </p>
            </div>

            <div className="rounded-2xl border border-zinc-200 bg-white p-5">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold tracking-[0.12em] text-slate-500 uppercase">
                  All time
                </p>
                <Sigma size={16} className="text-slate-400" />
              </div>
              <p className="mt-3 text-4xl font-bold tracking-tight text-zinc-900">
                {formatKg(totalEmissions)} kg
                <span className="ml-2 text-base font-medium text-slate-400">
                  CO2e
                </span>
              </p>
              <p className="mt-2 text-sm text-zinc-500">
                {allLogs.length} {allLogs.length === 1 ? "entry" : "entries"}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.1fr_1fr]">
            <TrendChart data={trendData} total={weeklyTotal} />
            <CategoryDonut data={categoryData} />
          </div>
        </>
      ) : (
        <div className="rounded-2xl border border-dashed border-zinc-300 bg-white p-10 text-center">
          <p className="text-lg font-semibold text-zinc-900">No activity yet</p>
          <p className="mt-1 text-sm text-zinc-500">
            Log your first entry to see your footprint here.
          </p>
          <Link
            to="/logs"
            className="mt-4 inline-block rounded-xl bg-green-500 px-5 py-2.5 text-sm font-semibold text-white hover:bg-green-600"
          >
            Log activity
          </Link>
        </div>
      )}

      <div
        className={`rounded-2xl border px-5 py-4 ${
          advice?.status === "warning"
            ? "border-amber-200 bg-amber-50"
            : "border-green-200 bg-green-50"
        }`}
      >
        <div className="flex items-start gap-3">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-green-500 text-white">
            <Lightbulb size={14} />
          </div>
          <div>
            <p className="font-semibold text-zinc-900">Rule-based insight</p>
            <p className="text-sm text-zinc-700">{insightText}</p>
          </div>
        </div>
      </div>

      {hasData && (
        <div className="overflow-hidden rounded-2xl border border-zinc-200 bg-white">
          <div className="flex items-center justify-between border-b border-zinc-100 px-5 py-4">
            <p className="font-semibold text-zinc-900">Recent Activity</p>
            <Link
              to="/logs"
              className="text-xs font-semibold text-green-600 uppercase hover:text-green-700"
            >
              View All Logs
            </Link>
          </div>

          <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="border-b border-zinc-100 bg-zinc-50 text-[10px] font-semibold tracking-[0.12em] text-slate-500 uppercase">
              <tr>
                <th className="px-5 py-3">Date</th>
                <th className="px-5 py-3">Amount</th>
                <th className="px-5 py-3">Category</th>
                <th className="px-5 py-3 text-right">Impact</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {recentLogs.map((log) => (
                <tr key={log.id} className="transition-colors hover:bg-zinc-50">
                  <td className="px-5 py-3 text-sm text-zinc-700">
                    {formatRelativeDate(log.date)}
                  </td>
                  <td className="px-5 py-3 text-sm text-zinc-900">
                    {log.value} {log.unit}
                  </td>
                  <td className="px-5 py-3">
                    <span
                      className={`rounded-md px-2 py-1 text-[10px] font-semibold uppercase ${
                        categoryBadge[log.category.toLowerCase()] ??
                        "bg-zinc-100 text-zinc-700"
                      }`}
                    >
                      {labelFor(log.category)}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-right text-sm font-semibold text-zinc-900">
                    {formatKg(log.co2e_impact)} kg
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </div>
      )}
    </div>
  );
}
