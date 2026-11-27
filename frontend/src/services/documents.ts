import { api } from "./api";

export interface ManagedDocument {
  name: string;
  size_bytes: number | null;
  indexed_pages: number;
  chunks: number;
  status: "indexed" | "not_indexed" | "missing_pdf";
  modified_at: string | null;
}

export interface IndexJob {
  job_id: string | null;
  state: "idle" | "running" | "succeeded" | "failed";
  stage: string;
  message: string;
  updated_at: string;
}

export async function getManagedDocuments() {

  const { data } =
    await api.get<ManagedDocument[]>("/document-manager");

  return data;
}

export async function getIndexStatus() {

  const { data } =
    await api.get<IndexJob>("/document-manager/status", {
      timeout: 10000
    });

  return data;
}

export async function uploadDocument(
  file: File,
  onProgress: (value: number) => void
) {

  const { data } = await api.post<{
    document: {
      name: string;
      pages: number;
      size_bytes: number;
      sha256: string;
    };
    job: IndexJob;
  }>(
    "/document-manager/upload",
    file,
    {
      params: {
        filename: file.name,
        public_guideline: true
      },

      headers: {
        "Content-Type": "application/pdf"
      },

      onUploadProgress: event => {

        if (event.total && event.total > 0) {

          onProgress(
            Math.round(
              event.loaded / event.total * 100
            )
          );

        }
      }
    }
  );

  return data.job;
}

export async function reindexDocuments() {

  const { data } =
    await api.post<IndexJob>(
      "/document-manager/reindex"
    );

  return data;
}

export async function deleteDocument(name: string) {

  const { data } = await api.delete<IndexJob>(
    "/document-manager",
    {
      params: {
        name,
        confirm: true
      }
    }
  );

  return data;
}

export async function getDocumentPDF(
  name: string,
  signal?: AbortSignal
) {

  const { data } = await api.get<Blob>(
    "/document-manager/preview",
    {
      params: { name },
      responseType: "blob",
      signal
    }
  );

  return data;
}
