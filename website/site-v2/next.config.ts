import type { NextConfig } from "next";
import legacyRoutes from "./src/content/legacy-routes.json";

const nextConfig: NextConfig = {
  output: "standalone",
  trailingSlash: true,
  poweredByHeader: false,
  images: { unoptimized: true },
  redirects: async () => [
    { source: "/fr", destination: "/", permanent: true },
    { source: "/fr/:path*", destination: "/:path*/", permanent: true },
    { source: "/download", destination: "/en/download/", permanent: true },
    { source: "/roadmap", destination: "/en/whats-new/", permanent: true },
    { source: "/avis", destination: "/#avis", permanent: true },
    { source: "/avis/index.html", destination: "/#avis", permanent: true },
    { source: "/en/reviews", destination: "/en/#reviews", permanent: true },
    { source: "/en/reviews/index.html", destination: "/en/#reviews", permanent: true },
    { source: "/index.html", destination: "/", permanent: true },
    { source: "/en/index.html", destination: "/en/", permanent: true },
    ...legacyRoutes.map(route => ({ source: `${route.source}index.html`, destination: route.source, permanent: true })),
  ],
  rewrites: async () => ({
    beforeFiles: [],
    afterFiles: [],
    fallback: legacyRoutes,
  }),
  headers: async () => [
    { source: "/:path*", headers: [
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
    ] },
    { source: "/legacy/:path*", headers: [{ key: "X-Robots-Tag", value: "noindex" }] },
  ],
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
