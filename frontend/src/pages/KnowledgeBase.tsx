import { useState } from "react";
import { useQuery } from "@tanstack/react-query";

import {
  FileText,
  Search,
  Database,
  RefreshCw
} from "lucide-react";

import {
  Card,
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeading
} from "../components/ui";

import {
  getDocuments,
  getErrorMessage
} from "../services/api";

export default function KnowledgeBase() {
  const [search, setSearch] = useState("");

  const query = useQuery({
    queryKey: ["documents"],
    queryFn: getDocuments
  });

  const documents = (query.data || []).filter(item =>
    item.source.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <PageHeading
        title="Medical knowledge base"
        description="Explore documents included in the existing vector index."
        action={
          <Button
            variant="secondary"
            onClick={() => query.refetch()}
            disabled={query.isFetching}
          >
            <RefreshCw size={15} />
            Refresh
          </Button>
        }
      />

      <Card className="mb-5">
        <div className="flex items-center gap-3">
          <Search size={19} className="muted" />

          <input
            className="field"
            aria-label="Search indexed documents"
            placeholder="Search medical documents..."
            value={search}
            onChange={event => setSearch(event.target.value)}
          />
        </div>
      </Card>

      {query.isPending && <LoadingState />}

      {query.isError && (
        <ErrorState
          message={getErrorMessage(query.error)}
          retry={() => query.refetch()}
        />
      )}

      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
        {documents.map(item => (
          <Card key={item.source}>
            <div className="flex items-center justify-between">
              <div className="icon-tile">
                <FileText size={25} />
              </div>

              <span className="text-xs accent-text">
                {item.status}
              </span>
            </div>

            <h3 className="font-semibold text-sm
              break-all mt-5">
              {item.source}
            </h3>

            <div className="grid grid-cols-2 gap-3 mt-5">
              <div className="soft-surface p-3">
                <FileText size={16}
                  className="accent-text" />
                <p className="text-xl font-bold mt-3">
                  {item.indexed_pages}
                </p>
                <p className="muted text-xs">
                  Indexed pages
                </p>
              </div>

              <div className="soft-surface p-3">
                <Database size={16}
                  className="accent-text" />
                <p className="text-xl font-bold mt-3">
                  {item.chunks}
                </p>
                <p className="muted text-xs">
                  Evidence chunks
                </p>
              </div>
            </div>
          </Card>
        ))}
      </div>

      {!query.isPending &&
       !query.isError &&
       !documents.length && (
        <Card>
          <EmptyState
            title="No matching documents"
            description="No indexed documents match your search."
          />
        </Card>
      )}

      <p className="muted text-xs mt-5">
        This page reads existing index metadata.
        Document upload, deletion and safe re-indexing
        will be added after their backend services are implemented.
      </p>
    </div>
  );
}
