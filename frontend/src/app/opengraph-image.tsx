import { ImageResponse } from "next/og";

export const runtime = "edge";

export const alt = "Anikastha — Autonomous GitHub PR Security Reviewer";
export const size = {
  width: 1200,
  height: 630,
};
export const contentType = "image/png";

export default async function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          backgroundColor: "#f4f1ea",
          color: "#141310",
          padding: "56px 64px",
          fontFamily: "sans-serif",
          backgroundImage:
            "radial-gradient(rgba(20, 19, 16, 0.1) 1.5px, transparent 1.5px)",
          backgroundSize: "18px 18px",
        }}
      >
        {/* Top Brand Row */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            width: "100%",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
            <div
              style={{
                width: "48px",
                height: "48px",
                borderRadius: "10px",
                backgroundColor: "#141310",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                position: "relative",
              }}
            >
              <svg
                width="30"
                height="30"
                viewBox="0 0 32 32"
                fill="none"
              >
                <path
                  d="M16 4L25 8V15C25 21 21 25.5 16 27.5C11 25.5 7 21 7 15V8L16 4Z"
                  stroke="#f4f1ea"
                  strokeWidth="2"
                  strokeLinejoin="round"
                />
                <path
                  d="M12 21L16 11L20 21M13.5 17.8H18.5"
                  stroke="#f4f1ea"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <div
                style={{
                  position: "absolute",
                  top: "-4px",
                  right: "-4px",
                  width: "14px",
                  height: "14px",
                  borderRadius: "9999px",
                  backgroundColor: "#c8321e",
                  border: "3px solid #f4f1ea",
                }}
              />
            </div>
            <div style={{ display: "flex", flexDirection: "column" }}>
              <span
                style={{
                  fontSize: "26px",
                  fontWeight: 700,
                  letterSpacing: "-0.02em",
                }}
              >
                Anikastha
              </span>
              <span
                style={{
                  fontSize: "13px",
                  color: "rgba(20, 19, 16, 0.58)",
                  letterSpacing: "0.08em",
                }}
              >
                AUTONOMOUS MULTI-AGENT SECURITY AUDITOR
              </span>
            </div>
          </div>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "8px",
              padding: "8px 16px",
              borderRadius: "4px",
              border: "1px solid rgba(20, 19, 16, 0.2)",
              backgroundColor: "#faf8f3",
              fontSize: "14px",
              fontWeight: 600,
            }}
          >
            <div
              style={{
                width: "8px",
                height: "8px",
                borderRadius: "9999px",
                backgroundColor: "#c8321e",
              }}
            />
            <span>ZERO-HALLUCINATION GATE</span>
          </div>
        </div>

        {/* Center Headline & Mini Audit Window */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "24px",
            marginTop: "12px",
          }}
        >
          <div
            style={{
              fontSize: "50px",
              fontWeight: 700,
              lineHeight: 1.1,
              letterSpacing: "-0.03em",
              maxWidth: "960px",
            }}
          >
            Autonomous GitHub PR security reviews &amp; code intelligence.
          </div>

          {/* Mini Embedded Audit Card */}
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "14px",
              backgroundColor: "#faf8f3",
              border: "1.5px solid rgba(20, 19, 16, 0.22)",
              borderRadius: "8px",
              padding: "22px 26px",
              boxShadow: "0 16px 40px -12px rgba(20, 19, 16, 0.14)",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                <span
                  style={{
                    fontSize: "14px",
                    color: "rgba(20, 19, 16, 0.55)",
                    fontWeight: 600,
                  }}
                >
                  PR #42
                </span>
                <span style={{ fontSize: "20px", fontWeight: 600 }}>
                  feat: session token deserialization &amp; OAuth callback
                </span>
              </div>
              <div
                style={{
                  padding: "6px 12px",
                  borderRadius: "4px",
                  backgroundColor: "rgba(200, 50, 30, 0.1)",
                  border: "1px solid rgba(200, 50, 30, 0.4)",
                  color: "#c8321e",
                  fontSize: "14px",
                  fontWeight: 700,
                }}
              >
                REQUEST_CHANGES
              </div>
            </div>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                backgroundColor: "#f4f1ea",
                border: "1px solid rgba(20, 19, 16, 0.14)",
                borderRadius: "4px",
                padding: "12px 16px",
                fontSize: "15px",
              }}
            >
              <span style={{ color: "#c8321e", fontWeight: 700 }}>
                [CRITICAL] CWE-502: Unsafe pickle.loads() in app/services/session.py:L15
              </span>
              <span style={{ color: "rgba(20, 19, 16, 0.6)", fontWeight: 600 }}>
                VERIFIED HUNK
              </span>
            </div>
          </div>
        </div>

        {/* Bottom Spec Footer */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            borderTop: "1px solid rgba(20, 19, 16, 0.16)",
            paddingTop: "18px",
            fontSize: "15px",
            color: "rgba(20, 19, 16, 0.62)",
            fontWeight: 500,
          }}
        >
          <span>Tree-Sitter AST &bull; Google OSV CVEs &bull; LangGraph Verification</span>
          <span>HMAC SHA-256 &bull; Model Context Protocol (MCP)</span>
        </div>
      </div>
    ),
    {
      ...size,
    }
  );
}
