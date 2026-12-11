
import { useState } from "react";

import { useQuery } from "@tanstack/react-query";

import {
  FileText,
  Database,
  Layers,
  Search,
  RefreshCw,
  ShieldCheck
} from "lucide-react";

import {
  Card,
  Button,
  PageHeading,
  LoadingState,
  ErrorState,
  EmptyState
} from "../components/ui";

import {
  getDocuments,
  getErrorMessage
} from "../services/api";

import {
  useAuthUser
} from "../security/AuthContext";


export default function DoctorKnowledgeBase() {

  const user = useAuthUser();

  const authorized =
    user?.active === true &&
    user.role === "doctor";

  const [search, setSearch] = useState("");

  const query = useQuery({

    queryKey: [
      "doctor-documents",
      user?.id
    ],

    queryFn: getDocuments,

    enabled: authorized,

    retry: false,

    gcTime: 0

  });

  if (!authorized) {

    return <ErrorState message="Access denied" />;

  }

  const documents = query.isError
    ? []
    : query.data || [];

  const available =
    query.isSuccess && !query.isError;

  const filtered = documents.filter(item =>
    item.source.toLowerCase()
      .includes(search.toLowerCase())
  );

  const metrics = [

    {
      label: "Medical documents",
      value: documents.length,
      icon: FileText
    },

    {
      label: "Indexed pages",
      value: documents.reduce(
        (total, item) =>
          total + item.indexed_pages,
        0
      ),
      icon: Layers
    },

    {
      label: "Evidence chunks",
      value: documents.reduce(
        (total, item) =>
          total + item.chunks,
        0
      ),
      icon: Database
    }

  ];

  return (

    <div className="space-y-6">

      <PageHeading
        title="Medical Knowledge Base"
        description="Explore indexed medical documents in read-only mode."
        action={

          <Button
            variant="secondary"
            disabled={query.isFetching}
            onClick={() => query.refetch()}
          >

            <RefreshCw size={16} />

            Refresh

          </Button>

        }
      />

      <div className="safety-notice
        flex items-start gap-3">

        <ShieldCheck size={22} />

        <div>

          <p className="font-semibold">

            Read-only clinical workspace

          </p>

          <p className="mt-2">

            Uploading, deleting and reindexing
            documents are restricted to administrators.

          </p>

        </div>

      </div>

      <div className="grid md:grid-cols-3 gap-4">

        {metrics.map(item => (

          <Card key={item.label}>

            <div className="icon-tile">

              <item.icon size={22} />

            </div>

            <p className="muted text-sm mt-3">

              {item.label}

            </p>

            <p className="text-3xl font-bold mt-2">

              {available ? item.value : "--"}

            </p>

          </Card>

        ))}

      </div>

      <Card>

        <h2 className="font-bold text-lg">

          Indexed Document Library

        </h2>

        <div className="flex items-center
          gap-3 mt-5">

          <Search size={18} />

          <input
            className="field"
            value={search}
            aria-label="Search medical documents"
            placeholder="Search medical documents..."
            onChange={event =>
              setSearch(event.target.value)
            }
          />

        </div>

        {query.isPending && <LoadingState />}

        {query.isError && (

          <ErrorState
            message={getErrorMessage(query.error)}
            retry={() => query.refetch()}
          />

        )}

        {available && (

          <div className="space-y-3 mt-5">

            <p className="muted text-xs">

              {filtered.length} matching documents

            </p>

            {filtered.map(item => (

              <div
                key={item.source}
                className="soft-surface p-4"
              >

                <div className="flex gap-3">

                  <div className="icon-tile">

                    <FileText size={20} />

                  </div>

                  <div className="flex-1 min-w-0">

                    <p className="font-semibold
                      text-sm break-all">

                      {item.source}

                    </p>

                    <div className="flex flex-wrap
                      gap-4 muted text-xs mt-3">

                      <span>

                        {item.indexed_pages} indexed pages

                      </span>

                      <span>

                        {item.chunks} evidence chunks

                      </span>

                      <span>

                        {item.status.replaceAll("_", " ")}

                      </span>

                    </div>

                  </div>

                </div>

              </div>

            ))}

            {!filtered.length && (

              <EmptyState
                title="No matching documents"
                description="Try another document name."
              />

            )}

          </div>

        )}

      </Card>

      <p className="muted text-xs">

        Indexed documents are not automatically
        clinically validated.

        Review retrieved passages through
        Clinical Copilot and Evidence Explorer.

      </p>

    </div>

  );

}
