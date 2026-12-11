import ResearchAnalytics from "./ResearchAnalytics";
import ResearchBenchmark from "./ResearchBenchmark";
import ResearchEvaluation from "./ResearchEvaluation";
import { useState, useEffect } from "react";

import {
  Activity,
  FlaskConical,
  LayoutDashboard,
  Database,
  Search,
  Brain,
  BarChart3,
  ShieldCheck,
  LineChart,
  FileText,
  Moon,
  Sun,
  Menu,
  X,
  RefreshCw
} from "lucide-react";

import { api, getErrorMessage } from "../services/api";

const navigation = [
  {
    id: "overview",
    label: "Research Overview",
    icon: LayoutDashboard
  },
  {
    id: "dataset",
    label: "Evaluation Dataset",
    icon: Database
  },
  {
    id: "retrieval",
    label: "Retrieval Testing",
    icon: Search
  },
  {
    id: "evaluation",
    label: "RAG Evaluation",
    icon: Brain
  },
  {
    id: "benchmark",
    label: "Top-K Benchmarking",
    icon: BarChart3
  },
  {
    id: "audit",
    label: "Hallucination Audit",
    icon: ShieldCheck
  },
  {
    id: "analytics",
    label: "Advanced Analytics",
    icon: LineChart
  },
  {
    id: "performance",
    label: "Performance Metrics",
    icon: Activity
  },
  {
    id: "reports",
    label: "Research Reports",
    icon: FileText
  }
];

type Dataset = Record<string, unknown>;

