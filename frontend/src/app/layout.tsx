import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OVIO - AI Video Orchestration",
  description: "Orchestration of Video Intelligence & Optimization. AI-powered editing automation for DaVinci Resolve.",
  keywords: ["video editing", "AI", "DaVinci Resolve", "automation", "OVIO"],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
