import { useQuery } from "@tanstack/react-query";

import {
  Server,
  Database,
  ShieldCheck,
  RefreshCw
} from "lucide-react";

import {
  Card,
  Button,
  PageHeading,
  LoadingState,
  ErrorState
} from "../components/ui";

import {
  getHealth,
  getErrorMessage
} from "../services/api";

export default function SystemInformation() {
  const query = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
    refetchInterval: 15000,
    retry: false
  });

  const stack = [
    ["Frontend", "React + TypeScript"],
    ["Styling", "Tailwind CSS"],
    ["Backend", "FastAPI"],
    ["Architecture", "Retrieval-Augmented Generation"],
    ["LLM provider", "Groq"],
    ["Embeddings", "Sentence Transformers"],
    ["Vector index", "NumPy"],
    ["Persistence", "SQLite"]
  ];

  return (
    <div>
      <PageHeading
        title="System information"
        description="Application architecture and backend availability."
        action={
          <Button
            variant="secondary"
            onClick={() => query.refetch()}
          >
            <RefreshCw size={16} />
            Check connection
          </Button>
        }
      />

      {query.isPending && <LoadingState />}

      {query.isError && (
        <ErrorState
          message={getErrorMessage(query.error)}
          retry={() => query.refetch()}
        />
      )}

      <div className="grid lg:grid-cols-2 gap-5">
        <Card>
          <div className="flex items-center gap-3 mb-5">
            <div className="icon-tile">
              <Server size={22} />
            </div>
            <h2 className="font-bold">
              Backend connectivity
            </h2>
          </div>

          <p className="text-sm">
            API: {
              import.meta.env.VITE_API_BASE_URL ||
              "http://127.0.0.1:8000"
            }
          </p>

          <div className="soft-surface p-4 mt-5">
            <p className="muted text-xs">Backend status</p>
            <p className="font-semibold mt-2">
              {query.isError
                ? "Unavailable"
                : query.data?.status || "Checking"}
            </p>
          </div>

          <div className="soft-surface p-4 mt-3">
            <p className="muted text-xs">Vector index files</p>

            <p className="font-semibold mt-2">
              {query.isError
                ? "Unavailable"
                : query.data?.index_ready
                  ? "Present"
                  : "Not verified"}
            </p>
          </div>

          {!query.isError &&
            Object.entries(query.data?.index_files || {})
              .map(([filename, available]) => (
                <div key={filename}
                  className="flex justify-between gap-3
                    text-sm mt-4">
                  <span className="break-all">{filename}</span>
                  <span className="muted">
                    {available ? "Present" : "Missing"}
                  </span>
                </div>
              ))
          }
        </Card>

        <Card>
          <div className="flex items-center gap-3 mb-5">
            <div className="icon-tile">
              <Database size={22} />
            </div>
            <h2 className="font-bold">
              Technology architecture
            </h2>
          </div>

          {stack.map(([name, value]) => (
            <div key={name} className="flex flex-wrap
              justify-between gap-2 py-3 border-b divider
              text-sm">
              <span className="muted">{name}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </Card>
      </div>

      <div className="safety-notice mt-5 flex gap-3">
        <ShieldCheck className="shrink-0" size={22} />
        <div>
          <p className="font-semibold">Deployment limitations</p>
          <p>
            Local academic development environment.
            Authentication and clinical validation have not
            been established. Do not expose this application
            publicly or process identifiable patient records.
          </p>
        </div>
      </div>
    </div>
  );
}
