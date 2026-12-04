import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Formatador ABNT",
  description: "Formate documentos .docx segundo as normas ABNT. Seu arquivo nunca sai do navegador.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}