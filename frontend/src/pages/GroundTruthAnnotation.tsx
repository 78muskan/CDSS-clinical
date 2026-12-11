import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";

import {
  ClipboardCheck,
  Database,
  FileText,
  Search,
  ShieldCheck,
  RefreshCw,
  Trash2,
  Save
} from "lucide-react";

import { useAuthUser } from "../security/AuthContext";
import { api, getErrorMessage } from "../services/api";

interface PageLabel {
  source: string;
  page: number;
}

type Decision = "draft" | "answerable" | "out_of_scope";

interface Annotation {
  decision: Decision;
  notes: string;
  review_complete: boolean;
  relevant_pages: PageLabel[];
}

interface Question {
  id: string;
  question: string;
  category: string;
  annotation?: Annotation | null;
}

interface Dataset {
  dataset_hash: string;
  index_hash: string;
  embedding_model: string;
  approved_questions: number;
  pending_questions: number;
  out_of_scope_questions: number;
  questions: Question[];
}

interface Evidence {
  chunks: { text: string }[];
}

const panel =
  "rounded-2xl border border-slate-500/20 p-5 md:p-6";

const button =
  "rounded-xl bg-teal-700 px-4 py-3 text-sm font-medium text-white disabled:opacity-40";

const field =
  "w-full rounded-xl border border-slate-500/30 bg-transparent p-3";

function samePage(a: PageLabel, b: PageLabel) {
  return a.source === b.source && a.page === b.page;
}

