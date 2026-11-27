import ReactMarkdown from "react-markdown";

import { BookOpen } from "lucide-react";

import type {
  EvidenceSource
} from "../../types/api";

import {
  useEvidence
} from "../../providers/EvidenceProvider";


interface MarkdownNode {
  type: string;
  value?: string;
  url?: string;
  children?: MarkdownNode[];
}


// Transform citation references in Markdown text nodes
// without changing code blocks or existing Markdown links.

function citationPlugin() {

  return function transform(tree: unknown) {

    function visit(node: MarkdownNode) {

      if (
        node.type === "link" ||
        node.type === "code" ||
        node.type === "inlineCode" ||
        node.type === "html"
      ) return;

      if (!node.children) return;

      const updated: MarkdownNode[] = [];

      for (const child of node.children) {

        if (
          child.type !== "text" ||
          typeof child.value !== "string"
        ) {

          visit(child);
          updated.push(child);
          continue;

        }

        const text = child.value;

        const expression = /\[(S\d+)\]/g;

        let cursor = 0;

        for (const match of text.matchAll(expression)) {

          const index = match.index ?? 0;

          if (index > cursor) {

            updated.push({
              type: "text",
              value: text.slice(cursor, index)
            });

          }

          updated.push({
            type: "link",
            url: `#citation-${match[1]}`,
            children: [
              {
                type: "text",
                value: match[0]
              }
            ]
          });

          cursor = index + match[0].length;
        }

        if (cursor < text.length) {

          updated.push({
            type: "text",
            value: text.slice(cursor)
          });

        }
      }

      node.children = updated;
    }

    visit(tree as MarkdownNode);
  };
}


export default function CitationAnswer({
  answer,
  sources
}: {
  answer: string;
  sources: EvidenceSource[];
}) {

  const { openEvidence } = useEvidence();

  return (
    <div className="markdown">

      <ReactMarkdown

        remarkPlugins={[citationPlugin]}

        components={{

          a: ({ href, children }) => {

            if (
              href &&
              /^#citation-S\d+$/.test(href)
            ) {

              const sourceId = href.replace(
                "#citation-",
                ""
              );

              const source = sources.find(
                item => item.id === sourceId
              );

              if (!source) {

                return (
                  <span
                    className="citation-unverified"
                    title="No matching retrieved evidence"
                  >
                    {children} Unverified
                  </span>
                );

              }

              return (
                <button
                  type="button"
                  className="citation-button"
                  title={`${source.source} - PDF page ${source.page}`}
                  aria-label={`Open source ${sourceId}, PDF page ${source.page}`}
                  onClick={() => openEvidence(source)}
                >
                  <BookOpen size={12} />
                  {children}
                </button>
              );
            }

            // Display other generated links as text.
            // Do not automatically navigate to external sites.

            return <span>{children}</span>;
          },

          img: () => (
            <span className="muted">
              [External image omitted]
            </span>
          )

        }}

      >
        {answer}
      </ReactMarkdown>

    </div>
  );
}
