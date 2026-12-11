import AdminOverview from "./AdminOverview";

import DoctorOverview from "./DoctorOverview";

import {
  useAuthUser as useOverviewRole
} from "../security/AuthContext";


import { useAuthUser } from "../security/AuthContext";
import { getManagedDocuments } from "../services/documents";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import {
  ArrowUpRight,
  FileText,
  Database,
  MessagesSquare,
  Timer,
  Activity,
  ShieldCheck,
  RefreshCw,
  BrainCircuit,
  CheckCircle2,
  CircleAlert
} from "lucide-react";

import {
  Card,
  Button,
  EmptyState,
  ErrorState,
  LoadingState
} from "../components/ui";

import {
  getStats,
  getErrorMessage
} from "../services/api";

function AdministratorOverview() {
  const authUser = useAuthUser();

  const isAdministrator =
    authUser?.role === "administrator";

  const navigate = useNavigate();

  const query = useQuery({
    queryKey: ["stats", authUser?.role],
    queryFn: async () => {

      if (isAdministrator) {
        return getStats();
      }

      const documents = await getManagedDocuments();

      return {
        indexed_documents: documents.filter(
          item => item.chunks > 0
        ).length,

        indexed_chunks: documents.reduce(
          (total, item) => total + item.chunks, 0
        ),

        medical_pdfs: documents.filter(
          item => item.status !== "missing_pdf"
        ).length,

        health: {
          index_ready: documents.some(
            item => item.chunks > 0
          )
        },

        queries: {
          total_queries: null,
          average_latency: null,
          average_retrieval_latency: null,
          generated_answers: null
        },

        recent_activity: []
      } as unknown as Awaited<ReturnType<typeof getStats>>;

    },
    refetchInterval: 30000,
    retry: false
  });

  const stats = query.data;

  const cards = [
    {
      title: "Indexed documents",
      value: stats?.indexed_documents ?? "--",
      description: "Medical knowledge base",
      icon: FileText
    },
    {
      title: "Evidence chunks",
      value: stats?.indexed_chunks ?? "--",
      description: "Searchable passages",
      icon: Database
    },
    {
      title: "Saved research queries",
      value: stats?.queries.total_queries ?? "--",
      description: "Persistent query history",
      icon: MessagesSquare
    },
    {
      title: "Average response time",
      value: stats?.queries.average_latency != null
        ? `${stats.queries.average_latency.toFixed(2)}s`
        : "--",
      description: "Recorded query latency",
      icon: Timer
    }
  ];

  const pipeline = [
    {
      title: "Medical knowledge base",
      detail: stats
        ? `${stats.medical_pdfs} PDF files available`
        : "Unavailable",
      ready: Boolean(stats && stats.medical_pdfs > 0)
    },
    {
      title: "Vector index",
      detail: stats?.health.index_ready
        ? "Required index files present"
        : "Index not ready",
      ready: Boolean(stats?.health.index_ready)
    },
    {
      title: "Recorded retrieval activity",
      detail: stats?.queries.average_retrieval_latency != null
        ? `${stats.queries.average_retrieval_latency.toFixed(3)}s mean`
        : "No timing measurements",
      ready: stats?.queries.average_retrieval_latency != null
    },
    {
      title: "Recorded generation activity",
      detail: stats?.queries.generated_answers != null
        ? `${stats.queries.generated_answers} generated answers`
        : "Unavailable",
      ready: Boolean(
        stats && stats.queries.generated_answers > 0
      )
    },
    {
      title: "SQLite query persistence",
      detail: stats
        ? "Statistics retrieved successfully"
        : "Not verified",
      ready: Boolean(stats && !query.isError)
    }
  ];

  return (
    <div className="space-y-6">

      <div className="hero">
        <div className="relative z-10 max-w-2xl">
          <div className="flex items-center gap-2
            text-teal-200 text-xs tracking-widest font-semibold">
            <Activity size={16} />
            EVIDENCE-GROUNDED INTELLIGENCE
          </div>

          <h1 className="text-3xl md:text-4xl
            tracking-tight font-bold mt-4">
            Clinical intelligence,
            <br />
            built around evidence.
          </h1>

          <p className="text-slate-300 text-sm
            leading-relaxed mt-4 max-w-lg">
            Explore medical guidelines, retrieve relevant
            evidence and generate traceable AI-assisted
            research summaries.
          </p>

          <button
            className="button button-primary mt-6"
            onClick={() => navigate("/assistant")}
          >
            Open Clinical Copilot
            <ArrowUpRight size={17} />
          </button>
        </div>
      </div>

      {query.isError && (
        <ErrorState
          message={getErrorMessage(query.error)}
          retry={() => query.refetch()}
        />
      )}

      <div className="flex justify-between items-center">
        <div>
          <h2 className="font-bold text-lg">
            Workspace overview
          </h2>
          <p className="muted text-xs mt-1">
            Live application statistics
          </p>
        </div>

        <Button
          variant="secondary"
          onClick={() => query.refetch()}
          disabled={query.isFetching}
        >
          <RefreshCw size={15}
            className={query.isFetching ? "animate-spin" : ""}
          />
          Refresh
        </Button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2
        xl:grid-cols-4 gap-4">
        {(isAdministrator ? cards : cards.slice(0, 2)).map(item => (
          <Card key={item.title}>
            <div className="flex items-start justify-between gap-3">
              <p className="muted text-sm font-medium">
                {item.title}
              </p>
              <div className="icon-tile">
                <item.icon size={21} />
              </div>
            </div>

            <p className="text-3xl font-bold
              tracking-tight mt-3">
              {item.value}
            </p>

            <p className="muted text-xs mt-3">
              {item.description}
            </p>
          </Card>
        ))}
      </div>

      {query.isPending ? (
        <Card>
          <LoadingState message="Fetching dashboard statistics..." />
        </Card>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-5">

          <Card className="xl:col-span-3">
            <div className="flex items-center gap-3 mb-5">
              <div className="icon-tile">
                <BrainCircuit size={22} />
              </div>
              <div>
                <h2 className="font-bold">
                  RAG system overview
                </h2>
                <p className="muted text-xs mt-1">
                  Index availability and recorded activity
                </p>
              </div>
            </div>

            <div className="space-y-3">
              {(isAdministrator ? pipeline : pipeline.slice(0, 2)).map(item => (
                <div key={item.title}
                  className="soft-surface p-4
                    flex items-center gap-3">
                  {item.ready
                    ? <CheckCircle2 size={19}
                        className="accent-text shrink-0" />
                    : <CircleAlert size={19}
                        className="muted shrink-0" />}

                  <div className="flex-1">
                    <p className="text-sm font-medium">
                      {item.title}
                    </p>
                    <p className="muted text-xs mt-1">
                      {item.detail}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            <p className="muted text-xs mt-4">
              Index availability does not certify clinical
              accuracy or live Groq service availability.
            </p>
          </Card>

          {isAdministrator && (
<Card className="xl:col-span-2">
            <h2 className="font-bold">Recent activity</h2>
            <p className="muted text-xs mt-1">
              Latest persisted research queries
            </p>

            <div className="mt-5 space-y-3">
              {stats?.recent_activity.map(item => (
                <div
                  key={item.id}
                  className="soft-surface p-4"
                >
                  <div className="flex justify-between gap-3">
                    <p className="text-sm font-medium">
                      Research query #{item.id}
                    </p>
                    <span className="muted text-xs">
                      {item.latency != null
                        ? `${item.latency.toFixed(2)}s`
                        : "--"}
                    </span>
                  </div>

                  <p className="text-xs accent-text mt-2">
                    {item.status.replaceAll("_", " ")}
                  </p>

                  <p className="muted text-xs mt-2">
                    {new Date(item.created_at).toLocaleString()}
                  </p>
                </div>
              ))}

              {!stats?.recent_activity.length && (
                <EmptyState
                  title="No activity to display"
                  description="Recorded research queries will appear here."
                />
              )}
            </div>

            <Button
              variant="secondary"
              className="w-full mt-4"
              onClick={() => navigate("/history")}
            >
              View query history
              <ArrowUpRight size={15} />
            </Button>
          </Card>
          )}
        </div>
      )}

      <div className="safety-notice flex items-start gap-3">
        <ShieldCheck size={21} className="shrink-0" />
        <div>
          <p className="font-semibold">
            Responsible AI research environment
          </p>
          <p>
            This is an academic prototype. Use synthetic or
            de-identified research information only.
            Generated content requires verification against
            original clinical guidelines.
          </p>
        </div>
      </div>

    </div>
  );
}


function ExistingDashboard() {

  const portalUser = useOverviewRole();

  if (!portalUser?.active) {
    return <p>Authenticated access required.</p>;
  }

  if (portalUser.role === "administrator") {
    return <AdministratorOverview />;
  }

  if (portalUser.role === "doctor") {
    return <DoctorOverview />;
  }

  return (
    <div className="rounded-xl border p-6">
      <h1 className="text-xl font-bold">
        Research Workspace
      </h1>

      <p className="muted mt-3">
        Open the Research Lab to access
        evaluation and analytics.
      </p>
    </div>
  );
}


export default function Dashboard() {

  const dashboardUser = useAuthUser();

  if (
    dashboardUser?.active === true &&
    dashboardUser.role === "administrator"
  ) {

    return <AdminOverview />;

  }

  return <ExistingDashboard />;

}
