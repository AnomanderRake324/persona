import type { NextConfig } from "next";
const backend = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";
const config: NextConfig = {
  poweredByHeader: false,
  output: process.env.PERSONA_STANDALONE === "1" ? "standalone" : undefined,
  async rewrites() {
    return [{ source: "/api/:path*", destination: backend + "/api/:path*" }];
  },
  async headers() {
    return [{ source: "/((?!api/).*)", headers: [
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "Referrer-Policy", value: "no-referrer" },
      { key: "X-Frame-Options", value: "DENY" },
      { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
    ] }];
  },
};
export default config;
