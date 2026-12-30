import React from "react";

interface BrandLogoProps {
  className?: string;
}

export function BrandLogo({ className = "w-7 h-7" }: BrandLogoProps) {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="Anikastha Logo"
    >
      <rect
        width="32"
        height="32"
        rx="6"
        className="fill-[var(--ink-primary)]"
      />
      <path
        d="M16 6L24 9.5V15.5C24 20.5 20.5 24.8 16 26.5C11.5 24.8 8 20.5 8 15.5V9.5L16 6Z"
        className="stroke-[var(--canvas)]"
        strokeWidth="1.75"
        strokeLinejoin="round"
      />
      <path
        d="M12.5 20L16 11.5L19.5 20M13.8 17.3H18.2"
        className="stroke-[var(--canvas)]"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle
        cx="24"
        cy="8"
        r="3"
        className="fill-[var(--signal-red)] stroke-[var(--ink-primary)]"
        strokeWidth="1.25"
      />
    </svg>
  );
}
