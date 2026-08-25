import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useFirebaseAuth } from "@/hooks/useFirebaseAuth";
import { Beaker, BookOpenText, ChevronDown, ClipboardCheck, FileArchive, FlaskConical, LayoutDashboard, LogOut, Settings2, ShieldCheck, UsersRound } from "lucide-react";
import { ReactNode, useState } from "react";
import { useLocation } from "wouter";

const navigation = [
  { label: "Overview", path: "/app", icon: LayoutDashboard },
  { label: "Cases", path: "/cases", icon: FileArchive },
  { label: "Evidence", path: "/evidence", icon: FlaskConical },
  { label: "Releases", path: "/releases", icon: BookOpenText },
  { label: "Workspace", path: "/workspace", icon: UsersRound },
];

export function ScientificShell({ children }: { children: ReactNode }) {
  const [location, navigate] = useLocation();
  const { user, logout } = useFirebaseAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const initials = (user?.displayName || user?.email || "U").slice(0, 2).toUpperCase();

  return (
    <div className="min-h-screen bg-[#f7f5f0] text-[#27302c]">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[252px] flex-col border-r border-[#e7e1d7] bg-[#fbfaf7] px-4 py-5 lg:flex">
        <button onClick={() => navigate("/app")} className="flex items-center gap-3 rounded-xl px-2 py-2 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#567c67]">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#2f5b4a] text-[#f9f5e9] shadow-sm"><Beaker size={18} /></span>
          <span>
            <span className="block font-serif text-[18px] font-semibold tracking-[-0.02em]">Locus</span>
            <span className="block text-[10px] font-semibold uppercase tracking-[0.16em] text-[#6d756e]">Variant science</span>
          </span>
        </button>

        <div className="mt-8 px-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-[#8b918b]">Workspace</div>
        <nav className="mt-2 space-y-1" aria-label="Workspace navigation">
          {navigation.map(item => {
            const active = location === item.path || (item.path !== "/" && location.startsWith(item.path));
            const Icon = item.icon;
            return <button key={item.path} onClick={() => navigate(item.path)} className={cn("flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#567c67]", active ? "bg-[#e5eee5] font-semibold text-[#254938]" : "text-[#5e665f] hover:bg-[#f0eee8] hover:text-[#27302c]")}>
              <Icon size={17} strokeWidth={active ? 2.1 : 1.8} /> {item.label}
            </button>
          })}
        </nav>

        <div className="mt-auto rounded-xl border border-[#e2ddd3] bg-[#f6f3ed] p-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-[#345846]"><ShieldCheck size={15} /> Protected workspace</div>
          <p className="mt-1.5 text-[11px] leading-4 text-[#6d756e]">Sign-in, workspace access, and review history are checked before any evidence review begins.</p>
        </div>
      </aside>

      <div className="lg:pl-[252px]">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-[#e7e1d7] bg-[#fbfaf7]/95 px-4 backdrop-blur lg:px-8">
          <div className="flex min-w-0 items-center gap-3 lg:hidden"><span className="grid h-8 w-8 place-items-center rounded-lg bg-[#2f5b4a] text-[#f9f5e9]"><Beaker size={16} /></span><span className="font-serif text-lg font-semibold">Locus</span></div>
          <div className="hidden min-w-0 lg:block"><p className="text-xs font-medium text-[#6d756e]">Research workspace</p><p className="truncate text-sm font-semibold">Evidence prepared for review</p></div>
          <div className="relative">
            <button onClick={() => setMenuOpen(value => !value)} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-[#f0eee8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#567c67]" aria-expanded={menuOpen}>
              <span className="grid h-7 w-7 place-items-center rounded-full bg-[#d8e3d6] text-[10px] font-bold text-[#31513f]">{initials}</span>
              <span className="hidden max-w-[180px] truncate text-xs font-medium sm:inline">{user?.displayName || user?.email}</span><ChevronDown size={14} className="text-[#6d756e]" />
            </button>
            {menuOpen && <div className="absolute right-0 mt-2 w-56 rounded-xl border border-[#dfd9cf] bg-[#fffefa] p-1.5 shadow-[0_18px_50px_rgba(39,48,44,.12)]">
              <button onClick={() => navigate("/workspace")} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-[#49534c] hover:bg-[#f4f1eb]"><Settings2 size={15} /> Workspace settings</button>
              <button onClick={() => navigate("/organization-contact")} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-[#49534c] hover:bg-[#f4f1eb]"><UsersRound size={15} /> Organization contact</button>
              <button onClick={() => navigate("/organization-requests")} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-[#49534c] hover:bg-[#f4f1eb]"><ClipboardCheck size={15} /> Organization requests</button>
              <button onClick={() => void logout()} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-[#9d3e35] hover:bg-[#f8ece8]"><LogOut size={15} /> Sign out</button>
            </div>}
          </div>
        </header>
        <main className="mx-auto max-w-[1540px] px-4 py-6 sm:px-6 lg:px-8 lg:py-8">{children}</main>
      </div>
    </div>
  );
}
