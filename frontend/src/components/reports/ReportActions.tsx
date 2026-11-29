import { useState } from "react";

import {
  FileDown,
  FileText
} from "lucide-react";

import {
  api,
  getErrorMessage
} from "../../services/api";


export default function ReportActions({
  queryId
}: {
  queryId: number | string;
}) {

  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");

  async function download(
    type: "query" | "evidence"
  ) {

    setBusy(true);

    setError("");

    try {

      const id = encodeURIComponent(
        String(queryId)
      );

      const { data } = await api.get<Blob>(
        `/reports/${type}/${id}`,
        {
          responseType: "blob"
        }
      );

      const url = URL.createObjectURL(data);

      const anchor = document.createElement("a");

      anchor.href = url;

      anchor.download =
        `cdss-${type}-${queryId}.pdf`;

      document.body.appendChild(anchor);

      anchor.click();

      anchor.remove();

      window.setTimeout(
        () => URL.revokeObjectURL(url),
        1000
      );

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }

  }

  return (

    <div className="mt-4">

      <div className="flex flex-wrap gap-2">

        <button
          className="button button-secondary"
          disabled={busy}
          onClick={() => download("query")}
        >

          <FileDown size={16} />

          Research PDF

        </button>

        <button
          className="button button-secondary"
          disabled={busy}
          onClick={() => download("evidence")}
        >

          <FileText size={16} />

          Evidence PDF

        </button>

      </div>

      {error && (

        <p role="alert" className="text-red-500 text-xs mt-2">

          {error}

        </p>

      )}

    </div>

  );

}
