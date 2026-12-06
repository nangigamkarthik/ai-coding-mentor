"use client";

import Editor, { loader, type OnMount } from "@monaco-editor/react";
import * as monaco from "monaco-editor/esm/vs/editor/editor.api";
import "monaco-editor/esm/vs/basic-languages/python/python.contribution";
import { useEffect, useRef } from "react";

import type { Finding } from "../lib/api";

if (typeof window !== "undefined") {
  Object.assign(globalThis, {
    MonacoEnvironment: {
      getWorker: () => new Worker(
        new URL("monaco-editor/esm/vs/editor/editor.worker.js", import.meta.url),
        { type: "module" },
      ),
    },
  });
  loader.config({ monaco });
}

export default function CodeEditor({ code, setCode, findings, selected }: {
  code: string;
  setCode: (code: string) => void;
  findings: Finding[];
  selected: Finding | undefined;
}) {
  const editor = useRef<monaco.editor.IStandaloneCodeEditor | null>(null);
  const markers = useRef(findings);
  markers.current = findings;

  function applyMarkers(instance: monaco.editor.IStandaloneCodeEditor, items: Finding[]) {
    const model = instance.getModel();
    if (!model) return;
    monaco.editor.setModelMarkers(model, "codementor", items.map((finding) => ({
      startLineNumber: finding.line_start,
      endLineNumber: Math.min(finding.line_end, model.getLineCount()),
      startColumn: 1,
      endColumn: model.getLineMaxColumn(Math.min(finding.line_end, model.getLineCount())),
      message: finding.title,
      severity: ["CRITICAL", "HIGH"].includes(finding.severity)
        ? monaco.MarkerSeverity.Error : monaco.MarkerSeverity.Warning,
    })));
  }

  const mount: OnMount = (instance) => {
    editor.current = instance;
    applyMarkers(instance, markers.current);
  };

  useEffect(() => {
    if (editor.current) applyMarkers(editor.current, findings);
  }, [findings]);

  useEffect(() => {
    if (selected) editor.current?.revealLineInCenter(selected.line_start);
  }, [selected]);

  return <Editor
    height="460px" language="python" theme="vs-dark" value={code} onMount={mount}
    onChange={(value) => setCode(value ?? "")}
    options={{ ariaLabel: "Python source code", automaticLayout: true, minimap: { enabled: false },
      fontSize: 14, tabSize: 4, padding: { top: 18 }, scrollBeyondLastLine: false }}
  />;
}
