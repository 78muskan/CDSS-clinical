import { useAuthUser } from "../security/AuthContext";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";

import EvidenceCard from "../components/assistant/EvidenceCard";

import {
  Card,
  PageHeading,
  EmptyState,
  LoadingState,
  ErrorState
} from "../components/ui";

import {
  getHistory,
  getDoctorHistory,
  getErrorMessage
} from "../services/api";

export default function EvidenceExplorer() {

  const user = useAuthUser();

  const isDoctor = user?.role === "doctor";

  const canRead =
    user?.active === true &&
    (
      user.role === "doctor" ||
      user.role === "administrator"
    );

  const [search, setSearch] = useState("");
  const [minimum, setMinimum] = useState(-1);

  const query = useQuery({
    queryKey: [
      isDoctor ? "doctor-history" : "history",
      user?.id,
      user?.role,
      "evidence"
    ],
    enabled: canRead,
    queryFn: () => {
      if (!canRead) {
        throw new Error("Access denied");
      }

      return isDoctor
        ? getDoctorHistory()
        : getHistory();
    },
    staleTime: 0,
    gcTime: 0
  });

  const passages = (query.data || []).flatMap(item =>
    item.sources.map((source, index) => ({
      source,
      question: item.question,
      queryId: item.id,
      key: `${item.id}-${index}`
    }))
  );

  const filtered = passages.filter(item => {
    const searchable = [
      item.source.source,
      item.source.text,
      item.question
    ].join(" ").toLowerCase();

    return (
      searchable.includes(search.toLowerCase()) &&
      item.source.similarity >= minimum
    );
  });

  if (!canRead) {
    return <ErrorState message="Access denied" />;
  }

  return (
    <div>
      <PageHeading
        title="Evidence explorer"
        description={
          isDoctor
            ? "Inspect medical evidence associated with your own clinical queries."
            : "Inspect evidence associated with authorized research queries."
        }
      />

      <Card className="mb-5">
        <div className="grid md:grid-cols-2 gap-5">
          <label className="text-sm">
            Search evidence
            <input
              className="field mt-2"
              placeholder="Document, passage or question..."
              value={search}
              onChange={event =>
                setSearch(event.target.value)
              }
            />
          </label>

          <label className="text-sm">
            Minimum cosine similarity: {minimum.toFixed(2)}

            <input
              type="range"
              min={-1}
              max={1}
              step={0.05}
              value={minimum}
              className="block w-full mt-5 accent-teal-600"
              onChange={event =>
                setMinimum(Number(event.target.value))
              }
            />
          </label>
        </div>
      </Card>

      {query.isPending && <LoadingState />}

      {query.isError && (
        <ErrorState
          message={getErrorMessage(query.error)}
          retry={() => query.refetch()}
        />
      )}

      {!query.isPending && !query.isError && (
        <>
          <p className="muted text-sm mb-4">
            {filtered.length} retrieved passages
            from up to 200 recent queries
          </p>

          <div className="grid lg:grid-cols-2 gap-5">
            {filtered.map(item => (
              <Card key={item.key}>
                <p className="muted text-xs mb-2">
                  Research query #{item.queryId}
                </p>

                <p className="text-sm font-medium mb-4">
                  {item.question}
                </p>

                <EvidenceCard source={item.source} />
              </Card>
            ))}
          </div>

          {!filtered.length && (
            <Card>
              <EmptyState
                title="No matching evidence"
                description="Generate a research response or change the filters."
              />
            </Card>
          )}
        </>
      )}

      <p className="muted text-xs mt-5">
        Evidence is retrieved from saved query records.
        Similarity measures relevance, not clinical validity.
      </p>
    </div>
  );
}
