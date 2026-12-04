import type { Metadata } from "next";
import "@fontsource-variable/dm-sans";
import "./globals.css";
export const metadata: Metadata = {
  title: "InterviewIQ · Interview preparation studio",
  description:
    "Build placement readiness with evidence-based interview practice, resume analysis and personalized feedback.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
