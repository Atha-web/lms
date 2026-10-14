import type { NextConfig } from "next";

// Client-rendered, token-authenticated app: Cache Components / PPR are intentionally off.
// devIndicators: false hides the round Next.js badge shown in development (it never appears in a production build);
// compile and runtime errors are still shown.
const nextConfig: NextConfig = { devIndicators: false };

export default nextConfig;
