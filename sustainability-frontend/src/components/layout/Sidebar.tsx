import { NavLink, useNavigate } from "react-router-dom";
import { clearTokens } from "../../services/auth";
import Logo from "../ui/Logo";
import {
  LayoutDashboard,
  FileText,
  BarChart3,
  LogOut,
} from "lucide-react";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/logs", label: "Logs", icon: FileText },
  { to: "/reports", label: "Reports", icon: BarChart3 },
];

export default function Sidebar() {
  const navigate = useNavigate();

  const handleLogout = () => {
    clearTokens();
    navigate("/login");
  };

  return (
    <aside className="flex w-full flex-col border-b border-slate-100 bg-white px-5 py-3 transition-colors duration-300 md:min-h-screen md:w-72 md:border-r md:border-b-0 md:py-6">
      <button
        onClick={() => navigate("/dashboard")}
        className="mb-3 flex items-center gap-2 text-left md:mb-8"
      >
        <Logo />
      </button>

      <nav className="flex flex-row gap-1 md:flex-1 md:flex-col md:space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 md:gap-3 md:px-4 md:py-3 rounded-xl text-sm font-medium transition-all
                 ${
                   isActive
                     ? "bg-green-50 text-green-700 shadow-sm"
                     : "text-gray-700 hover:bg-gray-50"
                 }`
              }
            >
              <Icon className="h-5 w-5" />
              {item.label}
            </NavLink>
          );
        })}
      </nav>

      <div className="mt-6 hidden space-y-3 border-t border-slate-100 pt-6 md:block">
        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-2 text-left text-sm text-red-600 transition-colors hover:text-red-700"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-red-50">
            <LogOut className="h-4 w-4" />
          </span>
          Logout
        </button>
      </div>
    </aside>
  );
}
