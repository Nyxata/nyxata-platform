import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Antigravity | Strategic Intelligence Terminal & Global Impact Engine",
    template: "%s | Antigravity Strategic Intelligence",
  },
  description:
    "Premium strategic intelligence terminal. Aggregates trusted worldwide sources, purges redundancy, and ranks insights by significance rather than popularity across World, AI, Financial, Investment, and Risk matrices.",
  keywords: [
    "Strategic Intelligence",
    "Bloomberg Terminal",
    "AI Intelligence",
    "World Geopolitics",
    "Financial Markets",
    "Investment Intelligence",
    "Significance Ranking",
    "Antigravity",
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark scroll-smooth">
      <body className="antialiased bg-[#030611] text-slate-100 min-h-screen selection:bg-cyan-500/20 selection:text-cyan-200 font-sans">
        {children}
      </body>
    </html>
  );
}
