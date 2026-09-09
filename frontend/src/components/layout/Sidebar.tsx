"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, FolderOpen, Film, Terminal,
  ListChecks, Monitor, Settings, Cpu, BarChart3
} from "lucide-react";
import { motion } from "motion/react";
import Image from "next/image";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ size?: number; strokeWidth?: number }>;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/", icon: LayoutDashboard },
  { label: "Projects", href: "/projects", icon: FolderOpen },
];

const WORKSPACE_ITEMS: NavItem[] = [
  { label: "Media", href: "#media", icon: Film },
  { label: "AI Command", href: "#command", icon: Terminal },
  { label: "Edit Plan", href: "#plan", icon: ListChecks },
  { label: "Execution", href: "#execution", icon: Cpu },
  { label: "Resolve", href: "#resolve", icon: Monitor },
];

const BOTTOM_ITEMS: NavItem[] = [
  { label: "Settings", href: "/settings", icon: Settings },
];

interface SidebarProps {
  activeProjectId?: string;
  activeSection?: string;
  onSectionChange?: (section: string) => void;
}

export function Sidebar({ activeProjectId, activeSection, onSectionChange }: SidebarProps) {
  const pathname = usePathname();

  return (
    <nav className="app-sidebar" role="navigation" aria-label="OVIO Navigation">
      {/* Logo */}
      <div className="sidebar-logo">
        <div style={{ width: 28, height: 28, position: "relative", flexShrink: 0 }}>
          <Image
            src="/logo.png"
            alt="OVIO"
            fill
            sizes="28px"
            style={{ objectFit: "contain", filter: "brightness(0) invert(1)" }}
          />
        </div>
        <span className="sidebar-logo-text">OVIO</span>
      </div>

      {/* Nav */}
      <div className="sidebar-nav">
        {/* Main */}
        <div className="sidebar-section-label">Navigation</div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`sidebar-link ${isActive ? "active" : ""}`}
              aria-current={isActive ? "page" : undefined}
            >
              <Icon size={15} strokeWidth={1.6} />
              {item.label}
            </Link>
          );
        })}

        {/* Workspace (only when in a project) */}
        {activeProjectId && (
          <>
            <div className="sidebar-section-label" style={{ marginTop: 8 }}>Workspace</div>
            {WORKSPACE_ITEMS.map((item) => {
              const Icon = item.icon;
              const section = item.href.replace("#", "");
              const isActive = activeSection === section;
              return (
                <button
                  key={item.href}
                  className={`sidebar-link ${isActive ? "active" : ""}`}
                  onClick={() => onSectionChange?.(section)}
                  aria-current={isActive ? "true" : undefined}
                >
                  <Icon size={15} strokeWidth={1.6} />
                  {item.label}
                </button>
              );
            })}
          </>
        )}
      </div>

      {/* Footer */}
      <div className="sidebar-footer">
        {BOTTOM_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`sidebar-link ${isActive ? "active" : ""}`}
            >
              <Icon size={15} strokeWidth={1.6} />
              {item.label}
            </Link>
          );
        })}
        <div className="text-mono" style={{ marginTop: 12, paddingLeft: 4, opacity: 0.4 }}>
          v1.0.0
        </div>
      </div>
    </nav>
  );
}
