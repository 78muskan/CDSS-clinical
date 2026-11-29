import ReportActions from "../components/reports/ReportActions";
import { useState } from "react";

import {
  useQuery,
  useQueryClient
} from "@tanstack/react-query";

import CitationAnswer from "../components/assistant/CitationAnswer";
import { toast } from "sonner";

import {
  Search,
  Trash2,
  Download,
  History as HistoryIcon
} from "lucide-react";

import * as Dialog from "@radix-ui/react-dialog";

import {
  Card,
  Button,
  PageHeading,
  EmptyState,
  ErrorState,
  LoadingState
} from "../components/ui";

import {
  getHistory,
  deleteHistoryItem,
  clearHistory,
  getErrorMessage
} from "../services/api";

import EvidenceCard from "../components/assistant/EvidenceCard";

import {
  downloadFile,
  csvCell
} from "../lib/export";

export default function QueryHistory() {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");

  const [deletion, setDeletion] =
    useState<number | "all" | null>(null);

  const [busy, setBusy] = useState(false);

  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["history", search],
    queryFn: () => getHistory(search)
  });

  const records = (query.data || []).filter(item =>
    filter === "all" || item.status === filter
  );

  async function confirmDeletion() {
    if (deletion === null || busy) return;

    setBusy(true);

    try {
      if (deletion === "all") {
        await clearHistory();
      } else {
        await deleteHistoryItem(deletion);
      }

      await queryClient.invalidateQueries({
        queryKey: ["history"]
      });

      await queryClient.invalidateQueries({
        queryKey: ["stats"]
      });

      toast.success("History updated");
      setDeletion(null);

    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  function exportCSV() {
    const header = [
      "id",
      "question",
      "answer",
      "status",
      "model",
      "latency_seconds",
      "created_at",
      "feedback",
      "sources",
      "disclaimer"
    ];

    const rows = records.map(item => [
      item.id,
      item.question,
      item.answer,
      item.status,
      item.model,
      item.latency,
      item.created_at,
      item.feedback,
      JSON.stringify(item.sources),
      "Academic prototype - not clinically validated"
    ]);

    const csv = [header, ...rows]
      .map(row => row.map(csvCell).join(","))
      .join("\r\n");

    downloadFile(
      "clinical-query-history.csv",
      "\uFEFF" + csv,
      "text/csv;charset=utf-8"
    );

    toast.success("Displayed history exported");
  }

  return (
    <div>
      <PageHeading
        title="Query history"
        description="Search, inspect and manage stored research responses."
        action={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="secondary"
              disabled={!records.length}
              onClick={exportCSV}
            >
              <Download size={16} />
              Export CSV
            </Button>

            <Button
              variant="danger"
              onClick={() => setDeletion("all")}
            >
              <Trash2 size={16} />
              Clear history
            </Button>
          </div>
        }
      />

      <Card className="mb-5">
        <div className="flex flex-wrap items-center gap-3">
          <Search size={18} className="muted" />

          <input
            className="field flex-1 min-w-[180px]"
            value={search}
            aria-label="Search query history"
            placeholder="Search questions and answers..."
            onChange={event => setSearch(event.target.value)}
          />

          <select
            className="field !w-auto"
            aria-label="Filter query status"
            value={filter}
            onChange={event => setFilter(event.target.value)}
          >
            <option value="all">All statuses</option>
            <option value="generated">Generated</option>
            <option value="insufficient_evidence">
              Insufficient evidence
            </option>
          </select>
        </div>
      </Card>

      {query.isPending && <LoadingState />}

      {query.isError && (
        <ErrorState
          message={getErrorMessage(query.error)}
          retry={() => query.refetch()}
        />
      )}

      {!query.isError && (
        <div className="space-y-4">
          {records.map(item => (
            <Card key={item.id}>
              <div className="flex items-start gap-3">
                <div className="icon-tile">
                  <HistoryIcon size={20} />
                </div>

                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-sm">
                    {item.question}
                  </h3>

                  <div className="flex flex-wrap gap-3
                    muted text-xs mt-3">
                    <span>
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                    <span>
                      {item.status.replaceAll("_", " ")}
                    </span>
                    <span>
                      {item.latency != null
                        ? `${item.latency.toFixed(2)}s`
                        : "Timing unavailable"}
                    </span>
                  </div>
                </div>

                <button
                  className="p-2 text-rose-500"
                  onClick={() => setDeletion(item.id)}
                  aria-label={`Delete query ${item.id}`}
                >
                  <Trash2 size={17} />
                </button>
              </div>

              <details className="border-t divider
                mt-5 pt-4">
                <summary className="cursor-pointer
                  accent-text text-sm font-medium">
                  View answer and evidence
                </summary>

                <div className="markdown mt-5">
                  <CitationAnswer
                    answer={item.answer}
                    sources={item.sources}
                  />
<ReportActions queryId={item.id} />
                </div>

                <div className="space-y-3 mt-4">
                  {item.sources.map((source, index) => (
                    <EvidenceCard
                      key={`${item.id}-${index}`}
                      source={source}
                    />
                  ))}
                </div>
              </details>
            </Card>
          ))}

          {!query.isPending && !records.length && (
            <Card>
              <EmptyState
                title="No matching research history"
                description="Saved research questions will appear here."
              />
            </Card>
          )}

          <p className="muted text-xs">
            Showing {records.length} records
            from up to 200 matching queries.
            CSV export includes the displayed records.
          </p>
        </div>
      )}

      <Dialog.Root
        open={deletion !== null}
        onOpenChange={open => {
          if (!open && !busy) setDeletion(null);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="command-overlay" />

          <Dialog.Content className="command-content !p-6">
            <Dialog.Title className="font-bold text-xl">
              {deletion === "all"
                ? "Clear all query history?"
                : "Delete this research query?"}
            </Dialog.Title>

            <Dialog.Description className="muted
              text-sm mt-3 leading-relaxed">
              {deletion === "all"
                ? "All saved query records will be deleted, including records outside the current search."
                : "This removes the stored question, answer and associated evidence."}

              {" "}Export any required records before continuing.
              This does not delete your medical PDFs or vector index.
            </Dialog.Description>

            <div className="flex justify-end gap-3 mt-6">
              <Button
                variant="secondary"
                disabled={busy}
                onClick={() => setDeletion(null)}
              >
                Cancel
              </Button>

              <Button
                variant="danger"
                disabled={busy}
                onClick={confirmDeletion}
              >
                {busy ? "Deleting..." : "Confirm deletion"}
              </Button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