export default function ResearchLabHome() {

  const [page, setPage] = useState("overview");
  const [dark, setDark] = useState(true);
  const [mobile, setMobile] = useState(false);

  const [dataset, setDataset] =
    useState<Dataset | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {

    setLoading(true);
    setError("");

    try {

      const response =
        await api.get("/evaluation/dataset");

      const data = response.data;

      setDataset(
        Array.isArray(data)
          ? { questions: data }
          : data
      );

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setLoading(false);

    }

  }

  useEffect(() => {
    void refresh();
  }, []);

  const current = navigation.find(
    item => item.id === page
  );

  const raw = dataset?.questions ?? dataset?.items;

  const questions: Record<string, unknown>[] =
    Array.isArray(raw)
      ? raw.filter(
          item => item && typeof item === "object"
        )
      : [];

  const summary =
    dataset?.summary &&
    typeof dataset.summary === "object"
      ? dataset.summary as Dataset
      : dataset;

  function count(name: string) {

    const value = summary?.[name];

    if (typeof value === "number") {
      return value;
    }

    return null;

  }

  const approved = count("approved_questions");
  const pending = count("pending_questions");
  const outOfScope = count("out_of_scope_questions");

  const total =
    count("total") ??
    (
      approved !== null &&
      pending !== null &&
      outOfScope !== null
        ? approved + pending + outOfScope
        : questions.length > 0
          ? questions.length
          : null
    );

  const metrics = [
    {
      label: "Evaluation questions",
      value: total,
      icon: Database
    },
    {
      label: "Approved questions",
      value: approved,
      icon: ShieldCheck
    },
    {
      label: "Pending approval",
      value: pending,
      icon: FileText
    },
    {
      label: "Out of scope",
      value: outOfScope,
      icon: Search
    }
  ];

  const panel =
    "rounded-2xl border p-6 " +
    (
      dark
        ? "bg-slate-900 border-slate-800"
        : "bg-white border-slate-200"
    );

  return (

    <div className={
      "min-h-screen flex " +
      (
        dark
          ? "bg-slate-950 text-slate-100"
          : "bg-slate-50 text-slate-900"
      )
    }>

      {mobile && (

        <button
          aria-label="Close menu"
          onClick={() => setMobile(false)}
          className="fixed inset-0 bg-black/50 z-30 lg:hidden"
        />

      )}

      <aside className={
        "fixed lg:sticky lg:top-0 inset-y-0 left-0 " +
        "z-40 w-64 shrink-0 overflow-y-auto " +
        "border-r transition-transform " +
        "lg:translate-x-0 lg:h-screen " +
        (
          mobile
            ? "translate-x-0 "
            : "-translate-x-full "
        ) +
        (
          dark
            ? "bg-slate-900 border-slate-800"
            : "bg-white border-slate-200"
        )
      }>

        <div className="flex items-center gap-3 p-6">

          <div className="rounded-xl bg-teal-700 p-3 text-white">
            <FlaskConical size={25} />
          </div>

          <div>
            <h2 className="font-bold">
              Clinical AI
            </h2>
            <p className="text-[10px] tracking-widest text-teal-500">
              RESEARCH LAB
            </p>
          </div>

          <button
            onClick={() => setMobile(false)}
            className="ml-auto lg:hidden"
            aria-label="Close sidebar"
          >
            <X size={19} />
          </button>

        </div>

        <p className="px-6 mb-4 text-[10px] tracking-widest opacity-60">
          RESEARCH WORKSPACE
        </p>

        <nav className="space-y-1 px-3">

          {navigation.map(item => (

            <button
              key={item.id}
              onClick={() => {
                setPage(item.id);
                setMobile(false);
              }}
              className={
                "flex w-full items-center gap-3 " +
                "rounded-xl p-3 text-left text-sm " +
                (
                  page === item.id
                    ? "bg-teal-700 text-white"
                    : "opacity-80 hover:bg-teal-500/10"
                )
              }
            >

              <item.icon size={18} />

              {item.label}

            </button>

          ))}

        </nav>

        <div className="m-4 rounded-xl border border-teal-500/20 p-4">

          <p className="text-sm font-semibold text-teal-500">
            Research environment
          </p>

          <p className="mt-2 text-xs opacity-60">
            Academic evaluation of evidence-grounded
            clinical AI systems.
          </p>

        </div>

      </aside>

      <main className="flex-1 min-w-0">

        <header className="flex items-center justify-between gap-3 border-b border-slate-500/20 p-4 md:px-8">

          <div className="flex items-center gap-3">

            <button
              className="lg:hidden"
              onClick={() => setMobile(true)}
              aria-label="Open sidebar"
            >
              <Menu />
            </button>

            <p className="text-sm opacity-70">
              Research Lab / {current?.label}
            </p>

          </div>

          <div className="flex gap-3">

            <button
              onClick={() => void refresh()}
              disabled={loading}
              aria-label="Refresh research dataset"
              className="rounded-lg border border-slate-500/20 p-2"
            >
              <RefreshCw
                size={18}
                className={loading ? "animate-spin" : ""}
              />
            </button>

            <button
              onClick={() => setDark(!dark)}
              aria-label="Switch theme"
              className="rounded-lg border border-slate-500/20 p-2"
            >
              {dark ? <Sun size={18} /> : <Moon size={18} />}
            </button>

          </div>

        </header>

        <div className="mx-auto max-w-7xl space-y-6 p-5 md:p-8">

          <div>
            <p className="text-xs font-semibold tracking-widest text-teal-500">
              CLINICAL AI RESEARCH
            </p>

            <h1 className="mt-2 text-3xl font-bold">
              {current?.label}
            </h1>
          </div>

          {error && (

            <p role="alert" className="rounded-xl bg-red-500/10 p-4 text-sm text-red-500">

              {error}

            </p>

          )}

          {page === "overview" ? (

            <>

              <p className="text-sm opacity-70">
                Evaluate the reliability, retrieval quality
                and grounding of the clinical RAG system.
              </p>

              <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">

                {metrics.map(item => (

                  <section
                    key={item.label}
                    className={panel}
                  >

                    <item.icon
                      size={23}
                      className="mb-4 text-teal-500"
                    />

                    <p className="text-sm opacity-70">
                      {item.label}
                    </p>

                    <p className="mt-3 text-3xl font-bold">
                      {loading ? "..." : item.value ?? "N/A"}
                    </p>

                  </section>

                ))}

              </div>

              <section className={panel}>

                <h2 className="text-lg font-semibold">
                  Research readiness
                </h2>

                <p className="mt-3 text-sm opacity-70">

                  {approved === null
                    ? "Dataset approval statistics are unavailable."
                    : approved > 0
                      ? "Approved ground-truth questions are available."
                      : "Approve ground-truth questions before benchmarking."}

                </p>

              </section>

              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                {navigation.slice(1).map(item => (

                  <button
                    key={item.id}
                    onClick={() => setPage(item.id)}
                    className={panel + " text-left hover:border-teal-500"}
                  >

                    <item.icon
                      size={25}
                      className="mb-4 text-teal-500"
                    />

                    <h2 className="font-semibold">
                      {item.label}
                    </h2>

                    <p className="mt-2 text-xs opacity-60">
                      Open research workspace
                    </p>

                  </button>

                ))}

              </div>

            </>

          
          ) : (
            page === "retrieval" ||
            page === "evaluation" ||
            page === "dataset"
          ) ? (

            <ResearchEvaluation
              page={page}
              dataset={dataset}
              refresh={refresh}
            />

          
          ) : (
            page === "benchmark" ||
            page === "audit"
          ) ? (

            <ResearchBenchmark
              key={page}
              page={page}
              dataset={dataset}
            />

          
          ) : (
            page === "analytics" ||
            page === "performance" ||
            page === "reports"
          ) ? (

            <ResearchAnalytics
              key={page}
              page={page}
              dataset={dataset}
            />

          ) : page === "__legacy_dataset" ? (




            <section className={panel}>

              <h2 className="text-xl font-semibold">
                Ground-truth dataset
              </h2>

              <p className="mt-2 text-sm opacity-70">
                Existing evaluation data from FastAPI.
              </p>

              <div className="mt-6 overflow-x-auto">

                {questions.length > 0 ? (

                  <table className="w-full text-left text-sm">

                    <thead>
                      <tr className="border-b border-slate-500/20">
                        <th className="p-3">Question</th>
                        <th className="p-3">Category</th>
                        <th className="p-3">Status</th>
                      </tr>
                    </thead>

                    <tbody>

                      {questions.map((item, index) => (

                        <tr
                          key={String(item.id ?? index)}
                          className="border-b border-slate-500/10"
                        >

                          <td className="p-3">
                            {String(item.question ?? "Unavailable")}
                          </td>

                          <td className="p-3">
                            {String(item.category ?? "-")}
                          </td>

                          <td className="p-3">
                            {String((item.annotation as Record<string, unknown> | null)?.decision ?? "unreviewed")}
                          </td>

                        </tr>

                      ))}

                    </tbody>

                  </table>

                ) : (

                  <p className="py-6 text-sm opacity-70">
                    No question records are available in
                    the current response format.
                  </p>

                )}

              </div>

            </section>

          ) : (

            <section className={panel}>

              <h2 className="text-xl font-semibold">
                {current?.label}
              </h2>

              <p className="mt-3 text-sm opacity-70">
                This research module will be connected
                to its existing backend API during the
                next integration stage.
              </p>

            </section>

          )}

          <footer className="py-5 text-center text-xs opacity-60">
            Clinical AI Research Lab |
            Academic research prototype |
            De-identified data only
          </footer>

        </div>

      </main>

    </div>

  );

}
