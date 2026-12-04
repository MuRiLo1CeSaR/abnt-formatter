import { NextRequest, NextResponse } from "next/server";

// Proxy server-side em runtime: lê API_URL no start do servidor (funciona no Docker).
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

async function proxy(req: NextRequest, path: string[]) {
  const url = `${API_URL}/${path.join("/")}${req.nextUrl.search}`;
  const body =
    req.method === "GET" || req.method === "HEAD" ? undefined : await req.text();
  const res = await fetch(url, {
    method: req.method,
    headers: { "Content-Type": req.headers.get("content-type") || "application/json" },
    body,
  });
  const buf = Buffer.from(await res.arrayBuffer());
  const headers = new Headers();
  const ct = res.headers.get("content-type");
  if (ct) headers.set("Content-Type", ct);
  const cd = res.headers.get("content-disposition");
  if (cd) headers.set("Content-Disposition", cd);
  return new NextResponse(buf, { status: res.status, headers });
}

export async function GET(
  req: NextRequest,
  ctx: { params: Promise<{ path: string[] }> }
) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function POST(
  req: NextRequest,
  ctx: { params: Promise<{ path: string[] }> }
) {
  const { path } = await ctx.params;
  return proxy(req, path);
}
