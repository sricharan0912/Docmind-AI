"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MessageSquare, FileText, RotateCcw, Bot } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAppStore } from "@/lib/store";
import { useChat } from "@/hooks/useChat";

export function Sidebar() {
  const pathname = usePathname();
  const { documents } = useAppStore();
  const { clearChat } = useChat();

  const readyCount = documents.filter((d) => d.status === "ready").length;
  const processingCount = documents.filter((d) => d.status === "processing").length;

  const navItems = [
    { href: "/chat", label: "Chat", icon: MessageSquare },
    { href: "/documents", label: "Documents", icon: FileText, badge: readyCount || undefined },
  ];

  return (
    <aside className="w-56 flex-shrink-0 bg-white border-r border-gray-200 flex flex-col">
      {/* Logo */}
      <div className="px-4 py-4 border-b border-gray-100 flex items-center gap-2">
        <div className="w-7 h-7 rounded-lg bg-brand-500 flex items-center justify-center">
          <Bot className="w-4 h-4 text-white" />
        </div>
        <span className="font-bold text-gray-900">DocMind</span>
        <span className="text-[10px] text-gray-400 bg-gray-100 rounded px-1.5 py-0.5 ml-auto">AI</span>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-2 py-3 space-y-0.5">
        {navItems.map((item) => {
          const active = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors",
                active
                  ? "bg-brand-50 text-brand-700 font-medium"
                  : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
              )}
            >
              <item.icon className={cn("w-4 h-4", active ? "text-brand-500" : "text-gray-400")} />
              {item.label}
              {item.badge !== undefined && (
                <span className="ml-auto text-[10px] bg-brand-100 text-brand-700 rounded-full px-1.5 py-0.5 font-medium">
                  {item.badge}
                </span>
              )}
              {processingCount > 0 && item.label === "Documents" && (
                <span className="ml-auto w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
              )}
            </Link>
          );
        })}
      </nav>

      {/* Bottom actions */}
      <div className="px-2 py-3 border-t border-gray-100 space-y-1">
        <button
          onClick={clearChat}
          className="flex items-center gap-2.5 px-3 py-2 w-full rounded-lg text-sm text-gray-500 hover:bg-gray-50 hover:text-gray-700 transition-colors"
        >
          <RotateCcw className="w-4 h-4 text-gray-400" />
          New conversation
        </button>
      </div>
    </aside>
  );
}
