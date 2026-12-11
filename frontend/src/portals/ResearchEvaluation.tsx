import { useState } from "react";

import {
  Search,
  Database,
  Activity,
  FileText,
  Download,
  RefreshCw
} from "lucide-react";

import { api, getErrorMessage } from "../services/api";

type RecordData = Record<string, unknown>;

interface Props {
  page: string;
  dataset: RecordData | null;
  refresh: () => Promise<void>;
}

const panel =
  "rounded-2xl border border-slate-500/20 p-5 md:p-6";

export default function ResearchEvaluation({
  page,
  dataset,
  refresh
}: Props) {

  const questions: RecordData[] =
    Array.isArray(dataset?.questions)
      ? dataset.questions
      : [];

  const [selected, setSelected] = useState("");
  const [topK, setTopK] = useState(5);

  const [confirmed, setConfirmed] = useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [result, setResult] =
    useState<RecordData | null>(null);

  const [runs, setRuns] =
    useState<RecordData[]>([]);

  const [record, setRecord] =
    useState<RecordData | null>(null);

  const [pages, setPages] =
    useState<RecordData[]>([]);

  const [pageIndex, setPageIndex] = useState("");

  const [evidence, setEvidence] =
    useState<RecordData | null>(null);

  const question = questions.find(
    item => String(item.id) === selected
  );

  async function request(action: () => Promise<void>) {

    setBusy(true);
    setError("");

    try {

      await action();

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }

  }

  async function retrieve() {

    if (!question || !confirmed) return;

    setResult(null);

    await request(async () => {

      const response = await api.post(
        "/evaluation/retrieve",
        {
          question: question.question,
          top_k: topK,
          synthetic_or_deidentified: true
        },
        { timeout: 180000 }
      );

      setResult(response.data);

    });

  }

  async function loadRuns() {

    await request(async () => {

      const response =
        await api.get("/evaluation/runs");

      setRuns(
        Array.isArray(response.data)
          ? response.data
          : []
      );

    });

  }

  async function loadRun(id: string) {

    setRecord(null);

    await request(async () => {

      const response = await api.get(
        `/evaluation/runs/${encodeURIComponent(id)}`
      );

      setRecord(response.data);

    });

  }

  async function loadPages() {

    await request(async () => {

      const response =
        await api.get("/evaluation/pages");

      setPages(
        Array.isArray(response.data)
          ? response.data
          : []
      );

    });

  }

  async function inspectPage() {

    const item = pages[Number(pageIndex)];

    if (!pageIndex || !item) return;

    setEvidence(null);

    await request(async () => {

      const response = await api.get(
        "/evaluation/page",
        {
          params: {
            source: item.source,
            page: item.page
          }
        }
      );

      setEvidence(response.data);

    });

  }

  function downloadJson(data: unknown, filename: string) {

    const blob = new Blob(
      [JSON.stringify(data, null, 2)],
      { type: "application/json" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = filename;

    link.click();

    URL.revokeObjectURL(url);

  }

  const button =
    "rounded-xl bg-teal-700 px-4 py-3 text-sm " +
    "font-medium text-white disabled:opacity-40";

  const field =
    "w-full rounded-xl border border-slate-500/30 " +
    "bg-transparent p-3";

  const sources: RecordData[] =
    Array.isArray(result?.sources)
      ? result.sources
      : [];

  const chunks: RecordData[] =
    Array.isArray(evidence?.chunks)
      ? evidence.chunks
      : [];

  return (

    <div className="space-y-6">

      {error && (

        <p
          role="alert"
          className="rounded-xl bg-red-500/10 p-4 text-sm text-red-500"
        >
          {error}
        </p>

      )}

      {page === "dataset" && (

        <>

          <section className={panel}>

            <div className="flex items-center justify-between gap-3">

              <h2 className="flex items-center gap-3 text-xl font-semibold">
                <Database className="text-teal-500" />
                Ground-truth dataset
              </h2>

              <button
                className={button}
                onClick={() => void refresh()}
              >
                Refresh
              </button>

            </div>

            <p className="mt-4 text-sm opacity-70">
              Review the existing research questions.
              Relevance approval requires actual medical
              evidence review.
            </p>

            <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-4">

              {[
                ["Total", questions.length],
                ["Approved", dataset?.approved_questions],
                ["Pending", dataset?.pending_questions],
                ["Out of scope", dataset?.out_of_scope_questions]
              ].map(([label, value]) => (

                <div
                  key={String(label)}
                  className="rounded-xl border border-slate-500/20 p-4"
                >

                  <p className="text-xs opacity-70">
                    {String(label)}
                  </p>

                  <p className="mt-3 text-2xl font-bold">
                    {dataset
                      ? String(value ?? "N/A")
                      : "N/A"}
                  </p>

                </div>

              ))}

            </div>

            <div className="mt-6 overflow-x-auto">

              <table className="w-full text-left text-sm">

                <thead>
                  <tr className="border-b border-slate-500/20">
                    <th className="p-3">ID</th>
                    <th className="p-3">Question</th>
                    <th className="p-3">Category</th>
                    <th className="p-3">Decision</th>
                  </tr>
                </thead>

                <tbody>

                  {questions.map(item => {

                    const annotation =
                      item.annotation as RecordData | null;

                    return (

                      <tr
                        key={String(item.id)}
                        className="border-b border-slate-500/10"
                      >

                        <td className="p-3">
                          {String(item.id)}
                        </td>

                        <td className="p-3">
                          {String(item.question)}
                        </td>

                        <td className="p-3">
                          {String(item.category ?? "-")}
                        </td>

                        <td className="p-3 text-teal-500">
                          {String(annotation?.decision ?? "unreviewed")}
                        </td>

                      </tr>

                    );

                  })}

                </tbody>

              </table>

              {!questions.length && (
                <p className="py-5 text-sm opacity-70">
                  No evaluation questions loaded.
                </p>
              )}

            </div>

            <button
              className={button + " mt-5"}
              disabled={!dataset}
              onClick={() =>
                downloadJson(dataset, "evaluation_dataset.json")
              }
            >
              Export dataset JSON
            </button>

          </section>

          <section className={panel + " space-y-4"}>

            <h2 className="text-lg font-semibold">
              Medical evidence inspection
            </h2>

            <button
              className={button}
              disabled={busy}
              onClick={() => void loadPages()}
            >
              Load indexed pages
            </button>

            <select
              className={field}
              value={pageIndex}
              onChange={e => setPageIndex(e.target.value)}
            >

              <option value="">Select indexed evidence page</option>

              {pages.map((item, index) => (

                <option
                  key={index}
                  value={String(index)}
                  className="text-slate-900"
                >
                  {String(item.source)} | Page {String(item.page)}
                </option>

              ))}

            </select>

            <button
              className={button}
              disabled={busy || !pageIndex}
              onClick={() => void inspectPage()}
            >
              Inspect evidence
            </button>

            {chunks.map((item, index) => (

              <details
                key={index}
                className="rounded-xl border border-slate-500/20 p-4"
              >

                <summary className="cursor-pointer font-medium">
                  Evidence passage {index + 1}
                </summary>

                <p className="mt-4 whitespace-pre-wrap text-sm">
                  {String(item.text ?? "")}
                </p>

              </details>

            ))}

          </section>

        </>

      )}

      {page === "retrieval" && (

        <>

          <section className={panel + " space-y-5"}>

            <h2 className="flex items-center gap-3 text-xl font-semibold">
              <Search className="text-teal-500" />
              Semantic retrieval laboratory
            </h2>

            <p className="text-sm opacity-70">
              Evaluate document retrieval using the
              existing embedding model without generating
              a clinical answer.
            </p>

            <label className="block text-sm">

              Evaluation question

              <select
                className={field + " mt-2"}
                value={selected}
                onChange={e => setSelected(e.target.value)}
              >

                <option value="">Select research question</option>

                {questions.map(item => (

                  <option
                    key={String(item.id)}
                    value={String(item.id)}
                    className="text-slate-900"
                  >
                    {String(item.question)}
                  </option>

                ))}

              </select>

            </label>

            <label className="block text-sm">

              Top-K retrieval

              <select
                className={field + " mt-2"}
                value={topK}
                onChange={e => setTopK(Number(e.target.value))}
              >

                {[1, 3, 5, 7, 10].map(k => (

                  <option
                    key={k}
                    value={k}
                    className="text-slate-900"
                  >
                    {k} evidence passages
                  </option>

                ))}

              </select>

            </label>

            <label className="flex items-center gap-3 text-sm">

              <input
                type="checkbox"
                checked={confirmed}
                onChange={e => setConfirmed(e.target.checked)}
              />

              I confirm this is an academic or
              de-identified research question.

            </label>

            <button
              className={button}
              disabled={busy || !question || !confirmed}
              onClick={() => void retrieve()}
            >

              {busy
                ? "Retrieving evidence..."
                : "Run retrieval test"}

            </button>

          </section>

          {result && (

            <>

              <section className={panel}>

                <h2 className="flex items-center gap-3 font-semibold">
                  <Activity className="text-teal-500" />
                  Measured retrieval results
                </h2>

                <div className="mt-5 grid grid-cols-3 gap-3">

                  {[
                    ["Requested K", result.requested_k],
                    ["Returned chunks", result.returned_chunks],
                    [
                      "Latency",
                      typeof result.latency_ms === "number"
                        ? result.latency_ms.toFixed(2) + " ms"
                        : "N/A"
                    ]
                  ].map(([label, value]) => (

                    <div
                      key={String(label)}
                      className="rounded-xl border border-slate-500/20 p-4"
                    >

                      <p className="text-xs opacity-70">
                        {String(label)}
                      </p>

                      <p className="mt-3 text-xl font-bold">
                        {String(value ?? "N/A")}
                      </p>

                    </div>

                  ))}

                </div>

              </section>

              {sources.map((item, index) => (

                <section key={index} className={panel}>

                  <div className="flex items-center gap-3">

                    <FileText className="text-teal-500" />

                    <h3 className="font-semibold">
                      Evidence {index + 1}
                    </h3>

                  </div>

                  <p className="mt-3 break-all text-sm">
                    {String(item.source ?? "Unknown source")}
                  </p>

                  <p className="mt-2 text-xs text-teal-500">

                    Pages: {String(item.page_start ?? item.page ?? "N/A")}
                    {" - "}
                    {String(item.page_end ?? item.page ?? "N/A")}

                    {" | Similarity: "}

                    {typeof item.similarity === "number"
                      ? item.similarity.toFixed(4)
                      : typeof item.score === "number"
                        ? item.score.toFixed(4)
                        : "N/A"}

                  </p>

                  <p className="mt-4 whitespace-pre-wrap text-sm opacity-80">
                    {String(item.text ?? item.content ?? "")}
                  </p>

                </section>

              ))}

              <button
                className={button}
                onClick={() =>
                  downloadJson(result, "retrieval_result.json")
                }
              >
                Export retrieval results
              </button>

            </>

          )}

        </>

      )}

      {page === "evaluation" && (

        <section className={panel + " space-y-5"}>

          <h2 className="text-xl font-semibold">
            Saved evaluation experiments
          </h2>

          <p className="text-sm opacity-70">
            Inspect previously completed evaluation runs
            stored by the existing research backend.
          </p>

          <button
            className={button + " flex items-center gap-2"}
            disabled={busy}
            onClick={() => void loadRuns()}
          >

            <RefreshCw size={17} />

            Load saved experiments

          </button>

          {runs.map(item => (

            <button
              key={String(item.id)}
              className="block w-full rounded-xl border border-slate-500/20 p-4 text-left hover:border-teal-500"
              disabled={busy}
              onClick={() => void loadRun(String(item.id))}
            >

              <p className="font-medium">
                {String(item.kind ?? "Evaluation")}
              </p>

              <p className="mt-2 text-xs opacity-70">
                {String(item.created_at ?? "")}
              </p>

              <p className="mt-1 text-xs opacity-50">
                {String(item.id)}
              </p>

            </button>

          ))}

          {record && (

            <>

              <pre className="max-h-[600px] overflow-auto whitespace-pre-wrap rounded-xl border border-slate-500/20 p-4 text-xs">
                {JSON.stringify(record, null, 2)}
              </pre>

              <button
                className={button + " flex items-center gap-2"}
                onClick={() =>
                  downloadJson(record, "evaluation_run.json")
                }
              >

                <Download size={17} />

                Export evaluation run

              </button>

            </>

          )}

        </section>

      )}

    </div>

  );

}
