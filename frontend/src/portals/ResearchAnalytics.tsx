import { useEffect, useState } from "react";

import {
  Activity,
  BarChart3,
  Download,
  FileText,
  RefreshCw
} from "lucide-react";

import { api, getErrorMessage } from "../services/api";

type Data = Record<string, any>;

interface Props {
  page: string;
  dataset: Data | null;
}

const panel =
  "rounded-2xl border border-slate-500/20 p-5 md:p-6";

const button =
  "rounded-xl bg-teal-700 px-4 py-3 text-sm font-medium text-white disabled:opacity-40";

const field =
  "w-full rounded-xl border border-slate-500/30 bg-transparent p-3";

function number(value: unknown, digits = 2) {
  return typeof value === "number" && Number.isFinite(value)
    ? value.toFixed(digits)
    : "N/A";
}

function percentage(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? (value * 100).toFixed(2) + "%"
    : "N/A";
}

function download(blob: Blob, filename: string) {

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;
  link.download = filename;

  document.body.appendChild(link);
  link.click();
  link.remove();

  window.setTimeout(() => URL.revokeObjectURL(url), 1000);

}

export default function ResearchAnalytics({
  page,
  dataset
}: Props) {

  const [runs, setRuns] = useState<Data[]>([]);

  const [selected, setSelected] = useState("");

  const [record, setRecord] =
    useState<Data | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function request(action: () => Promise<void>) {

    setBusy(true);
    setError("");
    setMessage("");

    try {

      await action();

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }

  async function loadRuns() {

    await request(async () => {

      const response =
        await api.get("/evaluation/runs");

      if (!Array.isArray(response.data)) {
        throw new Error("Unexpected evaluation runs response.");
      }

      setRuns(response.data);
      setSelected("");
      setRecord(null);

    });
  }

  useEffect(() => {

    void loadRuns();

  }, []);

  const filtered = runs.filter(item =>

    page === "reports"
      ? true
      : item.kind === "retrieval"

  );

  async function inspect() {

    if (!selected) return;

    setRecord(null);

    await request(async () => {

      const response = await api.get(
        `/evaluation/runs/${encodeURIComponent(selected)}`
      );

      setRecord(response.data);

    });
  }

  async function generatePdf() {

    if (!selected) return;

    await request(async () => {

      const response = await api.get(
        `/reports/evaluation/${encodeURIComponent(selected)}`,
        {
          responseType: "blob",
          timeout: 120000
        }
      );

      const blob = response.data as Blob;

      if (!blob.type.startsWith("application/pdf")) {
        throw new Error("The server did not return a PDF.");
      }

      const signature = await blob.slice(0, 5).text();

      if (signature !== "%PDF-") {
        throw new Error("Invalid PDF file.");
      }

      download(
        blob,
        `rag-evaluation-${selected}.pdf`
      );

      setMessage("PDF downloaded successfully.");

    });
  }

  function exportJson() {

    if (!record) return;

    download(
      new Blob(
        [JSON.stringify(record, null, 2)],
        { type: "application/json" }
      ),
      `evaluation-${record.id}.json`
    );

  }

  const data = record?.data;

  const summary: Data[] =
    Array.isArray(data?.summary)
      ? data.summary
      : [];

  const timings: Data[] =
    Array.isArray(data?.timing_records)
      ? data.timing_records
      : [];

  const maxLatency = Math.max(
    1,
    ...timings.map(item =>
      typeof item.latency_ms === "number"
        ? item.latency_ms
        : 0
    )
  );

  const outdated = Boolean(
    data &&
    dataset &&
    (
      (
        data.dataset_hash &&
        data.dataset_hash !== dataset.dataset_hash
      ) ||
      (
        data.index_hash &&
        data.index_hash !== dataset.index_hash
      )
    )
  );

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

      {message && (
        <p className="rounded-xl bg-teal-500/10 p-4 text-sm text-teal-500">
          {message}
        </p>
      )}

      <section className={panel + " space-y-5"}>

        <div className="flex items-center justify-between gap-3">

          <h2 className="text-xl font-semibold">

            {page === "analytics"
              ? "Research analytics"
              : page === "performance"
                ? "Retrieval performance"
                : "Research report centre"}

          </h2>

          <button
            className={button}
            disabled={busy}
            onClick={() => void loadRuns()}
          >
            <RefreshCw size={18} />
          </button>

        </div>

        <p className="text-sm opacity-70">
          Select a saved experiment from the existing
          research database. Results are not simulated.
        </p>

        <select
          className={field}
          value={selected}
          disabled={busy}
          onChange={e => {
            setSelected(e.target.value);
            setRecord(null);
            setMessage("");
          }}
        >

          <option value="">Select saved experiment</option>

          {filtered.map(item => (

            <option
              key={String(item.id)}
              value={String(item.id)}
              className="text-slate-900"
            >

              {String(item.kind)} |
              {" "}{String(item.created_at ?? "")} |
              {" "}{String(item.id).slice(0, 12)}

            </option>

          ))}

        </select>

        {!filtered.length && !busy && (

          <p className="rounded-xl bg-amber-500/10 p-4 text-sm text-amber-500">

            No matching saved experiments are available.
            Complete an actual evaluation first.

          </p>

        )}

        <div className="flex flex-wrap gap-3">

          <button
            className={button}
            disabled={busy || !selected}
            onClick={() => void inspect()}
          >
            Inspect experiment
          </button>

          {page === "reports" && (

            <button
              className={button + " flex items-center gap-2"}
              disabled={busy || !selected}
              onClick={() => void generatePdf()}
            >

              <Download size={17} />

              {busy ? "Processing..." : "Generate PDF report"}

            </button>

          )}

        </div>

      </section>

      {outdated && (

        <p className="rounded-xl bg-amber-500/10 p-4 text-sm text-amber-500">
          This experiment belongs to an older dataset
          or document index version.
        </p>

      )}

      {record && (

        <>

          <section className={panel}>

            <div className="flex items-center gap-3">

              <FileText className="text-teal-500" />

              <h2 className="font-semibold">
                Experiment information
              </h2>

            </div>

            <div className="mt-4 space-y-2 text-sm">

              <p>Run ID: {String(record.id)}</p>
              <p>Type: {String(record.kind)}</p>
              <p>Created: {String(record.created_at ?? "N/A")}</p>
              <p>Embedding model: {String(data?.embedding_model ?? "N/A")}</p>
              <p>Metric unit: {String(data?.metric_unit ?? "N/A")}</p>

            </div>

          </section>

          {record.kind === "retrieval" && (

            <section className={panel}>

              <div className="flex items-center gap-3">

                <Activity className="text-teal-500" />

                <h2 className="font-semibold">
                  Measured performance
                </h2>

              </div>

              <div className="mt-5 grid grid-cols-2 gap-4 xl:grid-cols-4">

                {[
                  ["Approved questions", data?.approved_questions],
                  ["Measured searches", data?.latency?.count],
                  ["Mean latency (ms)", number(data?.latency?.mean_ms)],
                  ["P95 latency (ms)", number(data?.latency?.p95_ms)]
                ].map(([label, value]) => (

                  <div
                    key={String(label)}
                    className="rounded-xl border border-slate-500/20 p-4"
                  >

                    <p className="text-xs opacity-70">
                      {String(label)}
                    </p>

                    <p className="mt-3 text-2xl font-bold">
                      {String(value ?? "N/A")}
                    </p>

                  </div>

                ))}

              </div>

            </section>

          )}

          {page === "analytics" && summary.length > 0 && (

            <section className={panel + " space-y-6"}>

              <h2 className="flex items-center gap-3 text-lg font-semibold">

                <BarChart3 className="text-teal-500" />

                Retrieval quality comparison

              </h2>

              {summary.map(item => (

                <div
                  key={String(item.k)}
                  className="space-y-3 border-b border-slate-500/10 pb-5"
                >

                  <h3 className="font-semibold">
                    Top-K = {String(item.k)}
                  </h3>

                  {[
                    ["Precision", "precision_at_k"],
                    ["Recall", "recall_at_k"],
                    ["MRR", "mrr_at_k"],
                    ["Hit rate", "hit_rate_at_k"]
                  ].map(([label, name]) => (

                    <div key={name}>

                      <div className="mb-2 flex justify-between text-sm">

                        <span>{label}</span>

                        <span>{percentage(item[name])}</span>

                      </div>

                      <div className="h-3 overflow-hidden rounded-full bg-slate-500/20">

                        <div
                          className="h-full rounded-full bg-teal-500"
                          style={{
                            width:
                              typeof item[name] === "number"
                                ? `${Math.max(0, Math.min(100, item[name] * 100))}%`
                                : "0%"
                          }}
                        />

                      </div>

                    </div>

                  ))}

                </div>

              ))}

              <p className="text-xs opacity-60">
                These are retrieval metrics, not clinical
                diagnostic accuracy measurements.
              </p>

            </section>

          )}

          {page === "performance" && (

            <section className={panel + " space-y-5"}>

              <h2 className="text-lg font-semibold">
                Recorded retrieval latency
              </h2>

              <p className="text-sm opacity-70">

                Measured at K = {String(data?.latency_requested_k ?? "N/A")}

              </p>

              {!timings.length && (

                <p className="text-sm opacity-70">
                  No individual timing records available.
                </p>

              )}

              {timings.slice(0, 100).map((item, index) => (

                <div key={index} className="space-y-2">

                  <div className="flex justify-between gap-3 text-xs">

                    <span>
                      {String(item.question_id ?? index + 1)}
                    </span>

                    <span>
                      {number(item.latency_ms)} ms
                    </span>

                  </div>

                  <div className="h-3 rounded-full bg-slate-500/20">

                    <div
                      className="h-full rounded-full bg-sky-500"
                      style={{
                        width: `${Math.max(0, Math.min(
                          100,
                          typeof item.latency_ms === "number"
                            ? item.latency_ms / maxLatency * 100
                            : 0
                        ))}%`
                      }}
                    />

                  </div>

                </div>

              ))}

              <p className="text-xs opacity-60">
                Showing up to 100 recorded measurements.
                Model warm-up and index access follow the
                backend benchmark methodology.
              </p>

            </section>

          )}

          {page === "reports" && (

            <section className={panel + " space-y-4"}>

              <h2 className="text-lg font-semibold">
                Report contents
              </h2>

              <p className="text-sm opacity-70">
                Reports contain actual stored research
                results and their associated evidence.
                No additional LLM generation is required.
              </p>

              <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-xl border border-slate-500/20 p-4 text-xs">

                {JSON.stringify(record, null, 2)}

              </pre>

            </section>

          )}

          <button
            className={button}
            onClick={exportJson}
          >
            Export experiment JSON
          </button>

        </>

      )}

      <p className="text-xs opacity-60">
        Academic research only. Not clinically validated.
        Use synthetic or de-identified data.
      </p>

    </div>

  );
}
