import type { Metadata } from "next";
import "./globals.css";
import { Analytics } from "@vercel/analytics/next";
import { ThemeProvider } from "@/components/ThemeProvider";
import { SidebarProvider } from "@/components/SidebarContext";
import { Sidebar } from "@/components/Sidebar";

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL || "https://anikastha.vercel.app",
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
          <Analytics />
          <SidebarProvider>
            <div className="min-h-screen flex flex-col lg:flex-row w-full">
              <Sidebar />

              <div className="flex-1 flex flex-col min-w-0 min-h-screen">
                {children}
                <footer className="mt-auto border-t border-[var(--hairline)] px-4 sm:px-6 py-4 text-[10.5px] font-mono text-[var(--ink-muted)] flex flex-wrap items-center justify-between gap-3">
                  <span>ANIKASTHA &bull; Multi-Agent Security Reviewer</span>

                  <div className="flex flex-wrap items-center gap-4">
                    <a
                      href="https://github.com/Vedant005/PrSentinel"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] transition-colors"
                    >
                      <svg
                        viewBox="0 0 24 24"
                        fill="currentColor"
                        className="w-3.5 h-3.5"
                        aria-hidden="true"
                      >
                        <path
                          fillRule="evenodd"
                          clipRule="evenodd"
                          d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"
                        />
                      </svg>
                      <span> Source</span>
                    </a>
                    <span aria-hidden="true">&bull;</span>
                    <a
                      href="https://vedantk.vercel.app/"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] transition-colors"
                    >
                      <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="w-3.5 h-3.5"
                        aria-hidden="true"
                      >
                        <circle cx="12" cy="12" r="10" />
                        <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20" />
                        <path d="M2 12h20" />
                      </svg>
                      <span>Portfolio</span>
                    </a>
                    <span className="hidden sm:inline" aria-hidden="true">
                      &bull;
                    </span>
                    <span className="hidden sm:inline">
                      HMAC SHA-256 &bull; LangGraph Pipeline
                    </span>
                  </div>
                </footer>
              </div>
            </div>
          </SidebarProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
