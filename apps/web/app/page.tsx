"use client";

import { useCallback, useState } from "react";
import { extractDocx, type AbntDocument } from "@/lib/extract";

type Status = "idle" | "extracting" | "sending" | "done" | "error";

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [doc, setDoc] = useState<AbntDocument | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string>("");
  const [dragOver, setDragOver] = useState(false);

  const handleFile = useCallback(async (f: File) => {
    if (!f.name.toLowerCase().endsWith(".docx")) {
      setError("Selecione um arquivo .docx");
      setStatus("error");
      return;
    }
    setFile(f);
    setStatus("extracting");
    setError("");
    try {
      const extracted = await extractDocx(f);
      setDoc(extracted);
      setStatus("idle");
    } catch (e) {
      setError("Falha ao ler o .docx: " + String(e));
      setStatus("error");
    }
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files?.[0];
      if (f) handleFile(f);
    },
    [handleFile]
  );

  const format = async () => {
    if (!doc) return;
    setStatus("sending");
    setError("");
    try {
      const res = await fetch("/api/format", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(doc),
      });
      if (!res.ok) throw new Error(`API retornou ${res.status}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "documento_formatado_abnt.docx";
      a.click();
      URL.revokeObjectURL(url);
      setStatus("done");
    } catch (e) {
      setError(String(e));
      setStatus("error");
    }
  };

  return (
    <main className="min-h-screen bg-bg text-ink px-6 py-14">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-4xl font-bold mb-2">Formatador ABNT</h1>
        <p className="text-stone-500 mb-10 font-mono-meta text-sm">
          NBR 14724:2024 · NBR 6023 · NBR 10520 · NBR 6027 — o arquivo nunca sai do seu navegador
        </p>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          className={`border-2 border-dashed rounded-xl p-12 text-center transition-colors ${
            dragOver ? "border-accent bg-amber-50" : "border-stone-300"
          }`}
        >
          <p className="mb-3">Arraste um .docx aqui ou</p>
          <label className="inline-block bg-ink text-bg px-5 py-2.5 rounded-lg cursor-pointer hover:opacity-90">
            Selecionar arquivo
            <input
              type="file"
              accept=".docx"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </label>
        </div>

        {status === "extracting" && (
          <p className="mt-6 text-stone-500">Extraindo estrutura do documento…</p>
        )}

        {error && <p className="mt-6 text-red-600">{error}</p>}

        {doc && (
          <div className="mt-8 border border-stone-200 rounded-xl p-6 bg-white">
            <h2 className="text-xl mb-1">{doc.metadata.title}</h2>
            <p className="font-mono-meta text-xs text-stone-400 mb-4">
              {doc.elements.length} elementos extraídos
            </p>
            <div className="max-h-64 overflow-y-auto mb-6 space-y-1">
              {doc.elements.slice(0, 30).map((el, i) => (
                <div key={i} className="font-mono-meta text-xs text-stone-600 truncate">
                  [{el.type}{el.level ? ` h${el.level}` : ""}]{" "}
                  {(el.text || el.runs?.map((r) => r.text).join("") || "").slice(0, 80)}
                </div>
              ))}
              {doc.elements.length > 30 && (
                <div className="font-mono-meta text-xs text-stone-400">
                  … e mais {doc.elements.length - 30}
                </div>
              )}
            </div>
            <button
              onClick={format}
              disabled={status === "sending"}
              className="bg-accent text-white px-6 py-3 rounded-lg font-semibold hover:opacity-90 disabled:opacity-50"
            >
              {status === "sending" ? "Formatando…" : "Formatar e baixar .docx ABNT"}
            </button>
            {status === "done" && (
              <span className="ml-4 text-green-700 text-sm">Download iniciado ✓</span>
            )}
          </div>
        )}
      </div>
    </main>
  );
}
