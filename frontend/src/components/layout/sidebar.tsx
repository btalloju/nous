"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MessageSquare, BookOpen, Brain, Settings } from "lucide-react";

const navItems = [
  { href: "/", icon: MessageSquare, label: "Chat" },
  { href: "/knowledge", icon: BookOpen, label: "Knowledge" },
  { href: "/memory", icon: Brain, label: "Memory" },
  { href: "/settings", icon: Settings, label: "Settings" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <nav className="w-16 border-r border-border flex flex-col items-center py-4 gap-2 bg-card">
      {navItems.map(({ href, icon: Icon, label }) => (
        <Link
          key={href}
          href={href}
          className={`p-3 rounded-lg flex flex-col items-center gap-1 text-xs transition-colors ${
            pathname === href
              ? "bg-primary text-primary-foreground"
              : "text-muted-foreground hover:text-foreground hover:bg-muted"
          }`}
          title={label}
        >
          <Icon size={20} />
          <span className="sr-only">{label}</span>
        </Link>
      ))}
    </nav>
  );
}
