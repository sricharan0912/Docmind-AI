/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",  // Required for Cloud Run Docker deployment
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.BACKEND_URL}/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
