import { useState } from "react";

import {
  BarChart3,
  ShieldCheck,
  Download,
  Play,
  AlertTriangle,
  Plus,
  Trash2
} from "lucide-react";

import { api, getErrorMessage } from "../services/api";

type Data = Record<string, any>;

interface Props {
  page: string;
  dataset: Data | null;
}

interface Claim {
  claim: string;
  label: string;
  source_id: string;
  evidence_quote: string;
}

const panel =
  "rounded-2xl border border-slate-500/20 p-5 md:p-6";

const button =
  "rounded-xl bg-teal-700 px-4 py-3 text-sm font-medium text-white disabled:opacity-40";

const field =
  "w-full rounded-xl border border-slate-500/30 bg-transparent p-3";

function percentage(value: unknown) {
  return typeof value === "number"
    ? (value * 100).toFixed(2) + "%"
    : "N/A";
}

function milliseconds(value: unknown) {
  return typeof value === "number"
    ? value.toFixed(2) + " ms"
    : "N/A";
}

function newClaim(): Claim {
  return {
    claim: "",
    label: "uncertain",
    source_id: "",
    evidence_quote: ""
  };
}

function exportJson(data: unknown, filename: string) {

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

export default function ResearchBenchmark({
  page,
  dataset
}: Props) {

  const [ks, setKs] =
    useState<number[]>([1, 3, 5, 7, 10]);

  const [repeats, setRepeats] = useState(3);
  const [topK, setTopK] = useState(5);
  const [questionId, setQuestionId] = useState("");

  const [confirmed, setConfirmed] = useState(false);
  const [reviewed, setReviewed] = useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [record, setRecord] = useState<Data | null>(null);
  const [review, setReview] = useState<Data | null>(null);

  const [claims, setClaims] = useState<Claim[]>([newClaim()]);

  const questions: Data[] =
    Array.isArray(dataset?.questions)
      ? dataset.questions
      : [];

  const approved =
    typeof dataset?.approved_questions === "number"
      ? dataset.approved_questions
      : null;

  const versionReady = Boolean(
    dataset?.dataset_hash && dataset?.index_hash
  );

  const data = record?.data;

  const summary: Data[] =
    Array.isArray(data?.summary)
      ? data.summary
      : [];

  const sources: Data[] =
    Array.isArray(data?.result?.sources)
      ? data.result.sources
      : [];

  const outdated = Boolean(
    data && (
      data.dataset_hash !== dataset?.dataset_hash ||
      data.index_hash !== dataset?.index_hash
    )
  );

  function versionFields() {
    return {
      dataset_hash: dataset?.dataset_hash,
      index_hash: dataset?.index_hash
    };
  }

  function toggleK(k: number) {
    setKs(current =>
      current.includes(k)
        ? current.filter(value => value !== k)
        : [...current, k].sort((a, b) => a - b)
    );
  }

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

  async function benchmark() {

    if (!approved || !ks.length || !versionReady) return;

    setRecord(null);

    await request(async () => {

      const response = await api.post(
        "/evaluation/benchmark",
        {
          ...versionFields(),
          top_k_values: ks,
          repeats
        },
        { timeout: 600000 }
      );

      setRecord(response.data);
    });
  }

  async function audit() {

    if (!questionId || !confirmed || !versionReady) return;

    setRecord(null);
    setReview(null);
    setClaims([newClaim()]);
    setReviewed(false);

    await request(async () => {

      const response = await api.post(
        "/evaluation/answer-audit",
        {
          ...versionFields(),
          question_id: questionId,
          top_k: topK,
          synthetic_confirmed: true
        },
        { timeout: 180000 }
      );

      setRecord(response.data);
    });
  }

  function updateClaim(
    index: number,
    name: keyof Claim,
    value: string
  ) {

    setClaims(current =>
      current.map((item, i) =>
        i === index
          ? { ...item, [name]: value }
          : item
      )
    );

    setReviewed(false);
    setReview(null);
  }

  async function saveReview() {

    if (!record || !reviewed || outdated) return;

    if (claims.some(item => !item.claim.trim())) {
      setError("Enter every factual claim before saving.");
      return;
    }

    await request(async () => {

      const response = await api.post(
        "/evaluation/grounding-review",
        {
          audit_id: record.id,
          claims,
          reviewed_all_factual_claims: true
        },
        { timeout: 180000 }
      );

      setReview(response.data);
    });
  }

  const metricFields = [
    ["Precision", "precision_at_k"],
    ["Recall", "recall_at_k"],
    ["MRR", "mrr_at_k"],
    ["Hit Rate", "hit_rate_at_k"]
  ];

  return (

    <div className="space-y-6">

      {error && (
        <p role="alert"
          className="rounded-xl bg-red-500/10 p-4 text-sm text-red-500">
          {error}
        </p>
      )}

      {busy && (
        <p role="status"
          className="rounded-xl bg-teal-500/10 p-4 text-sm text-teal-500">
          Research experiment is running. Do not submit another request.
        </p>
      )}

      {!versionReady && (
        <p className="rounded-xl bg-amber-500/10 p-4 text-sm text-amber-500">
          Dataset or index version is unavailable. Refresh the dataset.
        </p>
      )}

      {outdated && (
        <p className="rounded-xl bg-amber-500/10 p-4 text-sm text-amber-500">
          These results belong to a different dataset or index version.
        </p>
      )}

      {page === "benchmark" && (

        <>

          <section className={panel + " space-y-5"}>

            <h2 className="flex items-center gap-3 text-xl font-semibold">

              <BarChart3 className="text-teal-500" />

              Retrieval quality benchmark

            </h2>

            <p className="text-sm opacity-70">
              Compare retrieval quality across different
              Top-K values using reviewed ground-truth evidence.
            </p>

            <div className="rounded-xl border border-slate-500/20 p-4">

              <p className="text-sm opacity-70">
                Approved evaluation questions
              </p>

              <p className="mt-2 text-3xl font-bold">
                {approved ?? "N/A"}
              </p>

            </div>

            {!approved && (

              <div className="flex items-start gap-3 rounded-xl bg-amber-500/10 p-4 text-amber-500">

                <AlertTriangle size={20} />

                <p className="text-sm">
                  Approve ground-truth questions before
                  running the benchmark. An authorized
                  reviewer must inspect actual evidence.
                </p>

              </div>

            )}

            <div>

              <p className="mb-3 text-sm font-medium">
                Select Top-K values
              </p>

              <div className="flex flex-wrap gap-3">

                {[1, 3, 5, 7, 10].map(k => (

                  <button
                    key={k}
                    type="button"
                    disabled={busy}
                    aria-pressed={ks.includes(k)}
                    onClick={() => toggleK(k)}
                    className={
                      "rounded-xl border border-slate-500/20 px-5 py-3 " +
                      (ks.includes(k)
                        ? "bg-teal-700 text-white"
                        : "")
                    }
                  >

                    K = {k}

                  </button>

                ))}

              </div>

            </div>

            <label className="block text-sm">

              Repetitions per question

              <select
                className={field + " mt-2"}
                value={repeats}
                disabled={busy}
                onChange={e => setRepeats(Number(e.target.value))}
              >

                {[1, 2, 3, 4, 5].map(n => (

                  <option key={n} value={n} className="text-slate-900">
                    {n}
                  </option>

                ))}

              </select>

            </label>

            <button
              className={button + " flex items-center gap-2"}
              disabled={
                busy || !approved || !ks.length || !versionReady
              }
              onClick={() => void benchmark()}
            >

              <Play size={17} />

              {busy ? "Running benchmark..." : "Run benchmark"}

            </button>

          </section>

          {record && (

            <>

              <section className={panel}>

                <h2 className="text-xl font-semibold">
                  Benchmark results
                </h2>

                <p className="mt-2 text-xs opacity-60">
                  Run ID: {String(record.id)}
                </p>

                <div className="mt-5 grid grid-cols-2 gap-4 xl:grid-cols-4">

                  {[
                    ["Approved questions", data?.approved_questions],
                    ["Measured searches", data?.latency?.count],
                    ["Mean latency", milliseconds(data?.latency?.mean_ms)],
                    ["P95 latency", milliseconds(data?.latency?.p95_ms)]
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

              <section className={panel + " space-y-6"}>

                <h2 className="text-lg font-semibold">
                  Top-K quality comparison
                </h2>

                {summary.map(row => (

                  <div key={String(row.k)} className="space-y-3">

                    <h3 className="font-semibold text-teal-500">
                      K = {String(row.k)}
                    </h3>

                    {metricFields.map(([label, name]) => (

                      <div key={name}>

                        <div className="mb-2 flex justify-between text-sm">

                          <span>{label}</span>

                          <span>{percentage(row[name])}</span>

                        </div>

                        <div className="h-2 overflow-hidden rounded-full bg-slate-500/20">

                          <div
                            className="h-full rounded-full bg-teal-500"
                            style={{
                              width:
                                typeof row[name] === "number"
                                  ? `${Math.max(0, Math.min(100, row[name] * 100))}%`
                                  : "0%"
                            }}
                          />

                        </div>

                      </div>

                    ))}

                  </div>

                ))}

                <div className="overflow-x-auto">

                  <table className="w-full text-left text-sm">

                    <thead>
                      <tr className="border-b border-slate-500/20">
                        <th className="p-3">K</th>
                        <th className="p-3">Precision</th>
                        <th className="p-3">Recall</th>
                        <th className="p-3">MRR</th>
                        <th className="p-3">Hit Rate</th>
                      </tr>
                    </thead>

                    <tbody>

                      {summary.map(row => (

                        <tr
                          key={String(row.k)}
                          className="border-b border-slate-500/10"
                        >

                          <td className="p-3">{String(row.k)}</td>
                          <td className="p-3">{percentage(row.precision_at_k)}</td>
                          <td className="p-3">{percentage(row.recall_at_k)}</td>
                          <td className="p-3">{percentage(row.mrr_at_k)}</td>
                          <td className="p-3">{percentage(row.hit_rate_at_k)}</td>

                        </tr>

                      ))}

                    </tbody>

                  </table>

                </div>

                <p className="text-xs opacity-60">
                  Results measure retrieval performance on
                  approved research questions, not clinical
                  diagnostic accuracy.
                </p>

                <button
                  className={button + " flex items-center gap-2"}
                  onClick={() =>
                    exportJson(record, `benchmark_${record.id}.json`)
                  }
                >

                  <Download size={17} />

                  Export complete benchmark

                </button>

              </section>

            </>

          )}

        </>

      )}

      {page === "audit" && (

        <>

          <section className={panel + " space-y-5"}>

            <h2 className="flex items-center gap-3 text-xl font-semibold">

              <ShieldCheck className="text-teal-500" />

              Citation and hallucination audit

            </h2>

            <p className="text-sm opacity-70">
              Check citation references automatically.
              Factual evidence support requires human review.
            </p>

            <label className="block text-sm">

              Research question

              <select
                className={field + " mt-2"}
                value={questionId}
                disabled={busy}
                onChange={e => setQuestionId(e.target.value)}
              >

                <option value="">Select evaluation question</option>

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

              Retrieval Top-K

              <select
                className={field + " mt-2"}
                value={topK}
                disabled={busy}
                onChange={e => setTopK(Number(e.target.value))}
              >

                {[1, 3, 5, 7, 10].map(k => (

                  <option key={k} value={k} className="text-slate-900">
                    {k}
                  </option>

                ))}

              </select>

            </label>

            <label className="flex items-center gap-3 text-sm">

              <input
                type="checkbox"
                checked={confirmed}
                disabled={busy}
                onChange={e => setConfirmed(e.target.checked)}
              />

              I confirm this is an academic question
              and authorize answer generation using Groq.

            </label>

            <button
              className={button}
              disabled={
                busy || !questionId || !confirmed || !versionReady
              }
              onClick={() => void audit()}
            >

              {busy ? "Generating audit..." : "Generate answer for audit"}

            </button>

          </section>

          {record && (

            <>

              <section className={panel + " space-y-5"}>

                <h2 className="text-lg font-semibold">
                  Citation audit results
                </h2>

                <div className="grid grid-cols-2 gap-4 md:grid-cols-3">

                  {[
                    [
                      "Citation occurrences",
                      data?.citation?.citation_occurrences
                    ],
                    [
                      "Citation validity",
                      percentage(data?.citation?.citation_validity)
                    ],
                    [
                      "Invalid citation IDs",
                      Array.isArray(data?.citation?.invalid_ids)
                        ? data.citation.invalid_ids.length
                        : "N/A"
                    ]
                  ].map(([label, value]) => (

                    <div
                      key={String(label)}
                      className="rounded-xl border border-slate-500/20 p-4"
                    >

                      <p className="text-xs opacity-70">{String(label)}</p>

                      <p className="mt-3 text-xl font-bold">
                        {String(value ?? "N/A")}
                      </p>

                    </div>

                  ))}

                </div>

                <h3 className="font-semibold">Generated answer</h3>

                <p className="whitespace-pre-wrap text-sm leading-relaxed">

                  {String(data?.result?.answer ?? "No generated answer available.")}

                </p>

                <h3 className="font-semibold">Retrieved sources</h3>

                {sources.map((item, index) => (

                  <details
                    key={index}
                    className="rounded-xl border border-slate-500/20 p-4"
                  >

                    <summary className="cursor-pointer break-all text-sm">

                      {String(item.id ?? index + 1)} |
                      {" "}{String(item.source ?? "Unknown source")}

                    </summary>

                    <p className="mt-3 text-xs text-teal-500">

                      Page: {String(item.page_start ?? item.page ?? "N/A")}

                    </p>

                    <p className="mt-3 whitespace-pre-wrap text-sm">

                      {String(item.text ?? item.content ?? "")}

                    </p>

                  </details>

                ))}

                <button
                  className={button}
                  onClick={() =>
                    exportJson(record, `audit_${record.id}.json`)
                  }
                >
                  Export citation audit
                </button>

              </section>

              {data?.result?.status === "generated" && !outdated && (

                <section className={panel + " space-y-5"}>

                  <h2 className="text-xl font-semibold">
                    Human evidence grounding review
                  </h2>

                  <p className="text-sm opacity-70">
                    Extract each factual claim from the answer
                    and assess it against the cited medical evidence.
                  </p>

                  {claims.map((item, index) => (

                    <div
                      key={index}
                      className="space-y-3 rounded-xl border border-slate-500/20 p-4"
                    >

                      <div className="flex justify-between">

                        <h3 className="font-semibold">
                          Claim {index + 1}
                        </h3>

                        <button
                          disabled={busy || claims.length === 1}
                          aria-label={`Remove claim ${index + 1}`}
                          onClick={() => {
                            setClaims(current =>
                              current.filter((_, i) => i !== index)
                            );
                            setReviewed(false);
                            setReview(null);
                          }}
                        >
                          <Trash2 size={18} />
                        </button>

                      </div>

                      <textarea
                        className={field}
                        placeholder="Exact factual claim"
                        maxLength={2000}
                        disabled={busy}
                        value={item.claim}
                        onChange={e =>
                          updateClaim(index, "claim", e.target.value)
                        }
                      />

                      <select
                        className={field}
                        value={item.label}
                        disabled={busy}
                        onChange={e =>
                          updateClaim(index, "label", e.target.value)
                        }
                      >

                        {["uncertain", "supported", "unsupported"].map(label => (

                          <option
                            key={label}
                            value={label}
                            className="text-slate-900"
                          >
                            {label}
                          </option>

                        ))}

                      </select>

                      <select
                        className={field}
                        value={item.source_id}
                        disabled={busy}
                        onChange={e =>
                          updateClaim(index, "source_id", e.target.value)
                        }
                      >

                        <option value="">Select cited evidence</option>

                        {sources.filter(item => item.id).map(source => (

                          <option
                            key={String(source.id)}
                            value={String(source.id)}
                            className="text-slate-900"
                          >
                            {String(source.id)}
                          </option>

                        ))}

                      </select>

                      <textarea
                        className={field}
                        placeholder="Supporting evidence excerpt"
                        maxLength={4000}
                        disabled={busy}
                        value={item.evidence_quote}
                        onChange={e =>
                          updateClaim(index, "evidence_quote", e.target.value)
                        }
                      />

                    </div>

                  ))}

                  <button
                    className={button + " flex items-center gap-2"}
                    disabled={busy || claims.length >= 30}
                    onClick={() => {
                      setClaims(current => [...current, newClaim()]);
                      setReviewed(false);
                      setReview(null);
                    }}
                  >

                    <Plus size={17} />

                    Add factual claim

                  </button>

                  <label className="flex items-center gap-3 text-sm">

                    <input
                      type="checkbox"
                      checked={reviewed}
                      disabled={busy}
                      onChange={e => setReviewed(e.target.checked)}
                    />

                    I reviewed all factual claims and their evidence.

                  </label>

                  <button
                    className={button}
                    disabled={busy || !reviewed || outdated}
                    onClick={() => void saveReview()}
                  >
                    Save grounding review
                  </button>

                  {review && (

                    <div className="space-y-4 rounded-xl border border-teal-500/30 p-4">

                      <h3 className="font-semibold">
                        Saved human review results
                      </h3>

                      <div className="grid grid-cols-2 gap-3">

                        {[
                          "reviewed_claims",
                          "supported",
                          "unsupported",
                          "uncertain"
                        ].map(name => (

                          <div
                            key={name}
                            className="rounded-xl border border-slate-500/20 p-3"
                          >

                            <p className="text-xs capitalize opacity-70">
                              {name.replace(/_/g, " ")}
                            </p>

                            <p className="mt-2 text-xl font-bold">
                              {String(review.data?.metrics?.[name] ?? "N/A")}
                            </p>

                          </div>

                        ))}

                      </div>

                      <p className="font-semibold text-teal-500">

                        Reviewer-labelled support rate:{" "}

                        {percentage(
                          review.data?.metrics?.reviewer_labelled_support_rate
                        )}

                      </p>

                      <p className="text-xs opacity-60">
                        Human-labelled evidence support is not
                        independently verified clinical accuracy.
                      </p>

                      <button
                        className={button}
                        onClick={() =>
                          exportJson(review, "grounding_review.json")
                        }
                      >
                        Export grounding review
                      </button>

                    </div>

                  )}

                </section>

              )}

            </>

          )}

        </>

      )}

    </div>

  );
}
