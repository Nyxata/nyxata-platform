/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  webpack: (config) => {
    // Disable filesystem pack caching on Windows sandbox to avoid file-lock renames
    config.cache = false;
    return config;
  },
};

export default nextConfig;
