import { ShieldCheck as SecurityIcon } from "lucide-react";
import { UserRound as ProfileIcon } from "lucide-react";
import {
  LayoutDashboard,
  ClipboardList,
  BrainCircuit,
  LibraryBig,
  History,
  ScanSearch,
  Settings
} from "lucide-react";

export const navigation = [

  {
    label: "Security Management",
    path: "/security-management",
    icon: SecurityIcon
  },

  {
    label: "Overview",
    path: "/",
    icon: LayoutDashboard
  },
  {
    label: "Clinical Copilot",
    path: "/assistant",
    icon: BrainCircuit
  },

  {
    label: "Clinical Cases",
    path: "/cases",
    icon: ClipboardList
  },
  {
    label: "Knowledge Base",
    path: "/documents",
    icon: LibraryBig
  },
  {
    label: "Evidence Explorer",
    path: "/evidence",
    icon: ScanSearch
  },
  {
    label: "Query History",
    path: "/history",
    icon: History
  },
  {
    label: "System Information",
    path: "/settings",
    icon: Settings
  },

  {
    label: "My Profile",
    path: "/profile",
    icon: ProfileIcon
  }

];
