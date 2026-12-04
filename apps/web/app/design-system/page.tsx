import type { Metadata } from "next";
import "@/styles/design-tokens.css";

export const metadata: Metadata = {
  title: "Design System · Formatador ABNT",
  description: "Tokens, componentes e paleta do design system autoral (sem defaults do Tailwind).",
};

export default function DesignSystemPage() {
  return (
    <main className="ds-container">
      <h1 className="font-title text-3xl mb-1">Design System — Formatador ABNT</h1>
      <p className="text-muted text-sm mb-4 font-mono">
        Identidade visual autoral · NBR 14724:2024 · sem defaults do Tailwind · sem Lucide/Feather
      </p>

      <section className="ds-section">
        <h2>Tokens de cor</h2>
        <div className="ds-grid">
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--color-bg</div>
            <div className="text-sm">#fafaf9</div>
            <div style={{ height: 16, width: 48, background: "#fafaf9", border: "1px solid #e7e5e4", borderRadius: 4, marginTop: 4 }} />
          </div>
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--color-ink</div>
            <div className="text-sm">#1c1917</div>
            <div style={{ height: 16, width: 48, background: "#1c1917", borderRadius: 4, marginTop: 4 }} />
          </div>
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--color-accent</div>
            <div className="text-sm">#b45309</div>
            <div style={{ height: 16, width: 48, background: "#b45309", borderRadius: 4, marginTop: 4 }} />
          </div>
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--color-border</div>
            <div className="text-sm">#e7e5e4</div>
            <div style={{ height: 16, width: 48, background: "#e7e5e4", borderRadius: 4, marginTop: 4 }} />
          </div>
        </div>
      </section>

      <section className="ds-section">
        <h2>Tipografia</h2>
        <div className="ds-grid gap-6">
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--font-title</div>
            <h2 className="font-title text-xl mb-1">Títulos (serif editorial)</h2>
            <p className="text-sm text-muted">Georgia / Times New Roman — maiúsculas para seções primárias (ABNT)</p>
          </div>
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--font-ui</div>
            <h3 className="font-ui text-lg mb-1">UI (sans geométrica)</h3>
            <p className="text-sm text-muted">system-ui / Segoe UI / Roboto — interfaces e controles</p>
          </div>
          <div className="card">
            <div className="font-mono text-xs text-dim mb-1">--font-mono</div>
            <h3 className="font-mono text-lg mb-1">Metadados (mono)</h3>
            <p className="text-sm text-muted">SF Mono / Menlo — autor, data, status de jobs</p>
          </div>
        </div>
      </section>

      <section className="ds-section">
        <h2>Componentes base</h2>
        <div className="ds-grid gap-4">
          <button className="btn btn-primary">Btn primário</button>
          <button className="btn btn-ghost">Btn fantasma</button>
          <button className="btn btn-success">Btn sucesso</button>
          <input className="input mt-2" placeholder="Campo de texto" />
          <div className="card">
            <div className="card-title">Card base</div>
            <p className="text-sm text-muted">Borda sutil, sombra opacidade &lt; 0.05, raio 12px</p>
          </div>
        </div>
        <div className="mt-4 flex gap-3">
          <span className="badge badge-queued">queued</span>
          <span className="badge badge-finished">finished</span>
          <span className="badge badge-failed">failed</span>
        </div>
      </section>

      <section className="ds-section">
        <h2>Lista de revisão estrutural</h2>
        <ul className="review-list">
          <li className="review-item"><span className="review-type">heading</span><span className="review-text">1 Introdução</span></li>
          <li className="review-item"><span className="review-type">paragraph</span><span className="review-text">Texto justificado, recuo 1,25 cm</span></li>
          <li className="review-item"><span className="review-type">quote</span><span className="review-text">Citação longa, recuo 4 cm, espaçamento simples</span></li>
          <li className="review-item"><span className="review-type">list</span><span className="review-text">Lista com marcadores</span></li>
          <li className="review-item"><span className="review-type">table</span><span className="review-text">Tabela com cabeçalho e legenda</span></li>
        </ul>
      </section>
    </main>
  );
}