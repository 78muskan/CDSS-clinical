import { useLocation } from "react-router-dom";

import {
  Menu,
  Search,
  Sun,
  Moon,
  ShieldCheck
} from "lucide-react";

import { useTheme } from "../../providers/ThemeProvider";
import { navigation } from "../../lib/navigation";

export default function Header({
  openMenu,
  openCommand
}: {
  openMenu: () => void;
  openCommand: () => void;
}) {
  const location = useLocation();
  const { theme, toggleTheme } = useTheme();

  const current = navigation.find(
    item => item.path === location.pathname
  );

  return (
    <header
      className="sticky top-0 z-30 flex items-center
        justify-between gap-3 px-4 md:px-7 py-4 border-b divider"
      style={{ background: "var(--surface)" }}
    >
      <div className="flex items-center gap-3">
        <button
          onClick={openMenu}
          className="lg:hidden p-2"
          aria-label="Open sidebar"
        >
          <Menu size={22} />
        </button>

        <div>
          <p className="muted text-xs">
            Clinical workspace
          </p>
          <p className="font-semibold text-sm md:text-base">
            {current?.label || "Clinical AI"}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 md:gap-3">

        <button
          className="button button-secondary"
          onClick={openCommand}
          aria-label="Open command palette"
        >
          <Search size={16} />
          <span className="hidden md:inline">
            Quick search
          </span>
          <kbd className="hidden md:inline muted text-xs">
            Ctrl K
          </kbd>
        </button>

        <button
          className="button button-secondary"
          onClick={toggleTheme}
          aria-label="Toggle color theme"
          title="Toggle theme"
        >
          {theme === "light"
            ? <Moon size={17} />
            : <Sun size={17} />}
        </button>

        <div
          className="icon-tile !w-9 !h-9 hidden sm:grid"
          title="Academic research workspace"
        >
          <ShieldCheck size={18} />
        </div>
      </div>
    </header>
  );
}
