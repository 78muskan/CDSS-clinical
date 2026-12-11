
import {
  Navigate as PortalRedirect,
  useLocation as usePortalLocation
} from "react-router-dom";

import {
  useAuthUser as useRoutePermissionUser
} from "../../security/AuthContext";

import {
  canAccessPortalPath
} from "../../security/portalPermissions";

import { useState } from "react";
import { Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import Sidebar from "./Sidebar";
import Header from "./Header";
import CommandPalette from "./CommandPalette";

import { getHealth } from "../../services/api";

export default function MainLayout() {

  const routePermissionUser =
    useRoutePermissionUser();

  const portalLocation =
    usePortalLocation();


  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);

  const health = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
    refetchInterval: 15000,
    retry: false
  });

  const online =
    !health.isError &&
    health.data?.status === "online";

  return (
    <div className="min-h-screen">
      <Sidebar
        collapsed={collapsed}
        mobileOpen={mobileOpen}
        online={online}
        toggleCollapse={() => setCollapsed(!collapsed)}
        closeMobile={() => setMobileOpen(false)}
      />

      <main
        className={`min-w-0 transition-all duration-200
          ${collapsed ? "lg:ml-[76px]" : "lg:ml-64"}`}
      >
        <Header
          openMenu={() => {
            setCollapsed(false);
            setMobileOpen(true);
          }}
          openCommand={() => setCommandOpen(true)}
        />

        <div className="max-w-[1700px] mx-auto
          p-4 md:p-7">
          
{!routePermissionUser?.active ? (
  <p>Authenticated access required.</p>
) : canAccessPortalPath(
  routePermissionUser,
  portalLocation.pathname
) ? (
  <Outlet />
) : (
  <PortalRedirect to="/" replace />
)}

        </div>

        <footer className="p-5 text-center muted text-xs">
          Clinical AI CDSS - Academic research prototype
        </footer>
      </main>

      <CommandPalette
        open={commandOpen}
        setOpen={setCommandOpen}
      />
    </div>
  );
}