function AnnotationWorkspace() {

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [pages, setPages] = useState<PageLabel[]>([]);

  const [questionId, setQuestionId] = useState("");
  const [documentName, setDocumentName] = useState("");
  const [pageNumber, setPageNumber] = useState("");

  const [evidence, setEvidence] = useState<Evidence | null>(null);
  const [inspected, setInspected] = useState<PageLabel | null>(null);

  const [relevant, setRelevant] = useState<PageLabel[]>([]);
  const [decision, setDecision] = useState<Decision>("draft");
  const [notes, setNotes] = useState("");
  const [confirmed, setConfirmed] = useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const question = dataset?.questions.find(
    item => item.id === questionId
  );

  const documents = Array.from(
    new Set(pages.map(item => item.source))
  ).sort();

  const documentPages = pages.filter(
    item => item.source === documentName
  );

  const selectedPage = documentPages.find(
    item => item.page === Number(pageNumber)
  );

  function restoreAnnotation(item?: Question) {

    const annotation = item?.annotation;

    setRelevant(annotation?.relevant_pages ?? []);
    setDecision(annotation?.decision ?? "draft");
    setNotes(annotation?.notes ?? "");

    // A new save requires explicit review confirmation.
    setConfirmed(false);

    setEvidence(null);
    setInspected(null);
  }

  async function refresh() {

    setBusy(true);
    setError("");
    setMessage("");

    try {

      const [datasetResponse, pageResponse] =
        await Promise.all([
          api.get("/evaluation/dataset"),
          api.get("/evaluation/pages")
        ]);

      const next = datasetResponse.data as Dataset;

      if (
        !Array.isArray(next.questions) ||
        !next.dataset_hash ||
        !next.index_hash ||
        !Array.isArray(pageResponse.data)
      ) {
        throw new Error("Unexpected evaluation response.");
      }

      setDataset(next);
      setPages(pageResponse.data);

      const current = next.questions.find(
        item => item.id === questionId
      );

      setQuestionId(current?.id ?? "");
      restoreAnnotation(current);

      setDocumentName("");
      setPageNumber("");

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  function selectQuestion(id: string) {

    setQuestionId(id);

    restoreAnnotation(
      dataset?.questions.find(item => item.id === id)
    );

    setMessage("");
    setError("");
  }

  async function inspectEvidence() {

    if (!selectedPage || !question || busy) return;

    setBusy(true);
    setError("");
    setEvidence(null);
    setInspected(null);

    try {

      const response = await api.get(
        "/evaluation/page",
        {
          params: {
            source: selectedPage.source,
            page: selectedPage.page
          }
        }
      );

      if (!Array.isArray(response.data?.chunks)) {
        throw new Error("Invalid evidence response.");
      }

      setEvidence(response.data);
      setInspected(selectedPage);

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }

  function addEvidence() {

    if (!inspected || !evidence || !evidence.chunks.length) {
      return;
    }

    if (relevant.some(item => samePage(item, inspected))) {
      return;
    }

    if (relevant.length >= 200) {
      setError("Maximum 200 relevant pages per annotation.");
      return;
    }

    setRelevant(current => [...current, inspected]);

    setConfirmed(false);
    setMessage("");
  }

  function removeEvidence(item: PageLabel) {

    setRelevant(current =>
      current.filter(value => !samePage(value, item))
    );

    setConfirmed(false);
    setMessage("");
  }

  const valid = Boolean(
    dataset &&
    question &&
    notes.trim().length >= 10 &&
    notes.trim().length <= 2000 &&
    (
      decision === "draft" ||
      (
        decision === "answerable" &&
        relevant.length > 0 &&
        confirmed
      ) ||
      (
        decision === "out_of_scope" &&
        relevant.length === 0 &&
        confirmed
      )
    )
  );

  async function save() {

    if (!valid || !dataset || !question || busy) return;

    if (
      decision !== "draft" &&
      !window.confirm(
        "Save the reviewed ground-truth decision? " +
        "This affects future research evaluation."
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");

    try {

      await api.put("/evaluation/annotation", {
        question_id: question.id,
        dataset_hash: dataset.dataset_hash,
        index_hash: dataset.index_hash,
        relevant_pages: relevant,
        decision,
        notes: notes.trim(),
        review_complete:
          decision === "draft" ? false : confirmed
      });

      const response = await api.get("/evaluation/dataset");

      const next = response.data as Dataset;

      setDataset(next);

      restoreAnnotation(
        next.questions.find(item => item.id === question.id)
      );

      setMessage(
        decision === "answerable"
          ? "Question approved for research benchmarking."
          : decision === "out_of_scope"
            ? "Out-of-scope decision saved."
            : "Draft annotation saved."
      );

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }

  function exportApproved() {

    if (!dataset) return;

    const approved = dataset.questions.filter(item =>
      item.annotation?.decision === "answerable" &&
      item.annotation?.review_complete === true
    );

    const content = {
      dataset_hash: dataset.dataset_hash,
      index_hash: dataset.index_hash,
      questions: approved
    };

    const blob = new Blob(
      [JSON.stringify(content, null, 2)],
      { type: "application/json" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "approved_ground_truth.json";

    document.body.appendChild(link);
    link.click();
    link.remove();

    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (

    <div className="space-y-6">

      <header className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <p className="text-xs font-semibold tracking-widest text-teal-500">
            ADMINISTRATOR RESEARCH WORKSPACE
          </p>

          <h1 className="mt-2 text-3xl font-bold">
            Ground-Truth Annotation
          </h1>

          <p className="mt-2 text-sm opacity-70">
            Review medical evidence and approve
            research evaluation questions.
          </p>

        </div>

        <button
          className={button + " flex items-center gap-2"}
          onClick={() => {
            if (window.confirm(
              "Refresh dataset? Unsaved annotation changes will be discarded."
            )) void refresh();
          }}
          disabled={busy}
        >
          <RefreshCw size={17} />
          Refresh dataset
        </button>

      </header>

      {error && (
        <p role="alert"
          className="rounded-xl bg-red-500/10 p-4 text-sm text-red-500">
          {error}
        </p>
      )}

      {message && (
        <p role="status"
          className="rounded-xl bg-teal-500/10 p-4 text-sm text-teal-500">
          {message}
        </p>
      )}

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">

        {[
          ["Total questions", dataset?.questions.length],
          ["Approved", dataset?.approved_questions],
          ["Pending", dataset?.pending_questions],
          ["Out of scope", dataset?.out_of_scope_questions]
        ].map(([label, value]) => (

          <section key={String(label)} className={panel}>

            <Database className="mb-4 text-teal-500" size={23} />

            <p className="text-sm opacity-70">
              {String(label)}
            </p>

            <p className="mt-3 text-3xl font-bold">
              {value ?? "N/A"}
            </p>

          </section>

        ))}

      </div>

      <section className={panel + " space-y-4"}>

        <h2 className="flex items-center gap-3 text-xl font-semibold">

          <ClipboardCheck className="text-teal-500" />

          Step 1 - Select evaluation question

        </h2>

        <select
          className={field}
          value={questionId}
          disabled={busy}
          onChange={event => selectQuestion(event.target.value)}
        >

          <option value="">Select a question</option>

          {dataset?.questions.map(item => (

            <option
              key={item.id}
              value={item.id}
              className="text-slate-900"
            >
              {item.id} | {item.question}
            </option>

          ))}

        </select>

        {question && (

          <div className="rounded-xl border border-teal-500/30 p-4">

            <p className="font-semibold">{question.question}</p>

            <p className="mt-2 text-sm opacity-70">
              Category: {question.category}
            </p>

            <p className="mt-2 text-sm text-teal-500">
              Saved decision: {
                question.annotation?.decision ?? "unreviewed"
              }
            </p>

          </div>

        )}

      </section>

      <section className={panel + " space-y-4"}>

        <h2 className="flex items-center gap-3 text-xl font-semibold">

          <Search className="text-teal-500" />

          Step 2 - Inspect trusted medical evidence

        </h2>

        <select
          className={field}
          value={documentName}
          disabled={busy || !question}
          onChange={event => {
            setDocumentName(event.target.value);
            setPageNumber("");
            setEvidence(null);
            setInspected(null);
          }}
        >

          <option value="">Select medical document</option>

          {documents.map(name => (

            <option
              key={name}
              value={name}
              className="text-slate-900"
            >
              {name}
            </option>

          ))}

        </select>

        <select
          className={field}
          value={pageNumber}
          disabled={busy || !documentName}
          onChange={event => {
            setPageNumber(event.target.value);
            setEvidence(null);
            setInspected(null);
          }}
        >

          <option value="">Select document page</option>

          {documentPages.map(item => (

            <option
              key={item.page}
              value={item.page}
              className="text-slate-900"
            >
              Page {item.page}
            </option>

          ))}

        </select>

        <button
          className={button}
          disabled={busy || !selectedPage || !question}
          onClick={() => void inspectEvidence()}
        >
          Inspect medical evidence
        </button>

        {evidence?.chunks.map((chunk, index) => (

          <details
            key={index}
            open
            className="rounded-xl border border-slate-500/20 p-4"
          >

            <summary className="cursor-pointer font-medium">
              Evidence passage {index + 1}
            </summary>

            <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed">
              {chunk.text}
            </p>

          </details>

        ))}

        {evidence && inspected && (

          <button
            className={button}
            disabled={
              busy ||
              !evidence.chunks.length ||
              relevant.some(item => samePage(item, inspected))
            }
            onClick={addEvidence}
          >
            Add inspected page to relevant evidence
          </button>

        )}

      </section>

      <section className={panel + " space-y-4"}>

        <h2 className="flex items-center gap-3 text-xl font-semibold">

          <FileText className="text-teal-500" />

          Step 3 - Relevant evidence labels

        </h2>

        <p className="text-sm opacity-70">
          Selected evidence pages: {relevant.length}
        </p>

        {!relevant.length && (
          <p className="text-sm opacity-60">
            No relevant pages selected.
          </p>
        )}

        {relevant.map(item => (

          <div
            key={`${item.source}:${item.page}`}
            className="flex items-center justify-between gap-4 rounded-xl border border-slate-500/20 p-4"
          >

            <div className="min-w-0">

              <p className="break-all text-sm">
                {item.source}
              </p>

              <p className="mt-1 text-xs text-teal-500">
                Page {item.page}
              </p>

            </div>

            <button
              disabled={busy}
              aria-label="Remove evidence label"
              onClick={() => removeEvidence(item)}
              className="text-red-500"
            >
              <Trash2 size={18} />
            </button>

          </div>

        ))}

      </section>

      <section className={panel + " space-y-5"}>

        <h2 className="flex items-center gap-3 text-xl font-semibold">

          <ShieldCheck className="text-teal-500" />

          Step 4 - Review and approve

        </h2>

        <label className="block text-sm">

          Annotation decision

          <select
            className={field + " mt-2"}
            value={decision}
            disabled={busy || !question}
            onChange={event => {
              setDecision(event.target.value as Decision);
              setConfirmed(false);
            }}
          >

            <option value="draft" className="text-slate-900">
              Draft - Review incomplete
            </option>

            <option value="answerable" className="text-slate-900">
              Answerable - Approve for benchmarking
            </option>

            <option value="out_of_scope" className="text-slate-900">
              Out of scope - No relevant evidence
            </option>

          </select>

        </label>

        <label className="block text-sm">

          Annotation reasoning

          <textarea
            className={field + " mt-2 min-h-32"}
            placeholder="Explain why these evidence pages are relevant to the question, or why the question is outside the knowledge base."
            maxLength={2000}
            disabled={busy || !question}
            value={notes}
            onChange={event => {
              setNotes(event.target.value);
              setConfirmed(false);
            }}
          />

          <span className="mt-2 block text-xs opacity-60">
            {notes.length}/2000 characters. Minimum 10.
          </span>

        </label>

        {decision === "answerable" && !relevant.length && (

          <p className="text-sm text-amber-500">
            Approval requires at least one relevant evidence page.
          </p>

        )}

        {decision === "out_of_scope" && relevant.length > 0 && (

          <p className="text-sm text-amber-500">
            Out-of-scope questions cannot contain relevant evidence labels.
          </p>

        )}

        <label className="flex items-start gap-3 text-sm">

          <input
            type="checkbox"
            checked={confirmed}
            disabled={busy || !question || decision === "draft"}
            onChange={event => setConfirmed(event.target.checked)}
          />

          I have reviewed the complete indexed corpus and
          verified the relevance labels against the
          original medical documents.

        </label>

        <button
          className={button + " flex items-center gap-2"}
          disabled={busy || !valid}
          onClick={() => void save()}
        >

          <Save size={18} />

          {busy
            ? "Processing..."
            : decision === "answerable"
              ? "Approve evaluation question"
              : "Save annotation"}

        </button>

      </section>

      <section className={panel + " space-y-4"}>

        <h2 className="text-xl font-semibold">
          Approved ground-truth export
        </h2>

        <p className="text-sm opacity-70">
          Export only reviewed and approved questions,
          including the exact dataset and index versions.
        </p>

        <button
          className={button}
          disabled={busy || !dataset?.approved_questions}
          onClick={exportApproved}
        >
          Export approved ground truth
        </button>

        {dataset && (

          <details className="text-xs opacity-70">

            <summary className="cursor-pointer">
              Dataset and index versions
            </summary>

            <div className="mt-3 space-y-3 break-all">

              <p>Dataset: {dataset.dataset_hash}</p>
              <p>Index: {dataset.index_hash}</p>
              <p>Embedding model: {dataset.embedding_model}</p>

            </div>

          </details>

        )}

      </section>

      <p className="text-xs opacity-60">
        Academic research prototype. Ground-truth approval
        measures evidence relevance; it does not establish
        clinical diagnostic accuracy.
      </p>

    </div>
  );
}

export default function GroundTruthAnnotation() {

  const user = useAuthUser();

  if (
    !user ||
    !user.active ||
    user.role !== "administrator"
  ) {
    return <Navigate to="/" replace />;
  }

  return <AnnotationWorkspace />;
}
