import {
  CheckCircle2,
  Circle,
  LoaderCircle,
  AlertCircle,
  Workflow
} from "lucide-react";

import { Card } from "../ui";

import type { IndexJob } from "../../services/documents";


const stages = [
  {
    id: "queued",
    label: "Request accepted"
  },
  {
    id: "preparing",
    label: "Preparing documents"
  },
  {
    id: "ingestion",
    label: "PDF text extraction"
  },
  {
    id: "chunking",
    label: "Page-aware chunking"
  },
  {
    id: "embedding",
    label: "Vector embeddings"
  },
  {
    id: "validation",
    label: "Index validation"
  },
  {
    id: "publishing",
    label: "Publishing index"
  },
  {
    id: "completed",
    label: "Knowledge base ready"
  }
];


export default function IndexingProgress({
  job
}: {
  job?: IndexJob
}) {

  const current = stages.findIndex(
    item => item.id === job?.stage
  );

  return (
    <Card>

      <div className="flex items-center gap-3 mb-5">

        <div className="icon-tile">
          <Workflow size={22} />
        </div>

        <div>

          <h2 className="font-bold">
            Indexing pipeline
          </h2>

          <p className="muted text-xs mt-1">
            Actual backend processing stages
          </p>

        </div>

      </div>

      {!job || job.state === "idle" ? (

        <div className="soft-surface p-5 text-sm muted">

          No active indexing operation.
          Upload a PDF or rebuild the knowledge index.

        </div>

      ) : (

        <>

          <div
            role="status"
            aria-live="polite"
            className="soft-surface p-4 mb-5"
          >

            <p className="text-sm font-semibold">

              {job.state === "running"
                ? "Indexing in progress"
                : job.state === "succeeded"
                  ? "Indexing completed"
                  : "Indexing failed"}

            </p>

            <p className="muted text-xs mt-2">
              {job.message}
            </p>

          </div>

          <div className="space-y-4">

            {stages.map((stage, index) => {

              const completed =
                job.state === "succeeded" ||
                index < current;

              const active =
                index === current &&
                job.state === "running";

              const failed =
                index === current &&
                job.state === "failed";

              return (

                <div
                  key={stage.id}
                  className="flex items-center gap-3 text-sm"
                >

                  {completed ? (

                    <CheckCircle2
                      size={19}
                      className="accent-text shrink-0"
                    />

                  ) : active ? (

                    <LoaderCircle
                      size={19}
                      className="animate-spin accent-text shrink-0"
                    />

                  ) : failed ? (

                    <AlertCircle
                      size={19}
                      className="text-rose-500 shrink-0"
                    />

                  ) : (

                    <Circle
                      size={19}
                      className="muted shrink-0"
                    />

                  )}

                  <span className={
                    completed || active
                      ? "font-medium"
                      : "muted"
                  }>
                    {stage.label}
                  </span>

                </div>

              );
            })}

          </div>

          <p className="muted text-xs mt-5">

            Last update: {
              new Date(job.updated_at).toLocaleString()
            }

          </p>

        </>
      )}

      <div className="border-t divider mt-5 pt-4
        muted text-xs leading-relaxed">

        The existing knowledge index remains available
        during preparation. Publishing waits for active
        API requests to finish.

      </div>

    </Card>
  );
}
