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
  }
];
