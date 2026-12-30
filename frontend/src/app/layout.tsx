import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider } from "@/components/ThemeProvider";
import { SidebarProvider } from "@/components/SidebarContext";
import { Sidebar } from "@/components/Sidebar";

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL || "https://anikastha.vercel.app"
  ),
  title: "Anikastha | Autonomous GitHub Security Reviewer",
  description:
    "Autonomous AI-powered GitHub Pull Request security reviewer with Tree-sitter AST analysis, OSV.dev CVE auditing, and adversarial LangGraph verification.",
  icons: {
    icon: "/logo.svg",
    apple: "/logo.svg",
  },
  openGraph: {
    title: "Anikastha | Autonomous GitHub Security Reviewer",
    description:
      "Zero-hallucination security reviews & code intelligence. Intercepts PRs in <500ms with Tree-sitter AST, OSV.dev CVEs, and LangGraph verification.",
    url: "https://anikastha.vercel.app",
    type: "website",
    siteName: "Anikastha",
    images: [
      {
        url: "/og-preview.png",
        alt: "Anikastha — Autonomous GitHub PR Security Reviewer",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Anikastha | Autonomous GitHub Security Reviewer",
    description:
      "Zero-hallucination security reviews & code intelligence for GitHub Pull Requests.",
    images: ["/og-preview.png"],
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-[var(--canvas)] text-[var(--ink-primary)] antialiased">
        <ThemeProvider>
          <SidebarProvider>
            <div className="min-h-screen flex flex-col lg:flex-row w-full">
              <Sidebar />

              <div className="flex-1 flex flex-col min-w-0 min-h-screen">
                {children}
                <footer className="mt-auto border-t border-[var(--hairline)] px-4 sm:px-6 py-4 text-center text-[10px] font-mono text-[var(--ink-muted)] flex flex-wrap items-center justify-between gap-2">
                  <span>ANIKASTHA &bull; Multi-Agent Security Reviewer</span>
                  <span>HMAC SHA-256 &bull; LangGraph Pipeline</span>
                </footer>
              </div>
            </div>
          </SidebarProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
