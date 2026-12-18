"use client";

import { useRef, type ReactNode } from "react";
import { Menu, X } from "lucide-react";

export function MobileNav({ label, children }: { label: string; children: ReactNode }) {
  const ref = useRef<HTMLDetailsElement>(null);

  return (
    <details
      className="mobile-nav"
      ref={ref}
      onKeyDown={(event) => {
        if (event.key === "Escape" && ref.current?.open) {
          ref.current.open = false;
          ref.current.querySelector("summary")?.focus();
        }
      }}
    >
      <summary aria-label={label}>
        <Menu className="menu-open" size={23} aria-hidden="true" />
        <X className="menu-close" size={23} aria-hidden="true" />
        <span>{label}</span>
      </summary>
      <div
        className="mobile-panel"
        onClick={(event) => {
          if ((event.target as HTMLElement).closest("a") && ref.current) {
            ref.current.open = false;
          }
        }}
      >
        {children}
      </div>
    </details>
  );
}
