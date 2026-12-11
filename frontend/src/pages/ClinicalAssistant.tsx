import { useAuthUser } from "../security/AuthContext";
import ReportActions from "../components/reports/ReportActions";
import { useState, useEffect, useRef } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient
} from "@tanstack/react-query";

import CitationAnswer from "../components/assistant/CitationAnswer";
import { toast } from "sonner";

import {
  BrainCircuit,
  Send,
  Sparkles,
  Copy,
  Download,
  ThumbsUp,
  ThumbsDown,
  Clock,
  BookOpen,
  Plus,
  ShieldCheck
} from "lucide-react";

import {
  Card,
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeading
} from "../components/ui";

import EvidenceCard from "../components/assistant/EvidenceCard";

import {
  askQuestion,
  getHealth,
  submitFeedback,
  submitDoctorFeedback,
  getErrorMessage
} from "../services/api";

import { downloadFile } from "../lib/export";

import type { Answer } from "../types/api";

const suggestions = [
  "How is hypertension diagnosed in adults?",
  "What complications are associated with hypertension?",
  "What lifestyle interventions are discussed in the guidelines?",
  "How do guidelines recommend monitoring hypertension?"
];

function ClinicalAssistantWorkspace() {

  const copilotUser = useAuthUser();

  const isDoctor =
    copilotUser?.active === true &&
    copilotUser.role === "doctor";

  const isAdmin =
    copilotUser?.active === true &&
    copilotUser.role === "administrator";

  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(5);
  const [privacyConfirmed, setPrivacyConfirmed] =
    useState(false);

  const [answers, setAnswers] = useState<Answer[]>([]);
  const [feedback, setFeedback] =
    useState<Record<number, string>>({});

  const [feedbackPending, setFeedbackPending] =
    useState<number | null>(null);

  const queryClient = useQueryClient();

  const health = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
    retry: false,
    refetchInterval: 15000
  });

  const mutation = useMutation({
    mutationFn: () => askQuestion(question.trim(), topK),

    onSuccess: result => {
      setAnswers(previous => [...previous, result]);
      setQuestion("");
      setPrivacyConfirmed(false);
      setEvidenceSearch("");

      queryClient.invalidateQueries({
        queryKey: ["stats"]
      });

      queryClient.invalidateQueries({
        queryKey: ["history"]
      });

      queryClient.invalidateQueries({
        queryKey: ["doctor-history", copilotUser?.id]
      });
    },

    onError: error => {
      toast.error(getErrorMessage(error));
    }
  });


  const latest = answers.at(-1);

  const endRef = useRef<HTMLDivElement>(null);

  const [evidenceSearch, setEvidenceSearch] =
    useState("");

  const filteredEvidence = (latest?.sources || [])
    .filter(source => {

      const text = [
        source.id,
        source.source,
        source.text,
        source.page
      ].join(" ").toLowerCase();

      return text.includes(
        evidenceSearch.toLowerCase()
      );
    });

  useEffect(() => {

    if (!latest && !mutation.isPending) return;

    const reduceMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    endRef.current?.scrollIntoView({
      behavior: reduceMotion ? "instant" : "smooth",
      block: "nearest"
    });

  }, [latest?.query_id, mutation.isPending]);


  const ready =
    !health.isError &&
    health.data?.index_ready === true;

  async function copyAnswer(answer: string) {
    try {
      await navigator.clipboard.writeText(answer);
      toast.success("Answer copied");
    } catch {
      toast.error("Clipboard access is unavailable");
    }
  }

  function exportAnswer(item: Answer) {
    const content = [
      "CLINICAL AI - RESEARCH EVIDENCE SUMMARY",
      `Exported: ${new Date().toISOString()}`,
      "",
      "QUESTION",
      item.question,
      "",
      "ANSWER",
      item.answer,
      "",
      "RETRIEVED EVIDENCE",
      ...item.sources.map(source =>
        [
          source.id ? `[${source.id}]` : "",
          source.source,
          `PDF page: ${source.page}`,
          `Similarity: ${source.similarity}`,
          source.text,
          ""
        ].join("\n")
      ),
      "",
      "Academic research prototype. Not clinically validated."
    ].join("\n");

    downloadFile(
      `clinical-evidence-${item.query_id}.txt`,
      content
    );

    toast.success("Evidence summary exported");
  }

  async function rateAnswer(
    item: Answer,
    value: "helpful" | "not_helpful"
  ) {
    if (feedbackPending !== null) return;

    setFeedbackPending(item.query_id);

    try {
      if (isDoctor) {

        await submitDoctorFeedback(
          item.query_id,
          value
        );

      } else if (isAdmin) {

        await submitFeedback(
          item.query_id,
          value
        );

      } else {

        throw new Error("Access denied");

      }

      setFeedback(previous => ({
        ...previous,
        [item.query_id]: value
      }));

      queryClient.invalidateQueries({
        queryKey: ["stats"]
      });

      queryClient.invalidateQueries({
        queryKey: ["history"]
      });

      queryClient.invalidateQueries({
        queryKey: ["doctor-history", copilotUser?.id]
      });

      toast.success("Feedback saved");
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setFeedbackPending(null);
    }
  }

  function submit() {
    if (
      question.trim().length < 3 ||
      !privacyConfirmed ||
      !ready ||
      mutation.isPending
    ) return;

    mutation.mutate();
  }

  return (
    <div>
      <PageHeading
        title="Clinical Copilot"
        description="Research medical guidelines using traceable AI-assisted evidence."
        action={
          <Button
            variant="secondary"
            disabled={mutation.isPending}
            onClick={() => {
              setAnswers([]);
              setQuestion("");
              setPrivacyConfirmed(false);
              mutation.reset();
            }}
          >
            <Plus size={17} />
            New research
          </Button>
        }
      />

      <div className="grid grid-cols-1
        xl:grid-cols-[minmax(0,1.8fr)_minmax(300px,1fr)]
        gap-5">

        <Card className="min-h-[650px] flex flex-col">

          <div className="flex items-center gap-3
            border-b divider pb-5">
            <div className="icon-tile">
              <BrainCircuit size={23} />
            </div>
            <div>
              <h2 className="font-bold">
                Evidence research assistant
              </h2>
              <p className="muted text-xs mt-1">
                Each question is evaluated independently
              </p>
            </div>
          </div>

          {!ready && (
            <div className="safety-notice mt-4">
              {health.isPending
                ? "Checking backend connection..."
                : "Backend or medical index unavailable."}
            </div>
          )}

          <div className="flex-1 py-5 space-y-6">

            {!answers.length && !mutation.isPending && (
              <div className="text-center py-7">
                <div className="empty-icon">
                  <Sparkles size={27} />
                </div>

                <h2 className="text-2xl font-bold tracking-tight">
                  What would you like to research?
                </h2>

                <p className="muted text-sm mt-3">
                  Ask a question about the indexed medical guidelines.
                </p>

                <div className="grid md:grid-cols-2 gap-3 mt-6">
                  {suggestions.map(item => (
                    <button
                      key={item}
                      onClick={() => setQuestion(item)}
                      className="soft-surface text-left
                        p-4 text-sm hover:opacity-80"
                    >
                      <Sparkles size={16}
                        className="accent-text mb-3" />
                      {item}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {answers.map(item => (
              <div
                key={item.query_id}
                className="space-y-4"
              >
                <div
                  className="ml-8 rounded-2xl p-4 text-sm"
                  style={{
                    background: "var(--primary-soft)",
                    color: "var(--primary-text)"
                  }}
                >
                  <p className="text-[10px] font-semibold
                    tracking-widest mb-2">
                    RESEARCH QUESTION
                  </p>
                  {item.question}
                </div>

                <div className="flex gap-3">
                  <div className="icon-tile !w-9 !h-9">
                    <BrainCircuit size={18} />
                  </div>

                  <div className="min-w-0 flex-1">
                    <p className="font-bold text-sm">
                      Clinical AI
                    </p>

                    <p className="muted text-xs mt-1">
                      {item.status.replaceAll("_", " ")}
                    </p>

                    <div className="markdown mt-4">
                      <CitationAnswer
                        answer={item.answer}
                        sources={item.sources}
                      />
{isAdmin && (
          <ReportActions queryId={item.query_id} />
        )}
                    </div>

                    <p className="muted text-xs mt-4">
                      {item.disclaimer ||
                        "Research output requires clinical verification."}
                    </p>

                    <div className="flex flex-wrap gap-3 mt-4
                      muted text-xs">
                      <span className="flex items-center gap-1">
                        <Clock size={14} />
                        {item.latency.toFixed(2)}s
                      </span>

                      <span>
                        {item.sources.length} evidence passages
                      </span>

                      <span>{item.model}</span>
                    </div>

                    <div className="flex flex-wrap gap-2 mt-4">
                      <Button
                        variant="secondary"
                        onClick={() => copyAnswer(item.answer)}
                      >
                        <Copy size={14} />
                        Copy
                      </Button>

                      <Button
                        variant="secondary"
                        onClick={() => exportAnswer(item)}
                      >
                        <Download size={14} />
                        Export
                      </Button>

                      <Button
                        variant="secondary"
                        disabled={
                          !!feedback[item.query_id] ||
                          feedbackPending !== null
                        }
                        onClick={() => rateAnswer(item, "helpful")}
                        aria-label="Mark answer helpful"
                      >
                        <ThumbsUp size={14} />
                      </Button>

                      <Button
                        variant="secondary"
                        disabled={
                          !!feedback[item.query_id] ||
                          feedbackPending !== null
                        }
                        onClick={() =>
                          rateAnswer(item, "not_helpful")
                        }
                        aria-label="Mark answer not helpful"
                      >
                        <ThumbsDown size={14} />
                      </Button>
                    </div>

                    {feedback[item.query_id] && (
                      <p className="accent-text text-xs mt-3">
                        Feedback recorded.
                      </p>
                    )}

                    <details className="mt-4">
                      <summary className="text-xs
                        accent-text cursor-pointer font-medium">
                        Evidence for this answer ({item.sources.length})
                      </summary>
                      <div className="space-y-3 mt-3">
                        {item.sources.map((source, index) => (
                          <EvidenceCard
                            key={`${item.query_id}-${index}`}
                            source={source}
                          />
                        ))}
                        {!item.sources.length && (
                          <p className="muted text-xs">
                            No evidence returned for this response.
                          </p>
                        )}
                      </div>
                    </details>
                  </div>
                </div>
              </div>
            ))}

            {mutation.isPending && (
              <LoadingState
                message="Retrieving relevant evidence and generating your answer..."
              />
            )}

            {mutation.isError && (
              <ErrorState
                message={getErrorMessage(mutation.error)}
              />
            )}
            <div ref={endRef} />

          </div>

          <form
            className="clinical-composer border-t divider pt-5"
            onSubmit={event => {
              event.preventDefault();
              submit();
            }}
          >
            <label htmlFor="clinical-question"
              className="text-xs font-semibold">
              Clinical research question
            </label>

            <textarea
              id="clinical-question"
              rows={4}
              className="field mt-2 resize-y"
              placeholder="Ask a question about medical guidelines..."
              maxLength={2000}
              value={question}
              disabled={mutation.isPending}
              onChange={event =>
                setQuestion(event.target.value)
              }
              onKeyDown={event => {
                if (
                  event.key === "Enter" &&
                  (event.ctrlKey || event.metaKey)
                ) {
                  event.preventDefault();
                  submit();
                }
              }}
            />

            <div className="flex justify-between
              text-[11px] muted mt-2">
              <span>Ctrl + Enter to submit</span>
              <span>{question.length}/2000</span>
            </div>

            <label className="flex items-start gap-2
              text-xs muted mt-4 leading-relaxed">
              <input
                type="checkbox"
                className="accent-teal-600 mt-1"
                checked={privacyConfirmed}
                onChange={event =>
                  setPrivacyConfirmed(event.target.checked)
                }
              />

              I confirm this question contains only synthetic
              or properly de-identified information.
            </label>

            <div className="flex flex-wrap justify-between
              items-center gap-3 mt-5">

              <label className="flex items-center gap-2 text-xs">
                Retrieval top-k

                <select
                  className="field !w-auto !py-2"
                  value={topK}
                  disabled={mutation.isPending}
                  onChange={event =>
                    setTopK(Number(event.target.value))
                  }
                >
                  {[3, 5, 7, 10].map(value => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>

              <Button
                type="submit"
                disabled={
                  mutation.isPending ||
                  !privacyConfirmed ||
                  !ready ||
                  question.trim().length < 3
                }
              >
                <Send size={16} />
                {mutation.isPending
                  ? "Processing..."
                  : "Generate response"}
              </Button>
            </div>
          </form>
        </Card>

        <div className="space-y-5">
          <Card>
            <div className="flex items-center gap-3">
              <div className="icon-tile">
                <BookOpen size={21} />
              </div>
              <div>
                <h2 className="font-bold">
                  Evidence inspector
                </h2>
                <p className="muted text-xs mt-1">
                  Sources for the latest response
                </p>
              </div>
            </div>

            <input
              className="field mt-5 text-sm"
              aria-label="Search current evidence"
              placeholder="Search source or page..."
              value={evidenceSearch}
              onChange={event =>
                setEvidenceSearch(event.target.value)
              }
            />

            <p className="muted text-xs mt-3">
              Showing {filteredEvidence.length} of
              {" "}{latest?.sources.length || 0} passages
            </p>

            <div className="mt-5 space-y-4">
              {filteredEvidence.map((source, index) => (
                <EvidenceCard
                  key={`${latest?.query_id}-${source.chunk_id ?? index}-${index}`}
                  source={source}
                />
              ))}

              {latest?.sources.length &&
               filteredEvidence.length === 0 ? (
                <EmptyState
                  title="No matching passages"
                  description="Change or clear the evidence search."
                />
              ) : null}

              {!latest?.sources.length && (
                <EmptyState
                  title="No retrieved evidence"
                  description="Available source passages will appear after a research question."
                />
              )}
            </div>

            <p className="muted text-xs leading-relaxed mt-5">
              Cosine similarity measures textual relevance.
              It is not a clinical confidence score or proof
              that an answer is correct.
            </p>
          </Card>

          <div className="safety-notice">
            <ShieldCheck size={21} className="mb-2" />
            <p className="font-semibold mb-2">
              Research safety
            </p>
            <p>
              Do not submit patient names, contact details,
              medical record numbers or confidential records.
              This system does not replace professional
              medical judgment.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}


export default function ClinicalAssistant() {

  const user = useAuthUser();

  if (
    user?.active !== true ||
    (
      user.role !== "doctor" &&
      user.role !== "administrator"
    )
  ) {

    return <ErrorState message="Access denied" />;

  }

  return <ClinicalAssistantWorkspace
    key={`${user.role}:${user.id}`}
  />;

}
