import DoctorKnowledgeBase from "./DoctorKnowledgeBase";
import { useAuthUser } from "../security/AuthContext";
import {
  useEffect,
  useRef,
  useState
} from "react";

import {
  useQuery,
  useQueryClient
} from "@tanstack/react-query";

import * as Dialog from "@radix-ui/react-dialog";

import { toast } from "sonner";

import {
  Database,
  FileText,
  Layers,
  Search,
  RefreshCw,
  Eye,
  Trash2,
  AlertTriangle,
  ShieldCheck
} from "lucide-react";

import {
  Card,
  Button,
  PageHeading,
  EmptyState,
  LoadingState,
  ErrorState
} from "../components/ui";

import DocumentUpload
  from "../components/documents/DocumentUpload";

import DocumentPreview
  from "../components/documents/DocumentPreview";

import IndexingProgress
  from "../components/documents/IndexingProgress";

import {
  getManagedDocuments,
  getIndexStatus,
  uploadDocument,
  deleteDocument,
  reindexDocuments
} from "../services/documents";

import type {
  IndexJob
} from "../services/documents";

import {
  getErrorMessage
} from "../services/api";


function formatSize(bytes: number | null) {

  if (bytes === null) return "Unavailable";

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}


function AdministratorDocumentManager() {
  const authUser = useAuthUser();

  const canManageDocuments =
    authUser?.active === true &&
    authUser.role === "administrator";


  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");

  const [previewName, setPreviewName] =
    useState<string | null>(null);

  const [deleteName, setDeleteName] =
    useState<string | null>(null);

  const [busy, setBusy] = useState(false);

  const handledJob = useRef<string | null>(null);

  const documentsQuery = useQuery({
    queryKey: ["managed-documents"],
    queryFn: getManagedDocuments,
    retry: false
  });

  const statusQuery = useQuery({
    queryKey: ["document-job"],
    queryFn: getIndexStatus,
    refetchInterval: 1500,
    retry: false
  });

  const job = statusQuery.data;

  const running = job?.state === "running";

  const locked =
    busy ||
    running ||
    statusQuery.isPending ||
    statusQuery.isError;

  const documents = documentsQuery.data || [];

  const filtered = documents.filter(document => {

    const matchesSearch = document.name
      .toLowerCase()
      .includes(search.toLowerCase());

    const matchesStatus =
      filter === "all" ||
      document.status === filter;

    return matchesSearch && matchesStatus;

  });

  useEffect(() => {

    if (
      !job?.job_id ||
      job.state === "running" ||
      job.state === "idle" ||
      handledJob.current === job.job_id
    ) return;

    handledJob.current = job.job_id;

    queryClient.invalidateQueries({
      queryKey: ["managed-documents"]
    });

    queryClient.invalidateQueries({
      queryKey: ["documents"]
    });

    queryClient.invalidateQueries({
      queryKey: ["stats"]
    });

    queryClient.invalidateQueries({
      queryKey: ["health"]
    });

    if (job.state === "succeeded") {

      toast.success(
        "Medical knowledge base updated"
      );

    } else if (job.state === "failed") {

      toast.error(job.message);

    }

  }, [
    job?.job_id,
    job?.state,
    job?.message,
    queryClient
  ]);

  function acceptJob(newJob: IndexJob) {

    queryClient.setQueryData(
      ["document-job"],
      newJob
    );

    queryClient.invalidateQueries({
      queryKey: ["document-job"]
    });

    toast.info(
      "Indexing operation accepted"
    );

  }

  async function handleUpload(
    file: File,
    onProgress: (value: number) => void
  ) {

    setBusy(true);

    try {

      if (!canManageDocuments) {
        throw new Error("Administrator permission required.");
      }

      const newJob = await uploadDocument(
        file,
        onProgress
      );

      acceptJob(newJob);

    } finally {

      setBusy(false);

    }
  }

  async function handleReindex() {
    if (!canManageDocuments) return;

    if (locked) return;

    setBusy(true);

    try {

      acceptJob(
        await reindexDocuments()
      );

    } catch (error) {

      toast.error(
        getErrorMessage(error)
      );

    } finally {

      setBusy(false);

    }
  }

  async function handleDelete() {
    if (!canManageDocuments) return;

    if (!deleteName || locked) return;

    setBusy(true);

    try {

      acceptJob(
        await deleteDocument(deleteName)
      );

      setDeleteName(null);

    } catch (error) {

      toast.error(
        getErrorMessage(error)
      );

    } finally {

      setBusy(false);

    }
  }

  const stats = [
    {
      title: "Available PDFs",
      value: documents.filter(
        item => item.status !== "missing_pdf"
      ).length,
      icon: FileText
    },
    {
      title: "Indexed documents",
      value: documents.filter(
        item => item.chunks > 0
      ).length,
      icon: Database
    },
    {
      title: "Indexed pages",
      value: documents.reduce(
        (total, item) =>
          total + item.indexed_pages,
        0
      ),
      icon: Layers
    },
    {
      title: "Evidence chunks",
      value: documents.reduce(
        (total, item) =>
          total + item.chunks,
        0
      ),
      icon: Database
    }
  ];

  const availableCount = documents.filter(
    item => item.status !== "missing_pdf"
  ).length;

  return (

    <div className="space-y-5">

      <PageHeading
        title="Medical knowledge base"
        description={
          canManageDocuments
            ? "Manage, index and explore trusted medical guidelines."
            : "Browse and preview trusted medical guidelines."
        }
        action={

          <div className="flex flex-wrap gap-2">

            <Button
              variant="secondary"
              disabled={documentsQuery.isFetching}
              onClick={() => {

                documentsQuery.refetch();
                statusQuery.refetch();

              }}
            >

              <RefreshCw
                size={16}
                className={
                  documentsQuery.isFetching
                    ? "animate-spin"
                    : ""
                }
              />

              Refresh

            </Button>

            <Button
              disabled={
                !canManageDocuments || locked ||
                availableCount === 0
              }
              onClick={handleReindex}
            >

              <Database size={17} />
              Rebuild index

            </Button>

          </div>
        }
      />

      <div className="grid grid-cols-2
        xl:grid-cols-4 gap-4">

        {stats.map(item => (

          <Card key={item.title}>

            <div className="flex justify-between
              items-start gap-2">

              <p className="muted text-xs font-medium">
                {item.title}
              </p>

              <div className="icon-tile">
                <item.icon size={20} />
              </div>

            </div>

            <p className="text-3xl font-bold mt-4">

              {documentsQuery.isPending ||
               documentsQuery.isError
                ? "--"
                : item.value}

            </p>

          </Card>

        ))}

      </div>

      {statusQuery.isError && (

        <ErrorState
          message={getErrorMessage(statusQuery.error)}
          retry={() => statusQuery.refetch()}
        />

      )}

      <div className="grid grid-cols-1
        xl:grid-cols-[minmax(0,1.6fr)_minmax(300px,1fr)]
        gap-5">

        {canManageDocuments ? (
          <DocumentUpload
            disabled={locked}
            onUpload={handleUpload}
          />
        ) : (
          <Card>
            <h2 className="font-semibold">
              Read-only medical library
            </h2>
            <p className="muted text-sm mt-3">
              You can browse and preview medical guidelines.
              Only administrators can upload, delete or rebuild documents.
            </p>
          </Card>
        )}

        <IndexingProgress job={job} />

      </div>

      <Card>

        <div className="flex items-start
          justify-between gap-3 mb-5">

          <div>

            <h2 className="font-bold text-lg">
              Document library
            </h2>

            <p className="muted text-xs mt-2">
              {documentsQuery.isSuccess
                ? `${filtered.length} matching documents`
                : "Document information unavailable"}
            </p>

          </div>

          <div className="icon-tile">
            <FileText size={23} />
          </div>

        </div>

        <div className="flex flex-wrap items-center
          gap-3 mb-5">

          <div className="flex-1 min-w-[180px]
            relative">

            <Search
              size={17}
              className="absolute left-4 top-1/2
                -translate-y-1/2 muted"
            />

            <input
              className="field !pl-11"
              aria-label="Search medical documents"
              placeholder="Search medical documents..."
              value={search}
              onChange={event =>
                setSearch(event.target.value)
              }
            />

          </div>

          <select
            className="field !w-auto"
            aria-label="Filter document status"
            value={filter}
            onChange={event =>
              setFilter(event.target.value)
            }
          >

            <option value="all">
              All documents
            </option>

            <option value="indexed">
              Indexed
            </option>

            <option value="not_indexed">
              Not indexed
            </option>

            <option value="missing_pdf">
              Missing original PDF
            </option>

          </select>

        </div>

        {documentsQuery.isPending && (
          <LoadingState />
        )}

        {documentsQuery.isError && (

          <ErrorState
            message={
              getErrorMessage(documentsQuery.error)
            }
            retry={() => documentsQuery.refetch()}
          />

        )}

        {!documentsQuery.isPending &&
         !documentsQuery.isError && (

          <>

            <div className="overflow-x-auto">

              <table className="w-full text-left
                text-sm min-w-[820px]">

                <thead>

                  <tr className="border-b divider
                    muted text-xs">

                    <th scope="col" className="p-3">
                      Document
                    </th>

                    <th scope="col" className="p-3">
                      Size
                    </th>

                    <th scope="col" className="p-3">
                      Pages
                    </th>

                    <th scope="col" className="p-3">
                      Chunks
                    </th>

                    <th scope="col" className="p-3">
                      Status
                    </th>

                    <th scope="col" className="p-3">
                      Actions
                    </th>

                  </tr>

                </thead>

                <tbody>

                  {filtered.map(item => (

                    <tr
                      key={item.name}
                      className="border-b divider"
                    >

                      <td className="p-3">

                        <div className="flex items-center
                          gap-3">

                          <div className="icon-tile
                            !w-10 !h-10">

                            <FileText size={19} />

                          </div>

                          <div className="max-w-[290px]">

                            <p className="text-xs
                              font-semibold break-all">

                              {item.name}

                            </p>

                            {item.modified_at && (

                              <p className="muted
                                text-[11px] mt-2">

                                Modified {
                                  new Date(
                                    item.modified_at
                                  ).toLocaleDateString()
                                }

                              </p>

                            )}

                          </div>

                        </div>

                      </td>

                      <td className="p-3 muted
                        whitespace-nowrap">

                        {formatSize(item.size_bytes)}

                      </td>

                      <td className="p-3 font-medium">
                        {item.indexed_pages}
                      </td>

                      <td className="p-3 font-medium">
                        {item.chunks}
                      </td>

                      <td className="p-3">

                        <span
                          className={`text-xs
                            whitespace-nowrap font-medium
                            ${item.status === "indexed"
                              ? "accent-text"
                              : "text-amber-600"}`}
                        >

                          {item.status.replaceAll("_", " ")}

                        </span>

                      </td>

                      <td className="p-3">

                        <div className="flex gap-2">

                          <Button
                            variant="secondary"
                            disabled={
                              item.status === "missing_pdf"
                            }
                            onClick={() =>
                              setPreviewName(item.name)
                            }
                            aria-label={`Preview ${item.name}`}
                          >

                            <Eye size={16} />
                            Preview

                          </Button>

                          <button
                            className="button
                              button-secondary text-rose-500"
                            disabled={
                              !canManageDocuments || locked ||
                              availableCount <= 1 ||
                              item.status === "missing_pdf"
                            }
                            onClick={() =>
                              setDeleteName(item.name)
                            }
                            aria-label={`Delete ${item.name}`}
                            title={
                              availableCount <= 1
                                ? "At least one PDF must remain"
                                : "Delete document"
                            }
                          >

                            <Trash2 size={16} />

                          </button>

                        </div>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

            {!filtered.length && (

              <EmptyState
                title="No matching documents"
                description="Upload a medical guideline or adjust your filters."
              />

            )}

          </>
        )}

      </Card>

      <div className="safety-notice flex gap-3">

        <ShieldCheck size={22} className="shrink-0" />

        <div>

          <p className="font-semibold">
            Responsible knowledge management
          </p>

          <p>

            Use trusted public guidelines only.
            An indexed document is not automatically
            a clinically validated document.
            Previous query evidence is retained in history
            even when a document is removed from active retrieval.

          </p>

        </div>

      </div>

      <DocumentPreview
        name={previewName}
        onClose={() => setPreviewName(null)}
      />

      <Dialog.Root
        open={deleteName !== null}
        onOpenChange={open => {

          if (!open && !busy) {
            setDeleteName(null);
          }

        }}
      >

        <Dialog.Portal>

          <Dialog.Overlay className="command-overlay" />

          <Dialog.Content className="command-content !p-6">

            <div className="flex items-center gap-3">

              <AlertTriangle
                size={25}
                className="text-rose-500 shrink-0"
              />

              <Dialog.Title className="font-bold text-lg">

                Delete medical document?

              </Dialog.Title>

            </div>

            <Dialog.Description
              className="muted text-sm mt-4 leading-relaxed"
            >

              The selected document will be removed from
              the active knowledge base and the index will
              be safely rebuilt. A local recovery backup
              will be retained.

            </Dialog.Description>

            <p className="soft-surface p-4 mt-4
              text-xs break-all">

              {deleteName}

            </p>

            <div className="flex justify-end
              gap-3 mt-6">

              <Button
                variant="secondary"
                disabled={busy}
                onClick={() => setDeleteName(null)}
              >

                Cancel

              </Button>

              <Button
                variant="danger"
                disabled={!canManageDocuments || locked}
                onClick={handleDelete}
              >

                {busy
                  ? "Submitting..."
                  : "Delete and re-index"}

              </Button>

            </div>

          </Dialog.Content>

        </Dialog.Portal>

      </Dialog.Root>

    </div>

  );
}


export default function DocumentManager() {

  const documentUser = useAuthUser();

  if (documentUser?.active !== true) {

    return <ErrorState message="Access denied" />;

  }

  if (documentUser.role === "doctor") {

    return <DoctorKnowledgeBase
      key={documentUser.id}
    />;

  }

  if (documentUser.role === "administrator") {

    return <AdministratorDocumentManager
      key={documentUser.id}
    />;

  }

  return <ErrorState message="Access denied" />;

}
