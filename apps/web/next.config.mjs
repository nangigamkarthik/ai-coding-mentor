const apiOrigin = process.env.INTERNAL_API_URL || "http://127.0.0.1:8000";

export default process.env.STATIC_EXPORT === "1" ? { output: "export" } : {
  output: "standalone",
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${apiOrigin}/api/v1/:path*` }];
  },
};
