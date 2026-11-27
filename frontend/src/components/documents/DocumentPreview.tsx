import { useEffect, useState } from "react";

import * as Dialog from "@radix-ui/react-dialog";

import {
  X,
  ExternalLink,
  FileText,
  Download
} from "lucide-react";

import {
  Button,
  LoadingState,
  ErrorState
} from "../ui";

import {
  getDocumentPDF
} from "../../services/documents";

import {
  getErrorMessage
} from "../../services/api";


export default function DocumentPreview({
  name,
  page = 1,
  onClose
}: {
  name: string | null;
  page?: number;
  onClose: () => void;
}) {

  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {

    setUrl(null);
    setError("");

    if (!name) return;

    const controller = new AbortController();

    let active = true;
    let objectUrl: string | undefined;

    getDocumentPDF(name, controller.signal)

      .then(blob => {

        if (!active) return;

        objectUrl = URL.createObjectURL(blob);

        setUrl(objectUrl);

      })

      .catch(error => {

        if (active) {

          setError(getErrorMessage(error));

        }

      });

    return () => {

      active = false;
      controller.abort();

      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }

    };

  }, [name]);

  return (

    <Dialog.Root
      open={name !== null}
      onOpenChange={open => {

        if (!open) onClose();

      }}
    >

      <Dialog.Portal>

        <Dialog.Overlay className="command-overlay" />

        <Dialog.Content
          className="fixed inset-3 md:inset-10 z-[101]
            rounded-2xl overflow-hidden flex flex-col
            border divider shadow-2xl"
          style={{
            background: "var(--surface)"
          }}
        >

          <div className="flex items-center
            justify-between gap-3 border-b divider
            p-4 md:p-5">

            <div className="flex items-center gap-3
              min-w-0">

              <div className="icon-tile">
                <FileText size={22} />
              </div>

              <div className="min-w-0">

                <Dialog.Title className="font-bold">
                  Medical document preview
                </Dialog.Title>

                <Dialog.Description
                  className="muted text-xs truncate mt-1"
                >
                  {name}
                </Dialog.Description>

              </div>

            </div>

            <div className="flex gap-2 items-center">

              {url && (

                <>

                  <a
                    href={`${url}#page=${Math.max(1, page)}`}
                    target="_blank"
                    rel="noreferrer"
                    className="button button-secondary"
                    aria-label="Open PDF in new tab"
                  >
                    <ExternalLink size={16} />
                    <span className="hidden md:inline">
                      Open
                    </span>
                  </a>

                  <a
                    href={url}
                    download={name || "guideline.pdf"}
                    className="button button-secondary"
                    aria-label="Download PDF"
                  >
                    <Download size={16} />
                  </a>

                </>
              )}

              <Button
                variant="secondary"
                onClick={onClose}
                aria-label="Close PDF preview"
              >
                <X size={19} />
              </Button>

            </div>

          </div>

          <div className="flex-1 min-h-0">

            {error ? (

              <div className="p-5">
                <ErrorState message={error} />
              </div>

            ) : url ? (

              <iframe
                title="Medical guideline PDF"
                src={`${url}#page=${Math.max(1, page)}`}
                className="w-full h-full border-0"
              />

            ) : (

              <LoadingState message="Opening medical PDF..." />

            )}

          </div>

          <div className="border-t divider p-3
            text-center muted text-xs">

            Original source document - use the browser
            PDF toolbar for page navigation and zoom.

          </div>

        </Dialog.Content>

      </Dialog.Portal>

    </Dialog.Root>

  );
}
