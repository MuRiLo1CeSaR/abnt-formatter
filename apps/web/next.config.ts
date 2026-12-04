import type { NextConfig } from "next";

// O proxy /api/* é feito em runtime por app/api/[...path]/route.ts (server-side),
// que lê process.env.API_URL no start — rewrites em next.config seriam embutidos no build.
const nextConfig: NextConfig = {};

export default nextConfig;
