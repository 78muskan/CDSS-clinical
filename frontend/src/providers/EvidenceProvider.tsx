import {
  createContext,
  useContext,
  useState
} from "react";

import type { ReactNode } from "react";

import DocumentPreview
  from "../components/documents/DocumentPreview";

import type {
  EvidenceSource
} from "../types/api";

interface EvidenceContextValue {
  selected: EvidenceSource | null;
  openEvidence: (source: EvidenceSource) => void;
  closeEvidence: () => void;
}

const EvidenceContext =
  createContext<EvidenceContextValue | null>(null);

export function EvidenceProvider({
  children
}: {
  children: ReactNode;
}) {

  const [selected, setSelected] =
    useState<EvidenceSource | null>(null);

  function openEvidence(source: EvidenceSource) {
    setSelected(source);
  }

  function closeEvidence() {
    setSelected(null);
  }

  return (
    <EvidenceContext.Provider
      value={{
        selected,
        openEvidence,
        closeEvidence
      }}
    >
      {children}

      <DocumentPreview
        name={selected?.source ?? null}
        page={selected?.page ?? 1}
        onClose={closeEvidence}
      />

    </EvidenceContext.Provider>
  );
}

export function useEvidence() {

  const context = useContext(EvidenceContext);

  if (!context) {
    throw new Error("EvidenceProvider is missing");
  }

  return context;
}
