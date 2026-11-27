import { useRef, useState } from "react";

import {
  UploadCloud,
  FileText,
  X,
  ShieldCheck,
  LoaderCircle
} from "lucide-react";

import {
  Card,
  Button,
  ErrorState
} from "../ui";

import { getErrorMessage } from "../../services/api";


interface Props {
  disabled: boolean;
  onUpload: (
    file: File,
    onProgress: (value: number) => void
  ) => Promise<void>;
}

const MAX_FILE_SIZE = 25 * 1024 * 1024;


export default function DocumentUpload({
  disabled,
  onUpload
}: Props) {

  const inputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");

  const locked = disabled || uploading;

  function chooseFile(selected?: File) {

    if (!selected || locked) return;

    setError("");
    setFile(null);
    setConfirmed(false);
    setProgress(0);

    if (!selected.name.toLowerCase().endsWith(".pdf")) {

      setError("Only PDF documents are supported.");
      return;

    }

    if (
      selected.size === 0 ||
      selected.size > MAX_FILE_SIZE
    ) {

      setError(
        "Select a non-empty PDF no larger than 25 MB."
      );

      return;
    }

    setFile(selected);
  }

  function removeFile() {

    setFile(null);
    setConfirmed(false);
    setError("");
    setProgress(0);

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  async function submit() {

    if (!file || !confirmed || locked) return;

    setUploading(true);
    setError("");
    setProgress(0);

    try {

      await onUpload(file, setProgress);

      removeFile();

    } catch (error) {

      setError(getErrorMessage(error));

    } finally {

      setUploading(false);

    }
  }

  return (
    <Card>

      <div className="flex items-center gap-3 mb-5">

        <div className="icon-tile">
          <UploadCloud size={23} />
        </div>

        <div>
          <h2 className="font-bold">
            Add medical guidelines
          </h2>

          <p className="muted text-xs mt-1">
            Upload trusted medical documents to the knowledge base.
          </p>
        </div>

      </div>

      <input
        type="file"
        accept=".pdf,application/pdf"
        ref={inputRef}
        className="hidden"
        disabled={locked}
        onChange={event => {

          chooseFile(
            event.target.files?.[0]
          );

          event.target.value = "";
        }}
      />

      <div
        className={`rounded-2xl border-2 border-dashed p-8
          text-center transition-colors
          ${dragging ? "border-teal-500" : "divider"}`}
        style={{
          background: dragging
            ? "var(--primary-soft)"
            : "var(--surface-soft)"
        }}

        onDragOver={event => {

          event.preventDefault();

          if (!locked) setDragging(true);
        }}

        onDragLeave={() => setDragging(false)}

        onDrop={event => {

          event.preventDefault();
          setDragging(false);

          if (locked) return;

          if (event.dataTransfer.files.length !== 1) {

            setError("Upload one PDF at a time.");
            return;

          }

          chooseFile(
            event.dataTransfer.files[0]
          );
        }}
      >

        <div className="empty-icon">
          <UploadCloud size={30} />
        </div>

        <h3 className="font-semibold">
          Drag and drop your medical PDF
        </h3>

        <p className="muted text-sm mt-2">
          PDF format only, maximum 25 MB and 500 pages
        </p>

        <Button
          variant="secondary"
          className="mt-5"
          disabled={locked}
          onClick={() => inputRef.current?.click()}
        >
          Browse files
        </Button>

      </div>

      {file && (

        <div className="soft-surface p-4 mt-4">

          <div className="flex items-center gap-3">

            <div className="icon-tile">
              <FileText size={21} />
            </div>

            <div className="flex-1 min-w-0">

              <p className="text-sm font-semibold break-all">
                {file.name}
              </p>

              <p className="muted text-xs mt-1">
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </p>

            </div>

            <button
              aria-label="Remove selected file"
              disabled={uploading}
              onClick={removeFile}
              className="p-2"
            >
              <X size={18} />
            </button>

          </div>

          {uploading && (

            <div className="mt-4">

              <div className="flex justify-between
                text-xs muted mb-2">

                <span>
                  {progress === 100
                    ? "Validating PDF on server..."
                    : "Transferring file..."}
                </span>

                <span>{progress}%</span>

              </div>

              <progress
                className="w-full accent-teal-600"
                max={100}
                value={progress}
                aria-label="File upload progress"
              />

            </div>
          )}

        </div>
      )}

      <label className="flex items-start gap-3
        text-xs muted leading-relaxed mt-5">

        <input
          type="checkbox"
          className="accent-teal-600 mt-1"
          checked={confirmed}
          disabled={!file || locked}
          onChange={event =>
            setConfirmed(event.target.checked)
          }
        />

        <span>
          I confirm this is a trusted, non-confidential
          medical guideline that I am permitted to upload.
          It contains no patient-identifiable information.
        </span>

      </label>

      <div className="flex flex-wrap justify-between
        items-center gap-3 mt-5">

        <div className="flex gap-2 items-center
          accent-text text-xs">

          <ShieldCheck size={16} />
          Server-side validation enabled

        </div>

        <Button
          disabled={!file || !confirmed || locked}
          onClick={submit}
        >

          {uploading
            ? <LoaderCircle size={17}
                className="animate-spin" />
            : <UploadCloud size={17} />}

          {uploading
            ? "Uploading..."
            : "Upload and index"}

        </Button>

      </div>

      {error && (

        <div className="mt-4">
          <ErrorState message={error} />
        </div>

      )}

    </Card>
  );
}
