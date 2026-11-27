import { FileText, ChevronDown, ExternalLink } from "lucide-react";
import { useEvidence } from "../../providers/EvidenceProvider";

import type { EvidenceSource } from "../../types/api";

export default function EvidenceCard({
  source
}: {
  source: EvidenceSource;
}) {
  const { openEvidence } = useEvidence();
  const score = source.similarity;

  const barWidth = Number.isFinite(score)
    ? Math.max(0, Math.min(1, score)) * 100
    : 0;

  return (
    <article className="soft-surface p-4">
      <div className="flex items-start gap-3">
        <div className="icon-tile !w-9 !h-9">
          <FileText size={17} />
        </div>

        <div className="min-w-0 flex-1">
          {source.id && (
            <span className="accent-text font-semibold text-xs">
              [{source.id}]
            </span>
          )}

          <p className="text-sm font-medium break-all">
            {source.source}
          </p>

          <p className="muted text-xs mt-1">
            {source.page
              ? `PDF page ${source.page}`
              : "Page unavailable"}
          </p>
        </div>
      </div>

      <div className="flex justify-between text-xs mt-4">
        <span className="muted">Cosine similarity</span>
        <span className="font-semibold">
          {Number.isFinite(score)
            ? score.toFixed(4)
            : "Unavailable"}
        </span>
      </div>

      <div className="h-1.5 rounded-full overflow-hidden
        mt-2"
        style={{ background: "var(--border)" }}>
        <div
          className="h-full rounded-full bg-teal-600"
          style={{ width: `${barWidth}%` }}
        />
      </div>


      <button
        type="button"
        className="button button-secondary mt-4 w-full"
        onClick={() => openEvidence(source)}
      >
        <ExternalLink size={15} />
        Open original PDF page {source.page}
      </button>

      <details className="mt-4">
        <summary className="flex items-center justify-between
          cursor-pointer accent-text text-xs font-semibold">
          Inspect retrieved passage
          <ChevronDown size={15} />
        </summary>

        <p className="text-xs leading-relaxed muted
          whitespace-pre-wrap mt-3 break-words">
          {source.text || "Passage text is unavailable."}
        </p>
      </details>
    </article>
  );
}
