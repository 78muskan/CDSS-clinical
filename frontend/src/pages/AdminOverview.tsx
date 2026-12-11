
import { useQuery } from "@tanstack/react-query";

import { useNavigate } from "react-router-dom";

import {
  ShieldCheck,
  Users,
  Stethoscope,
  GraduationCap,
  Database,
  FileText,
  ClipboardCheck,
  Activity,
  RefreshCw,
  ArrowUpRight,
  Server
} from "lucide-react";

import {
  Card,
  Button,
  ErrorState
} from "../components/ui";

import {
  api,
  getStats,
  getHealth,
  getErrorMessage
} from "../services/api";

import {
  useAuthUser
} from "../security/AuthContext";


interface AccountSummary {
  id: number;
  role: string;
  active: boolean;
}

interface EvaluationSummary {
  approved_questions: number;
  pending_questions: number;
  out_of_scope_questions?: number;
}


export default function AdminOverview() {

  const user = useAuthUser();

  const navigate = useNavigate();

  const authorized =
    user?.active === true &&
    user.role === "administrator";

  const health = useQuery({
    queryKey: ["admin-health", user?.id],
    queryFn: getHealth,
    enabled: authorized,
    refetchInterval: 15000,
    retry: false
  });

  const stats = useQuery({
    queryKey: ["admin-stats", user?.id],
    queryFn: getStats,
    enabled: authorized,
    refetchInterval: 30000,
    retry: false,
    gcTime: 0
  });

  const accounts = useQuery({
    queryKey: ["admin-accounts", user?.id],
    enabled: authorized,
    retry: false,
    gcTime: 0,
    queryFn: async () => {

      const { data } = await api.get<AccountSummary[]>(
        "/auth/users"
      );

      if (!Array.isArray(data)) {
        throw new Error("Unexpected account response");
      }

      return data;

    }
  });

  const evaluation = useQuery({
    queryKey: ["admin-evaluation", user?.id],
    enabled: authorized,
    retry: false,
    gcTime: 0,
    queryFn: async () => {

      const { data } = await api.get<EvaluationSummary>(
        "/evaluation/dataset"
      );

      return data;

    }
  });

  if (!authorized) {

    return <ErrorState message="Access denied" />;

  }

  const users = accounts.isError
    ? undefined
    : accounts.data;

  const doctors = users?.filter(
    item => item.role === "doctor"
  );

  const researchers = users?.filter(
    item => item.role === "researcher"
  );

  const inactiveAccounts = users?.filter(
    item =>
      item.role !== "administrator" &&
      !item.active
  );

  const cards = [
    {
      title: "Registered accounts",
      value: users?.length ?? "--",
      icon: Users,
      description: "All registered platform accounts"
    },
    {
      title: "Doctors",
      value: doctors?.length ?? "--",
      icon: Stethoscope,
      description: "Registered doctor accounts"
    },
    {
      title: "Researchers",
      value: researchers?.length ?? "--",
      icon: GraduationCap,
      description: "Registered researcher accounts"
    },
    {
      title: "Inactive accounts",
      value: inactiveAccounts?.length ?? "--",
      icon: ShieldCheck,
      description: "Non-admin accounts currently inactive"
    },
    {
      title: "Medical documents",
      value: stats.isError
        ? "--"
        : stats.data?.indexed_documents ?? "--",
      icon: FileText,
      description: "Indexed knowledge documents"
    },
    {
      title: "Indexed pages",
      value: stats.isError
        ? "--"
        : stats.data?.indexed_pages ?? "--",
      icon: Database,
      description: "Available indexed medical pages"
    },
    {
      title: "Approved evaluation questions",
      value: evaluation.isError
        ? "--"
        : evaluation.data?.approved_questions ?? "--",
      icon: ClipboardCheck,
      description: "Reviewed ground-truth questions"
    },
    {
      title: "Pending evaluation questions",
      value: evaluation.isError
        ? "--"
        : evaluation.data?.pending_questions ?? "--",
      icon: ClipboardCheck,
      description: "Questions requiring evidence review"
    }
  ];

  const modules = [
    {
      title: "Security and Maintenance",
      description: "Review security events and database backups.",
      path: "/security-management",
      icon: ShieldCheck
    },

    {
      title: "Account Management",
      description: "Manage registered accounts.",
      path: "/account-management",
      icon: Users
    },

    {
      title: "Ground-Truth Annotation",
      description: "Review research evidence labels.",
      path: "/ground-truth",
      icon: ClipboardCheck
    },

    {
      title: "Knowledge Base Management",
      description: "Manage indexed medical documents.",
      path: "/documents",
      icon: Database
    },
    {
      title: "Query Oversight",
      description: "Review authorized research query records.",
      path: "/history",
      icon: ClipboardCheck
    },
    {
      title: "Evidence Oversight",
      description: "Inspect stored medical evidence.",
      path: "/evidence",
      icon: FileText
    },
    {
      title: "System Information",
      description: "Review backend and technology status.",
      path: "/settings",
      icon: Server
    }
  ];

  function refresh() {

    void health.refetch();
    void stats.refetch();
    void accounts.refetch();
    void evaluation.refetch();

  }

  return (

    <div className="space-y-6">

      <div className="hero">

        <div className="relative z-10 max-w-2xl">

          <div className="flex items-center gap-2
            text-teal-200 text-xs tracking-widest">

            <ShieldCheck size={18} />

            ADMINISTRATION WORKSPACE

          </div>

          <h1 className="text-3xl md:text-4xl
            font-bold tracking-tight mt-4">

            Platform Administration

          </h1>

          <p className="text-slate-300 text-sm
            leading-relaxed mt-4">

            Manage users, medical knowledge,
            system operations and research evaluation
            from a centralized administration workspace.

          </p>

          <p className="text-teal-200 text-sm mt-4">

            Signed in as {user?.username}

          </p>

        </div>

      </div>

      <div className="flex flex-wrap
        items-center justify-between gap-3">

        <div>

          <h2 className="font-bold text-lg">

            Administration Overview

          </h2>

          <p className="muted text-xs mt-1">

            Live platform statistics

          </p>

        </div>

        <Button
          variant="secondary"
          onClick={refresh}
        >

          <RefreshCw size={16} />

          Refresh

        </Button>

      </div>

      {[
        ["System health", health],
        ["Platform statistics", stats],
        ["Account statistics", accounts],
        ["Research evaluation", evaluation]
      ].map(([label, result]) => {

        if (typeof result === "string") return null;

        return result.isError ? (

          <ErrorState
            key={String(label)}
            message={
              String(label) + ": " +
              getErrorMessage(result.error)
            }
          />

        ) : null;

      })}

      <div className="grid grid-cols-1
        md:grid-cols-2 gap-4">

        <Card>

          <div className="flex items-center gap-3">

            <div className="icon-tile">

              <Activity size={22} />

            </div>

            <div>

              <p className="muted text-xs">

                Backend status

              </p>

              <p className="font-bold mt-1">

                {health.isError
                  ? "Unavailable"
                  : health.data?.status ?? "Checking"}

              </p>

            </div>

          </div>

        </Card>

        <Card>

          <div className="flex items-center gap-3">

            <div className="icon-tile">

              <Database size={22} />

            </div>

            <div>

              <p className="muted text-xs">

                Medical evidence index

              </p>

              <p className="font-bold mt-1">

                {health.isError
                  ? "Unavailable"
                  : health.data
                    ? health.data.index_ready
                      ? "Ready"
                      : "Not ready"
                    : "Checking"}

              </p>

            </div>

          </div>

        </Card>

      </div>

      <div className="grid grid-cols-1
        sm:grid-cols-2 xl:grid-cols-4 gap-4">

        {cards.map(item => (

          <Card key={item.title}>

            <div className="flex items-start
              justify-between gap-3">

              <p className="muted text-sm">

                {item.title}

              </p>

              <div className="icon-tile">

                <item.icon size={20} />

              </div>

            </div>

            <p className="text-3xl font-bold mt-3">

              {item.value}

            </p>

            <p className="muted text-xs mt-3">

              {item.description}

            </p>

          </Card>

        ))}

      </div>

      <h2 className="font-bold text-lg">

        Management Workspace

      </h2>

      <div className="grid grid-cols-1
        md:grid-cols-2 gap-4">

        {modules.map(module => (

          <Card key={module.path}>

            <div className="flex items-start gap-3">

              <div className="icon-tile">

                <module.icon size={22} />

              </div>

              <div className="flex-1">

                <h3 className="font-semibold">

                  {module.title}

                </h3>

                <p className="muted text-sm mt-2">

                  {module.description}

                </p>

                <Button
                  variant="secondary"
                  className="mt-4"
                  onClick={() => navigate(module.path)}
                >

                  Open workspace

                  <ArrowUpRight size={15} />

                </Button>

              </div>

            </div>

          </Card>

        ))}

      </div>

      <div className="safety-notice">

        <p className="font-semibold">

          Administration and research limitations

        </p>

        <p className="mt-2">

          Platform availability does not establish
          clinical accuracy or clinical validation.
          Use synthetic or de-identified information only.

        </p>

      </div>

    </div>

  );

}
