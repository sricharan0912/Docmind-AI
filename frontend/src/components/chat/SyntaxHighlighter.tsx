"use client";

import { Prism as SyntaxHighlighterBase } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

interface Props {
  language: string;
  children: string;
}

export function SyntaxHighlighter({ language, children }: Props) {
  return (
    <SyntaxHighlighterBase
      style={oneDark}
      language={language}
      PreTag="div"
      customStyle={{ borderRadius: "0.5rem", fontSize: "0.8rem", margin: "0.5rem 0" }}
    >
      {children}
    </SyntaxHighlighterBase>
  );
}
