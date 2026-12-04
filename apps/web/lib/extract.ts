// Extração 100% client-side: .docx -> HTML (Mammoth.js) -> JSON estrutural do schema.
// O arquivo original nunca sai do navegador.

import mammoth from "mammoth";

export interface DocRun {
  text: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
}

export interface DocElement {
  type: "heading" | "paragraph" | "quote" | "list" | "table" | "pagebreak" | "image";
  level?: number;
  text?: string;
  src?: string;
  runs?: DocRun[];
  items?: string[];
  headers?: string[];
  rows?: string[][];
  caption?: string;
}

export interface AbntDocument {
  version: string;
  metadata: {
    title: string;
    author: string;
    institution?: string;
    course?: string;
    city?: string;
    year?: string;
  };
  elements: DocElement[];
}

function runsFromElement(el: Element): DocRun[] {
  const runs: DocRun[] = [];
  el.childNodes.forEach((node) => {
    if (node.nodeType !== Node.ELEMENT_NODE) {
      const text = node.textContent || "";
      if (text.trim()) runs.push({ text });
      return;
    }
    const child = node as HTMLElement;
    const text = child.textContent || "";
    if (!text.trim()) return;
    runs.push({
      text,
      bold: ["B", "STRONG"].includes(child.tagName),
      italic: ["I", "EM"].includes(child.tagName),
      underline: child.tagName === "U",
    });
  });
  if (runs.length === 0) {
    const t = el.textContent || "";
    if (t.trim()) runs.push({ text: t });
  }
  return runs;
}

function parseHtmlToElements(html: string): DocElement[] {
  const doc = new DOMParser().parseFromString(html, "text/html");
  const elements: DocElement[] = [];

  doc.body.childNodes.forEach((node) => {
    if (node.nodeType !== Node.ELEMENT_NODE) {
      const text = node.textContent || "";
      if (text.trim()) elements.push({ type: "paragraph", runs: [{ text }] });
      return;
    }
    const el = node as HTMLElement;
    const tag = el.tagName;

    if (/^H[1-6]$/.test(tag)) {
      const level = parseInt(tag[1], 10);
      const text = el.textContent || "";
      if (text.trim()) elements.push({ type: "heading", level, text });
    } else if (tag === "P") {
      const text = el.textContent || "";
      if (!text.trim()) return;
      const runs = runsFromElement(el);
      // citação longa (mais de 3 linhas) vira quote; texto longo em 1 linha fica parágrafo
      if (text.split("\n").filter((l) => l.trim()).length > 3) {
        elements.push({ type: "quote", text });
      } else {
        elements.push({ type: "paragraph", runs });
      }
    } else if (tag === "UL" || tag === "OL") {
      const items: string[] = [];
      el.querySelectorAll("li").forEach((li) => {
        const t = li.textContent || "";
        if (t.trim()) items.push(t);
      });
      if (items.length) elements.push({ type: "list", items });
    } else if (tag === "TABLE") {
      const headers: string[] = [];
      const rows: string[][] = [];
      const trs = el.querySelectorAll("tr");
      trs.forEach((tr, i) => {
        const cells = Array.from(tr.querySelectorAll("th,td")).map(
          (c) => c.textContent || ""
        );
        if (i === 0) headers.push(...cells);
        else rows.push(cells);
      });
      elements.push({ type: "table", headers, rows });
    } else if (tag === "BLOCKQUOTE") {
      elements.push({ type: "quote", text: el.textContent || "" });
    } else if (tag === "IMG") {
      const src = el.getAttribute("src") || "";
      const alt = el.getAttribute("alt") || undefined;
      if (src) elements.push({ type: "image", src, caption: alt });
    } else {
      const text = el.textContent || "";
      if (text.trim()) elements.push({ type: "paragraph", runs: [{ text }] });
    }
  });

  return elements;
}

export async function extractDocx(file: File): Promise<AbntDocument> {
  const arrayBuffer = await file.arrayBuffer();
  const result = await mammoth.convertToHtml({ arrayBuffer });
  const elements = parseHtmlToElements(result.value);

  // metadados simples: primeiro heading vira título; autor fica vazio para o usuário preencher
  const firstHeading = elements.find((e) => e.type === "heading");

  return {
    version: "1.0.0",
    metadata: {
      title: firstHeading?.text || file.name.replace(/\.docx$/i, ""),
      author: "",
    },
    elements,
  };
}
