
import {
  canAccessPortalPath
} from "../../security/portalPermissions";

import { ClipboardCheck } from "lucide-react";
import { Users } from "lucide-react";
import { useAuthUser } from "../../security/AuthContext";
import { NavLink } from "react-router-dom";

import {
  Activity,
  PanelLeftClose,
  PanelLeftOpen,
  X
} from "lucide-react";

import { navigation } from "../../lib/navigation";

interface SidebarProps {
  collapsed: boolean;
  mobileOpen: boolean;
  online: boolean;
  toggleCollapse: () => void;
  closeMobile: () => void;
}

export default function Sidebar({
  collapsed,
  mobileOpen,
  online,
  toggleCollapse,
  closeMobile
}: SidebarProps) {
  const brandingUser = useAuthUser();

  const permissionAwareNavigation =
    navigation.filter(item =>
      canAccessPortalPath(
        brandingUser,
        item.path
      )
    );







  const annotationUser = useAuthUser();

  const authUser = useAuthUser();

  return (
    <>
      {mobileOpen && (
        <button
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={closeMobile}
          aria-label="Close navigation"
        />
      )}

      <aside
        className={`sidebar fixed inset-y-0 left-0 z-50
          flex flex-col transition-all duration-200
          ${mobileOpen
            ? "translate-x-0"
            : "-translate-x-full"}
          lg:translate-x-0
          ${collapsed ? "w-[76px]" : "w-64"}`}
      >
        <div className="flex items-center gap-3 px-4 py-7">
          <div className="grid place-items-center
            rounded-xl bg-teal-600 text-white w-11 h-11
            shrink-0">
            <Activity size={25} />
          </div>

          {!collapsed && (
            <div>
              <div className="font-bold text-lg text-white">
                Clinical AI
              </div>
              <div className="text-[9px] tracking-widest
                text-teal-300">
{brandingUser?.role === "administrator"
  ? "ADMINISTRATION CONSOLE"
  : brandingUser?.role === "doctor"
  ? "CLINICAL DECISION SUPPORT"
  : brandingUser?.role === "researcher"
  ? "RESEARCH LAB"
  : "CLINICAL PLATFORM"}
</div>
            </div>
          )}

          <button
            className="ml-auto lg:hidden"
            onClick={closeMobile}
            aria-label="Close menu"
          >
            <X size={19} />
          </button>
        </div>

        {!collapsed && (
          <div className="px-5 text-[10px]
            font-semibold tracking-widest text-slate-500 mb-3">
{brandingUser?.role === "administrator"
  ? "ADMIN WORKSPACE"
  : brandingUser?.role === "researcher"
  ? "RESEARCH WORKSPACE"
  : "CLINICAL WORKSPACE"}
</div>
        )}

        <nav className="space-y-1 px-3">
          {permissionAwareNavigation.map(item => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              onClick={closeMobile}
              title={item.label}
              aria-label={item.label}
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""}
                ${collapsed ? "justify-center" : ""}`
              }
            >
              <item.icon size={19} className="shrink-0" />
              {!collapsed && item.label}
            </NavLink>
          ))}
        
          {authUser?.role === "administrator" && (
            <NavLink
              to="/account-management"
              onClick={closeMobile}
              title="Account Management"
              aria-label="Account Management"
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""}
                ${collapsed ? "justify-center" : ""}`
              }
            >
              <Users size={19} className="shrink-0" />
              {!collapsed && "Account Management"}
            </NavLink>
          )}

        
          {annotationUser?.active &&
           annotationUser.role === "administrator" && (

            <NavLink
              to="/ground-truth"
              onClick={closeMobile}
              title="Ground-Truth Annotation"
              aria-label="Ground-Truth Annotation"
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""}
                ${collapsed ? "justify-center" : ""}`
              }
            >

              <ClipboardCheck size={19} className="shrink-0" />

              {!collapsed && "Ground-Truth Annotation"}

            </NavLink>

          )}

        </nav>

        <div className="mt-auto p-3 space-y-3">
          <div className="rounded-xl bg-white/5 p-3">
            <div className="flex items-center gap-2">
              <span
                title={online ? "Backend online" : "Backend unavailable"}
                className={`w-2.5 h-2.5 rounded-full shrink-0
                  ${online ? "bg-emerald-400" : "bg-rose-400"}`}
              />

              {!collapsed && (
                <span className="text-xs">
                  {online ? "Backend online" : "Backend unavailable"}
                </span>
              )}
            </div>

            {!collapsed && (
              <p className="text-[11px] mt-3 text-slate-400">
                Academic research environment
              </p>
            )}
          </div>

          <button
            className="hidden lg:flex nav-item justify-center"
            onClick={toggleCollapse}
            aria-label="Toggle sidebar"
            title="Toggle sidebar"
          >
            {collapsed
              ? <PanelLeftOpen size={19} />
              : <PanelLeftClose size={19} />}
            {!collapsed && "Collapse sidebar"}
          </button>
        </div>
      </aside>
    </>
  );
}
