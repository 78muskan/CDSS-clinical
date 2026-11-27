import ReactMarkdown from "react-markdown";

import { toast } from "sonner";

import {

  BrainCircuit,
  FileText,
  Clock,
  BookOpen,
  Download,
  Copy,
  ShieldCheck

} from "lucide-react";

import {

  Card,
  Button,
  EmptyState

} from "../ui";

import EvidenceCard from "../assistant/EvidenceCard";

import {

  downloadFile

} from "../../lib/export";

import type {

  CaseResearchResult as Result

} from "../../services/clinicalCases";


export default function CaseResearchResult({

  result

}: {

  result: Result;

}) {

  const answer = result.response;

  async function copySummary() {

    try {

      await navigator.clipboard.writeText(
        answer.answer
      );

      toast.success("Research summary copied");

    } catch {

      toast.error("Clipboard access unavailable");

    }

  }


  function exportSummary() {

    const content = [

      "CLINICAL AI - SYNTHETIC CASE RESEARCH",

      `Submitted: ${result.submittedAt}`,

      "",

      "SYNTHETIC CASE INFORMATION",

      JSON.stringify(
        result.submittedCase,
        null,
        2
      ),

      "",

      "MISSING INFORMATION WARNINGS",

      ...result.warnings,

      "",

      "RESEARCH SUMMARY",

      answer.answer,

      "",

      `Status: ${answer.status}`,
      `Model: ${answer.model}`,
      `Latency: ${answer.latency} seconds`,

      "",

      "RETRIEVED EVIDENCE",

      ...answer.sources.map(source => [

        `Source ID: ${source.id || "Unavailable"}`,
        `Document: ${source.source}`,
        `PDF page: ${source.page}`,
        `Cosine similarity: ${source.similarity}`,
        source.text,
        ""

      ].join("\n")),

      "",

      "Academic research prototype. Not clinically validated.",

      "Not a diagnosis, prescription or treatment recommendation."

    ].join("\n");

    downloadFile(

      `synthetic-case-research-${Date.now()}.txt`,

      content

    );

  }

  return (

    <div className="space-y-5">

      <Card>

        <div className="flex flex-wrap
          justify-between items-start gap-3">

          <div className="flex items-center gap-3">

            <div className="icon-tile">
              <BrainCircuit size={23} />
            </div>

            <div>

              <h2 className="font-bold">
                Clinical research summary
              </h2>

              <p className="muted text-xs mt-1">
                Generated using the existing RAG pipeline
              </p>

            </div>

          </div>

          <span className="accent-text text-xs font-medium">
            {answer.status.replaceAll("_", " ")}
          </span>

        </div>

        <div className="soft-surface p-4 mt-5">

          <p className="muted text-xs mb-2">
            Submitted research question
          </p>

          <p className="text-sm font-semibold">
            {result.submittedCase.researchQuestion}
          </p>

        </div>

        {answer.status === "insufficient_evidence" && (

          <div className="safety-notice mt-5">

            The current knowledge base does not provide
            sufficient evidence for a reliable response
            to this research request.

          </div>

        )}

        <div className="markdown mt-5">

          <ReactMarkdown

            components={{

              a: ({ children }) => <span>{children}</span>,

              img: () => (
                <span>[External image omitted]</span>
              )

            }}

          >

            {answer.answer}

          </ReactMarkdown>

        </div>

        {result.warnings.length > 0 && (

          <div className="safety-notice mt-5">

            <p className="font-semibold mb-3">
              Missing information at submission
            </p>

            <ul className="list-disc pl-4 space-y-2">

              {result.warnings.map(warning => (

                <li key={warning}>
                  {warning}
                </li>

              ))}

            </ul>

          </div>

        )}

        <div className="flex flex-wrap gap-4
          muted text-xs mt-5 border-t divider pt-4">

          <span className="flex items-center gap-2">

            <Clock size={15} />

            {Number.isFinite(answer.latency)

              ? `${answer.latency.toFixed(2)}s`

              : "Timing unavailable"}

          </span>

          <span className="flex items-center gap-2">

            <BookOpen size={15} />

            {answer.sources.length} retrieved passages

          </span>

          <span>
            {answer.model}
          </span>

        </div>

        <div className="flex flex-wrap gap-3 mt-5">

          <Button
            variant="secondary"
            onClick={copySummary}
          >

            <Copy size={15} />
            Copy summary

          </Button>

          <Button
            variant="secondary"
            onClick={exportSummary}
          >

            <Download size={15} />
            Export research

          </Button>

        </div>

        <div className="safety-notice mt-5
          flex items-start gap-3">

          <ShieldCheck
            size={20}
            className="shrink-0"
          />

          <p>

            {answer.disclaimer ||
              "Academic research output requiring verification against original medical guidelines."}

            {" "}Do not use this summary for patient-specific
            diagnosis, medication selection or treatment.

          </p>

        </div>

      </Card>

      <Card>

        <div className="flex items-center gap-3 mb-5">

          <div className="icon-tile">
            <FileText size={22} />
          </div>

          <div>

            <h2 className="font-bold">
              Retrieved medical evidence
            </h2>

            <p className="muted text-xs mt-1">
              Actual sources returned by the backend
            </p>

          </div>

        </div>

        <div className="grid lg:grid-cols-2 gap-4">

          {answer.sources.map((source, index) => (

            <EvidenceCard

              key={`${source.id || "source"}-${index}`}

              source={source}

            />

          ))}

        </div>

        {!answer.sources.length && (

          <EmptyState

            title="No evidence returned"

            description="Review the research question and knowledge base coverage."

          />

        )}

        <p className="muted text-xs mt-5">

          Similarity measures textual relevance.
          It is not proof that a clinical claim is correct.

        </p>

      </Card>

    </div>

  );

}
